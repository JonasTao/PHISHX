import io

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import CloneSite, Credential, User
from ..schemas import cred_to_dict
from ..security import decode_token
from ..ws import ws_manager

router = APIRouter(tags=["凭据中心"])


def ok(data):
    return {"code": 0, "data": data}


def _site_name(db: Session, site_id) -> str:
    site = db.get(CloneSite, site_id) if site_id else None
    return site.name if site else "未知站点"


@router.get("/credentials")
def list_credentials(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(Credential).order_by(Credential.id.desc()).limit(200).all()
    return ok([cred_to_dict(c, _site_name(db, c.site_id)) for c in rows])


@router.delete("/credentials")
def clear_credentials(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    db.query(Credential).delete()
    db.commit()
    return ok(True)


def _csv_escape(value) -> str:
    """CSV 字段转义：防公式注入 + 引号/逗号转义。"""
    s = "" if value is None else str(value)
    if s and s[0] in ("=", "+", "-", "@"):
        s = "'" + s  # 防 Excel/WPS 公式注入
    if any(ch in s for ch in ('"', ",", "\n", "\r")):
        s = '"' + s.replace('"', '""') + '"'
    return s


@router.get("/credentials/export")
def export_credentials(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(Credential).order_by(Credential.id.desc()).all()
    buf = io.StringIO("﻿time,site,username,password,ip,geo\n")
    for c in rows:
        p = c.payload or {}
        site = _site_name(db, c.site_id)
        time_str = c.time.strftime("%Y-%m-%d %H:%M:%S") if c.time else ""
        buf.write(",".join([
            _csv_escape(time_str),
            _csv_escape(site),
            _csv_escape(p.get("username", "-")),
            _csv_escape(p.get("password", "-")),
            _csv_escape(c.ip),
            _csv_escape(c.geo),
        ]) + "\n")
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue().encode("utf-8")]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=credentials.csv"},
    )


@router.websocket("/ws/credentials")
async def ws_credentials(websocket: WebSocket, token: str = ""):
    """管理台实时通道：新捕获凭据即刻推送。需要 ?token=<JWT> 鉴权。"""
    # 校验 JWT token，未通过则关闭连接（code 4401）
    if not token or not decode_token(token):
        await websocket.close(code=4401)
        return
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()  # 保持连接，客户端无需发送
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
