import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import check_jwt_secret, settings
from .database import Base, engine
from .routers import auth, campaigns, credentials, phish, profiles, sites, stats, targets, templates, tunnels
from .seed import ensure_email_templates, ensure_template_html, seed
from .simulator import simulator


@asynccontextmanager
async def lifespan(app: FastAPI):
    check_jwt_secret()  # 启动时校验 JWT 密钥
    Base.metadata.create_all(engine)
    seed()
    n = ensure_template_html()  # 补全已有库中 html 为空的模板
    if n:
        print(f"[seed] 已为 {n} 个模板预生成专属登录页 HTML")
    m = ensure_email_templates()  # 补全内置邮件模板
    if m:
        print(f"[seed] 已添加 {m} 个内置邮件模板")
    task = asyncio.create_task(simulator()) if settings.SIMULATE else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="PHISHX · 影钩 API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth, sites, tunnels, credentials, campaigns, templates, targets, profiles, stats, phish):
    app.include_router(r.router, prefix="/api")


@app.get("/api/health")
def health():
    # 不再泄露 simulate 字段，避免攻击者推断当前模式
    return {"code": 0, "data": {"status": "ok"}}
