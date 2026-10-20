import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Campaign, SendingProfile, User
from ..schemas import dt

router = APIRouter(prefix="/profiles", tags=["发送配置"])


def ok(data):
    return {"code": 0, "data": data}


class ProfileIn(BaseModel):
    name: str
    host: str
    port: int = 587
    encryption: str = "starttls"
    username: str = ""
    password: str = ""
    from_addr: str = ""
    reply_to: str = ""
    smtp_timeout: int = 30
    headers: List[Dict] = []


class TestMailIn(BaseModel):
    email: str
    subject: str = "测试邮件 - PHISHX · 影钩"
    html: str = "<p>这是一封来自 PHISHX · 影钩 的测试邮件。</p>"


def _mask_password(password: str) -> str:
    if not password:
        return ""
    if len(password) <= 2:
        return "*" * len(password)
    return password[:2] + "*" * (len(password) - 2)


def _to_dict(p: SendingProfile, db: Optional[Session] = None) -> dict:
    usage_count = 0
    if db:
        usage_count = db.query(Campaign).filter(Campaign.profile_id == p.id).count()
    return {
        "id": p.id,
        "name": p.name,
        "host": p.host,
        "port": p.port or 587,
        "encryption": p.encryption or "starttls",
        "username": p.username or "",
        "password": _mask_password(p.password or ""),
        "from": p.from_addr or "",
        "reply_to": p.reply_to or "",
        "smtp_timeout": p.smtp_timeout or 30,
        "headers": p.headers or [],
        "modified": dt(p.modified)[:10],
        "usage_count": usage_count,
    }


def _smtp_connect(profile: SendingProfile):
    host = profile.host
    port = profile.port or 587
    encryption = profile.encryption or "starttls"
    timeout = profile.smtp_timeout or 30

    if encryption == "ssl":
        context = ssl.create_default_context()
        server = smtplib.SMTP_SSL(host, port, timeout=timeout, context=context)
    elif encryption == "tls":
        context = ssl.create_default_context()
        server = smtplib.SMTP(host, port, timeout=timeout)
        server.starttls(context=context)
    elif encryption == "starttls":
        context = ssl.create_default_context()
        server = smtplib.SMTP(host, port, timeout=timeout)
        server.starttls(context=context)
    else:
        server = smtplib.SMTP(host, port, timeout=timeout)

    if profile.username:
        server.login(profile.username, profile.password or "")

    return server


@router.get("")
def list_profiles(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(SendingProfile).order_by(SendingProfile.id).all()
    return ok([_to_dict(p, db) for p in rows])


@router.post("")
def create_profile(data: ProfileIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    p = SendingProfile(**data.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return ok(_to_dict(p, db))


@router.put("/{pid}")
def update_profile(pid: int, data: ProfileIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    p = db.get(SendingProfile, pid)
    if not p:
        raise HTTPException(404, "配置不存在")
    update_data = data.model_dump()
    if not data.password:
        update_data.pop("password", None)
    for k, v in update_data.items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return ok(_to_dict(p, db))


@router.post("/{pid}/test")
def test_profile(pid: int, data: TestMailIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    p = db.get(SendingProfile, pid)
    if not p:
        raise HTTPException(404, "配置不存在")

    result = {"success": False, "message": "", "details": ""}
    server = None
    try:
        server = _smtp_connect(p)

        msg = MIMEMultipart("alternative")
        msg["Subject"] = data.subject
        msg["From"] = p.from_addr or p.username
        msg["To"] = data.email
        if p.reply_to:
            msg["Reply-To"] = p.reply_to

        if p.headers:
            for h in p.headers:
                if h.get("key") and h.get("value"):
                    msg[h["key"]] = h["value"]

        html_part = MIMEText(data.html, "html", "utf-8")
        msg.attach(html_part)

        server.sendmail(p.from_addr or p.username, [data.email], msg.as_string())
        result["success"] = True
        result["message"] = f"测试邮件已成功发送到 {data.email}"
        result["details"] = f"通过 {p.host}:{p.port or 587} ({p.encryption or 'starttls'})"
    except smtplib.SMTPAuthenticationError as e:
        result["message"] = "SMTP 认证失败"
        result["details"] = f"用户名或密码错误: {e}"
    except smtplib.SMTPConnectError as e:
        result["message"] = "无法连接到 SMTP 服务器"
        result["details"] = f"连接错误: {e}"
    except smtplib.SMTPException as e:
        result["message"] = "SMTP 协议错误"
        result["details"] = str(e)
    except OSError as e:
        result["message"] = "网络连接失败"
        result["details"] = f"无法访问 {p.host}:{p.port or 587} - {e}"
    except Exception as e:
        result["message"] = "未知错误"
        result["details"] = str(e)
    finally:
        if server:
            try:
                server.quit()
            except Exception:
                pass

    if not result["success"]:
        raise HTTPException(400, result)

    return ok(result)


@router.post("/{pid}/check")
def check_profile(pid: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    p = db.get(SendingProfile, pid)
    if not p:
        raise HTTPException(404, "配置不存在")

    result = {"connected": False, "authenticated": False, "message": "", "details": ""}
    server = None
    try:
        server = _smtp_connect(p)
        result["connected"] = True
        result["authenticated"] = bool(p.username)
        result["message"] = "连接成功"
        result["details"] = f"已连接到 {p.host}:{p.port or 587} ({p.encryption or 'starttls'})"
    except smtplib.SMTPAuthenticationError as e:
        result["message"] = "SMTP 认证失败"
        result["details"] = f"用户名或密码错误: {e}"
    except smtplib.SMTPConnectError as e:
        result["message"] = "无法连接到 SMTP 服务器"
        result["details"] = str(e)
    except OSError as e:
        result["message"] = "网络连接失败"
        result["details"] = f"无法访问 {p.host}:{p.port or 587} - {e}"
    except Exception as e:
        result["message"] = "连接检测失败"
        result["details"] = str(e)
    finally:
        if server:
            try:
                server.quit()
            except Exception:
                pass

    return ok(result)


@router.post("/{pid}/clone")
def clone_profile(pid: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    p = db.get(SendingProfile, pid)
    if not p:
        raise HTTPException(404, "配置不存在")
    new_p = SendingProfile(
        name=f"{p.name} 副本", host=p.host, port=p.port,
        encryption=p.encryption, username=p.username, password=p.password,
        from_addr=p.from_addr, reply_to=p.reply_to,
        smtp_timeout=p.smtp_timeout, headers=p.headers,
    )
    db.add(new_p)
    db.commit()
    db.refresh(new_p)
    return ok(_to_dict(new_p, db))


@router.delete("/{pid}")
def delete_profile(pid: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    p = db.get(SendingProfile, pid)
    if not p:
        raise HTTPException(404, "配置不存在")
    usage_count = db.query(Campaign).filter(Campaign.profile_id == pid).count()
    if usage_count > 0:
        raise HTTPException(400, f"该配置已被 {usage_count} 个演练使用，无法删除")
    db.delete(p)
    db.commit()
    return ok(True)
