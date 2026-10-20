import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Campaign, EmailTemplate, User
from ..schemas import dt

router = APIRouter(prefix="/templates", tags=["邮件模板"])


def ok(data):
    return {"code": 0, "data": data}


class TemplateIn(BaseModel):
    name: str
    category: str = "自定义"
    subject: str = ""
    envelope: str = ""
    html: str = ""
    tracking: bool = True


class TemplateUpdateIn(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    subject: Optional[str] = None
    envelope: Optional[str] = None
    html: Optional[str] = None
    tracking: Optional[bool] = None


def _to_dict(t: EmailTemplate) -> dict:
    return {
        "id": t.id, "name": t.name, "category": t.category or "自定义",
        "subject": t.subject, "envelope": t.envelope,
        "html": t.html, "tracking": t.tracking,
        "is_builtin": bool(t.is_builtin),
        "modified": dt(t.modified)[:10],
    }


@router.get("")
def list_templates(
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(EmailTemplate)
    if category:
        q = q.filter(EmailTemplate.category == category)
    rows = q.order_by(EmailTemplate.id.desc()).all()
    return ok([_to_dict(t) for t in rows])


@router.get("/categories")
def list_categories(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(EmailTemplate.category).distinct().all()
    cats = sorted({(c or "自定义") for (c,) in rows})
    return ok(cats)


@router.post("")
def create_template(data: TemplateIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    t = EmailTemplate(**data.model_dump(), is_builtin=False)
    db.add(t)
    db.commit()
    db.refresh(t)
    return ok(_to_dict(t))


@router.put("/{tid}")
def update_template(tid: int, data: TemplateUpdateIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    t = db.get(EmailTemplate, tid)
    if not t:
        raise HTTPException(404, "模板不存在")
    if t.is_builtin:
        raise HTTPException(400, "内置模板不可修改，请克隆后编辑")
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(t, k, v)
    db.commit()
    return ok(_to_dict(t))


@router.post("/{tid}/clone")
def clone_template(tid: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    t = db.get(EmailTemplate, tid)
    if not t:
        raise HTTPException(404, "模板不存在")
    new_t = EmailTemplate(
        name=f"{t.name} 副本", category=t.category or "自定义",
        subject=t.subject, envelope=t.envelope, html=t.html,
        tracking=t.tracking, is_builtin=False,
    )
    db.add(new_t)
    db.commit()
    db.refresh(new_t)
    return ok(_to_dict(new_t))


@router.delete("/{tid}")
def delete_template(tid: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    t = db.get(EmailTemplate, tid)
    if not t:
        raise HTTPException(404, "模板不存在")
    if t.is_builtin:
        raise HTTPException(400, "内置模板不可删除")
    # 检查是否被演练引用
    used = db.query(Campaign).filter(Campaign.template_id == tid).count()
    if used > 0:
        raise HTTPException(400, f"该模板已被 {used} 个演练引用，无法删除")
    db.delete(t)
    db.commit()
    return ok(True)


class SendTestIn(BaseModel):
    email: str


@router.post("/{tid}/send-test")
def send_test(tid: int, data: SendTestIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """向指定邮箱发送一封测试邮件（实际环境需配置 SMTP，此处返回渲染结果供前端展示）。"""
    t = db.get(EmailTemplate, tid)
    if not t:
        raise HTTPException(404, "模板不存在")
    # 渲染变量
    url = f"https://phishlab.local/p/test-{secrets.token_hex(4)}"
    tracking = f"https://phishlab.local/api/track/open.gif?c=0&u={data.email}"
    html = (t.html or "").replace("{{.URL}}", url).replace("{{.TrackingURL}}", tracking)
    subject = (t.subject or "").replace("{{.Email}}", data.email)
    return ok({
        "to": data.email, "subject": subject,
        "from": t.envelope or "no-reply@phishlab.local",
        "html": html, "note": "测试邮件渲染完成（实际发送需配置 SMTP 发信配置）",
    })
