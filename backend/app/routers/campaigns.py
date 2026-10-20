from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Campaign, CloneSite, Credential, Event, TargetMember, User
from ..schemas import dt

router = APIRouter(prefix="/campaigns", tags=["演练任务"])

EVENT_META = {
    "created": ("已创建", "#8b98a9"), "sent": ("邮件已发送", "#5b8ff9"),
    "opened": ("打开邮件", "#5ad8a6"), "clicked": ("点击链接", "#f6bd16"),
    "submitted": ("提交凭据", "#e8684a"), "reported": ("举报邮件", "#00c896"),
}


def ok(data):
    return {"code": 0, "data": data}


class CampaignIn(BaseModel):
    name: str
    site_id: int
    template_id: Optional[int] = None
    profile_id: Optional[int] = None
    group_ids: List[int] = []
    launch: Optional[datetime] = None
    send_by: Optional[datetime] = None
    rate: int = 30


def _count(db: Session, cid: int, event: str) -> int:
    return db.query(Event).filter(Event.campaign_id == cid, Event.event == event).count()


def _summary(db: Session, c: Campaign) -> dict:
    site = db.get(CloneSite, c.site_id) if c.site_id else None
    return {
        "id": c.id, "name": c.name, "site": site.name if site else "-",
        "targets": len(c.targets or []),
        "sent": _count(db, c.id, "sent"), "opened": _count(db, c.id, "opened"),
        "clicked": _count(db, c.id, "clicked"), "submitted": _count(db, c.id, "submitted"),
        "status": c.status, "rate": c.rate,
        "period": dt(c.launch_date)[:10] + " 启动" if c.launch_date else "立即执行",
    }


@router.get("")
def list_campaigns(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(Campaign).order_by(Campaign.id.desc()).all()
    return ok([_summary(db, c) for c in rows])


@router.post("")
def create_campaign(data: CampaignIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    if not db.get(CloneSite, data.site_id):
        raise HTTPException(404, "钓鱼站点不存在")
    # 展开目标分组 → 邮箱列表
    emails: list[str] = []
    if data.group_ids:
        rows = db.query(TargetMember).filter(TargetMember.group_id.in_(data.group_ids)).all()
        emails = sorted({m.email for m in rows})
    campaign = Campaign(
        name=data.name, site_id=data.site_id, template_id=data.template_id,
        profile_id=data.profile_id, targets=emails, status="进行中",
        launch_date=data.launch, send_by=data.send_by, rate=data.rate,
    )
    db.add(campaign)
    db.flush()  # 取 campaign.id 用于批量写事件
    # 写 created 事件 + 为每个目标写 sent 事件（演练即视为邮件已发送）
    db.add(Event(campaign_id=campaign.id, user_email="", event="created"))
    now = datetime.now()
    sent_events = [
        Event(campaign_id=campaign.id, user_email=email, event="sent", time=now)
        for email in emails
    ]
    if sent_events:
        db.bulk_save_objects(sent_events)
    db.commit()
    db.refresh(campaign)
    return ok(_summary(db, campaign))


@router.get("/{cid}")
def campaign_detail(cid: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    c = db.get(Campaign, cid)
    if not c:
        raise HTTPException(404, "演练不存在")
    events = db.query(Event).filter(Event.campaign_id == cid).order_by(Event.time).all()

    by_user: dict[str, list] = {}
    for e in events:
        label, color = EVENT_META.get(e.event, (e.event, "#8b98a9"))
        by_user.setdefault(e.user_email, []).append(
            {"event": e.event, "label": label, "color": color, "time": dt(e.time)})

    members = {m.email: m for m in db.query(TargetMember).all()}
    targets = []
    for email in (c.targets or []):
        m = members.get(email)
        targets.append({
            "email": email,
            "name": (m.last_name + m.first_name) if m and (m.last_name or m.first_name) else email.split("@")[0],
            "position": m.position if m else "",
            "events": by_user.get(email, []),
            "latest": (by_user.get(email) or [{}])[-1],
        })
    feed = sorted(
        [{"name": email.split("@")[0], "email": email, **ev}
         for email, evs in by_user.items() for ev in evs],
        key=lambda x: x["time"], reverse=True)[:30]

    return ok({
        "info": _summary(db, c),
        "targets": targets,
        "feed": feed,
        "stats": {
            "total": len(c.targets or []),
            "sent": _count(db, cid, "sent"), "opened": _count(db, cid, "opened"),
            "clicked": _count(db, cid, "clicked"), "submitted": _count(db, cid, "submitted"),
            "reported": _count(db, cid, "reported"),
        },
    })


@router.delete("/{cid}")
def delete_campaign(cid: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    c = db.get(Campaign, cid)
    if not c:
        raise HTTPException(404, "演练不存在")
    db.query(Event).filter(Event.campaign_id == cid).delete(synchronize_session=False)
    # 凭据保留记录但断开演练关联
    db.query(Credential).filter(Credential.campaign_id == cid).update(
        {"campaign_id": None}, synchronize_session=False)
    db.delete(c)
    db.commit()
    return ok(True)
