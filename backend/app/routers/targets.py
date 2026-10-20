from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import TargetGroup, TargetMember, User
from ..schemas import dt

router = APIRouter(prefix="/targets", tags=["目标人员"])


def ok(data):
    return {"code": 0, "data": data}


class GroupIn(BaseModel):
    name: str


class ImportIn(BaseModel):
    csv: str


def _group_to_dict(db: Session, g: TargetGroup, with_members: bool = True) -> dict:
    members = db.query(TargetMember).filter(TargetMember.group_id == g.id).all()
    data = {"id": g.id, "name": g.name, "count": len(members), "modified": dt(g.modified)[:10]}
    if with_members:
        data["members"] = [
            {"firstName": m.first_name, "lastName": m.last_name, "email": m.email, "position": m.position}
            for m in members
        ]
    return data


@router.get("")
def list_groups(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(TargetGroup).order_by(TargetGroup.id).all()
    return ok([_group_to_dict(db, g) for g in rows])


@router.post("")
def create_group(data: GroupIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    g = TargetGroup(name=data.name)
    db.add(g)
    db.commit()
    db.refresh(g)
    return ok(_group_to_dict(db, g))


@router.post("/{gid}/import")
def import_csv(gid: int, data: ImportIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    g = db.get(TargetGroup, gid)
    if not g:
        raise HTTPException(404, "分组不存在")
    # 已存在的邮箱集合，避免重复导入
    existing = {m.email for m in db.query(TargetMember).filter(TargetMember.group_id == gid).all()}
    count = 0
    for line in data.csv.strip().splitlines():
        line = line.strip()
        if not line or line.lower().startswith("first"):
            continue
        cols = [c.strip() for c in line.replace("，", ",").split(",")]
        if len(cols) >= 3 and "@" in cols[2] and cols[2] not in existing:
            db.add(TargetMember(group_id=gid, first_name=cols[0], last_name=cols[1],
                                email=cols[2], position=cols[3] if len(cols) > 3 else ""))
            existing.add(cols[2])
            count += 1
    db.commit()
    return ok({"imported": count})


@router.delete("/{gid}")
def delete_group(gid: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    g = db.get(TargetGroup, gid)
    if not g:
        raise HTTPException(404, "分组不存在")
    db.query(TargetMember).filter(TargetMember.group_id == gid).delete()
    db.delete(g)
    db.commit()
    return ok(True)
