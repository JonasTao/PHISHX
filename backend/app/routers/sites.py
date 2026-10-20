import secrets
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..cloner import (
    BUILTIN_TEMPLATE_URLS,
    clone_site,
    guess_name_from_url,
    is_available as cloner_available,
)
from ..database import get_db
from ..deps import get_current_user
from ..models import Campaign, CloneSite, Credential, Tunnel, User
from ..pages import render_login_page
from ..schemas import site_to_dict

router = APIRouter(prefix="/sites", tags=["克隆站点"])
log = logging.getLogger(__name__)


def ok(data):
    return {"code": 0, "data": data}


class CloneIn(BaseModel):
    url: str
    vector: str = "harvester"
    inject: bool = True
    pixel: bool = True
    assets: bool = True


class CustomSiteIn(BaseModel):
    name: str
    html: str = ""


class ToTemplateIn(BaseModel):
    name: str = ""
    category: str = "自定义"


@router.get("")
def list_sites(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(CloneSite).filter(CloneSite.status != "模板").order_by(CloneSite.id.desc()).all()
    return ok([site_to_dict(s) for s in rows])


@router.get("/templates")
def list_templates(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(CloneSite).filter(CloneSite.status == "模板").all()
    # 标注是否支持真实克隆（依赖是否就绪）
    cloner_on = cloner_available()
    return ok([{
        "id": t.id, "name": t.name, "category": t.category, "uses": t.visits,
        "has_html": bool(t.html), "clonable": cloner_on,
    } for t in rows])


def _ensure_template_html(tpl):
    """确保模板有可用 html：优先用已缓存的；否则按需真实克隆并回写缓存。
    返回 (html, cloned_now)，cloned_now 表示本次是否触发了真实克隆。
    """
    html = tpl.html or ""
    if html:
        return html, False
    url = BUILTIN_TEMPLATE_URLS.get(tpl.name)
    if url and cloner_available():
        try:
            html = clone_site(url, inject_pixel=True, pixel_url="/api/track/open.gif?c=0&u=unknown")
            tpl.html = html  # 缓存到模板
            return html, True
        except Exception as e:
            log.warning("template clone failed for %s: %s: %s", tpl.name, type(e).__name__, e)
    # 降级到通用登录页骨架
    return render_login_page(tpl.name, "site"), False


@router.post("/templates/{tpl_id}/use")
def use_template(tpl_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    tpl = db.get(CloneSite, tpl_id)
    if not tpl or tpl.status != "模板":
        raise HTTPException(404, "模板不存在")
    tpl.visits += 1
    html, _ = _ensure_template_html(tpl)
    site = CloneSite(name=f"{tpl.name} 登录", source="builtin", origin_url=f"{tpl.name} 模板",
                     category=tpl.category, html=html, status="已发布",
                     slug=f"site-{secrets.token_hex(4)}")
    db.add(site)
    db.commit()
    db.refresh(site)
    return ok(site_to_dict(site))


@router.get("/templates/{tpl_id}/html")
def get_template_html(tpl_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """获取模板真实 HTML（首次访问按需克隆并缓存到模板）。"""
    tpl = db.get(CloneSite, tpl_id)
    if not tpl or tpl.status != "模板":
        raise HTTPException(404, "模板不存在")
    html, cloned_now = _ensure_template_html(tpl)
    if cloned_now:
        db.commit()
    return ok({"html": html, "cloned_now": cloned_now, "clonable": cloner_available()})


class TemplateUpdateIn(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    html: Optional[str] = None


@router.put("/templates/{tpl_id}")
def update_template(tpl_id: int, data: TemplateUpdateIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """修改模板：名称、分类、HTML 均可单独更新。"""
    tpl = db.get(CloneSite, tpl_id)
    if not tpl or tpl.status != "模板":
        raise HTTPException(404, "模板不存在")
    if data.name is not None:
        tpl.name = data.name.strip() or tpl.name
    if data.category is not None:
        tpl.category = data.category.strip() or tpl.category
    if data.html is not None:
        tpl.html = data.html
    db.commit()
    db.refresh(tpl)
    return ok(site_to_dict(tpl))


@router.delete("/templates/{tpl_id}")
def delete_template(tpl_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """删除模板：级联清理关联站点、隧道、凭据。"""
    tpl = db.get(CloneSite, tpl_id)
    if not tpl or tpl.status != "模板":
        raise HTTPException(404, "模板不存在")
    # 删除由该模板派生的克隆站点（origin_url 指向该模板名）
    derived_sites = db.query(CloneSite).filter(
        CloneSite.origin_url == f"{tpl.name} 模板",
        CloneSite.status != "模板"
    ).all()
    for s in derived_sites:
        db.query(Tunnel).filter(Tunnel.site_id == s.id).delete(synchronize_session=False)
        db.query(Credential).filter(Credential.site_id == s.id).delete(synchronize_session=False)
        db.query(Campaign).filter(Campaign.site_id == s.id).update(
            {"site_id": None}, synchronize_session=False)
        db.delete(s)
    db.delete(tpl)
    db.commit()
    return ok(True)


@router.post("/clone")
def clone_url(data: CloneIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """URL 真实克隆：Playwright 抓取 + BS4 重写表单。
    依赖未就绪或抓取失败时降级到通用登录页骨架。
    """
    name = guess_name_from_url(data.url)
    slug = f"site-{secrets.token_hex(4)}"

    # 追踪像素 URL（指向本服务的 /api/track/open.gif，注意 main.py 给所有路由加 /api 前缀）
    pixel_url = None
    if data.pixel:
        # 注意：实际演练时由前端补全 campaign_id & u=email；这里仅注入占位
        pixel_url = "/api/track/open.gif?c=0&u=unknown"

    html = ""
    fallback = False
    try:
        html = clone_site(data.url, inject_pixel=data.pixel, pixel_url=pixel_url)
    except ImportError as e:
        log.warning("clone deps unavailable: %s", e)
        fallback = True
    except Exception as e:
        log.warning("clone failed for %s: %s: %s", data.url, type(e).__name__, e)
        fallback = True

    if fallback:
        html = render_login_page(name, slug)

    site = CloneSite(
        name=f"{name} 克隆", source="url_clone", origin_url=data.url,
        vector=data.vector, html=html, status="已发布", slug=slug,
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return ok(site_to_dict(site))


@router.post("")
def create_custom(data: CustomSiteIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """自定义编辑保存：直接发布，便于预览和隧道上线。"""
    html = data.html.strip() or render_login_page(data.name, f"site-{secrets.token_hex(4)}")
    site = CloneSite(name=data.name, source="custom", origin_url="自定义页面",
                     html=html, status="已发布", slug=f"site-{secrets.token_hex(4)}")
    db.add(site)
    db.commit()
    db.refresh(site)
    return ok(site_to_dict(site))


@router.post("/{site_id}/to-template")
def site_to_template(site_id: int, data: ToTemplateIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """将克隆站点转为模板库中的模板（复制 HTML，生成新模板记录）。"""
    site = db.get(CloneSite, site_id)
    if not site:
        raise HTTPException(404, "站点不存在")
    if not site.html:
        raise HTTPException(400, "站点 HTML 为空，无法转为模板")
    name = data.name.strip() or site.name.replace(" 克隆", "").strip()
    tpl = CloneSite(
        name=name, source=site.source, origin_url=site.origin_url,
        html=site.html, category=data.category, vector=site.vector,
        status="模板", slug=f"tpl-{secrets.token_hex(4)}", visits=0,
    )
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    return ok({"id": tpl.id, "name": tpl.name, "category": tpl.category})


@router.delete("/{site_id}")
def delete_site(site_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    site = db.get(CloneSite, site_id)
    if not site:
        raise HTTPException(404, "站点不存在")
    # 级联清理：隧道、凭据直接删除；演练保留记录但断开 site 关联
    db.query(Tunnel).filter(Tunnel.site_id == site_id).delete(synchronize_session=False)
    db.query(Credential).filter(Credential.site_id == site_id).delete(synchronize_session=False)
    db.query(Campaign).filter(Campaign.site_id == site_id).update(
        {"site_id": None}, synchronize_session=False)
    db.delete(site)
    db.commit()
    return ok(True)
