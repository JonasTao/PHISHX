from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import (
    Campaign, CloneSite, Credential, Event, TargetGroup, TargetMember, Tunnel, User,
)

router = APIRouter(prefix="/stats", tags=["数据统计"])


def ok(data):
    return {"code": 0, "data": data}


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    count = lambda e: db.query(func.count(Event.id)).filter(Event.event == e).scalar()
    return ok({
        "sent": count("sent"), "opened": count("opened"), "clicked": count("clicked"),
        "submitted": db.query(func.count(Credential.id)).scalar(),
        "reported": count("reported"),
        "sites": db.query(func.count(CloneSite.id)).filter(CloneSite.status != "模板").scalar(),
        "tunnelsRunning": db.query(func.count(Tunnel.id)).filter(Tunnel.status == "运行中").scalar(),
        "campaigns": db.query(func.count(Campaign.id)).scalar(),
    })


@router.get("/trend")
def trend(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """近 7 日点击/提交趋势。"""
    days, clicked, submitted = [], [], []
    for i in range(6, -1, -1):
        day = (datetime.now() - timedelta(days=i)).date()
        days.append(day.strftime("%m-%d"))
        start, end = datetime.combine(day, datetime.min.time()), datetime.combine(day, datetime.max.time())
        clicked.append(db.query(func.count(Event.id)).filter(
            Event.event == "clicked", Event.time.between(start, end)).scalar())
        submitted.append(db.query(func.count(Credential.id)).filter(
            Credential.time.between(start, end)).scalar())
    return ok({"days": days, "clicked": clicked, "submitted": submitted})


@router.get("/dept-risk")
def dept_risk(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """各目标分组的凭据提交分布：按成员邮箱归属分组统计。"""
    creds = db.query(Credential).all()
    emails = [(c.payload or {}).get("username") or (c.payload or {}).get("email") or "" for c in creds]

    groups = db.query(TargetGroup).all()
    result, matched = [], set()
    for g in groups:
        members = {m.email for m in db.query(TargetMember).filter(TargetMember.group_id == g.id)}
        count = sum(1 for e in emails if e in members)
        matched.update(e for e in emails if e in members)
        if count:
            result.append({"dept": g.name, "value": count})
    other = len(emails) - len(matched)
    if other > 0:
        result.append({"dept": "其他", "value": other})
    result.sort(key=lambda x: x["value"], reverse=True)
    return ok(result)
