"""凭据捕获模拟器：演示环境定期生成捕获记录并广播到管理台。
生产环境通过 SIMULATE=0 关闭，真实捕获由 phish 路由写入。
"""

import asyncio
import random

from .database import SessionLocal
from .models import CloneSite, Credential
from .schemas import cred_to_dict
from .ws import ws_manager

_USERS = ["zhang.wei", "li.na", "wang.fang", "chen.jun", "liu.yang", "zhao.min", "sun.qian", "zhou.jie"]
_GEOS = ["北京", "上海", "广州", "深圳", "杭州", "成都"]
_UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Safari/605",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) Firefox/127",
    "Mozilla/5.0 (Linux; Android 14) Chrome/125",
]


def _random_password() -> str:
    pool = "abcdefgh23456789ABCDEFGH!@#"
    return "".join(random.choice(pool) for _ in range(random.randint(8, 11)))


async def simulator() -> None:
    await asyncio.sleep(3)
    while True:
        await asyncio.sleep(random.uniform(5, 10))
        db = SessionLocal()
        try:
            sites = db.query(CloneSite).filter(CloneSite.status == "已发布").all()
            if not sites:
                continue
            site = random.choice(sites)
            cred = Credential(
                site_id=site.id,
                payload={"username": f"{random.choice(_USERS)}@example.com", "password": _random_password()},
                ip=f"10.0.{random.randint(0, 9)}.{random.randint(2, 250)}",
                ua=random.choice(_UAS),
                geo=random.choice(_GEOS),
            )
            db.add(cred)
            db.commit()
            db.refresh(cred)
            await ws_manager.broadcast(cred_to_dict(cred, site.name))
        finally:
            db.close()
