from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..ratelimit import check, clear, record_failure
from ..security import create_token, verify_password

router = APIRouter(prefix="/auth", tags=["认证"])


class LoginIn(BaseModel):
    username: str
    password: str


def ok(data):
    return {"code": 0, "data": data}


@router.post("/login")
def login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else ""
    # 速率限制：超出阈值直接拒绝，避免爆破
    if not check(ip, data.username):
        raise HTTPException(status_code=429, detail="尝试过于频繁，请稍后再试")
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.hashed_password):
        record_failure(ip, data.username)
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    clear(ip, data.username)  # 成功则清零
    return ok({
        "token": create_token(user.username),
        "user": {"name": user.username, "role": user.role, "department": user.department},
    })


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return ok({"name": user.username, "role": user.role, "department": user.department})
