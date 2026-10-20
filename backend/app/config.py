import os

# JWT 密钥默认值（仅用于本地开发）。生产环境必须通过环境变量 JWT_SECRET 覆盖。
_DEFAULT_JWT_SECRET = "phishlab-dev-secret-change-me"


class Settings:
    """全局配置，均可用环境变量覆盖。

    DATABASE_URL 默认 SQLite，开箱即用；生产环境切换 MySQL 示例：
        mysql+pymysql://user:pass@localhost:3306/phishlab
    """

    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./phishlab.db")
    JWT_SECRET: str = os.getenv("JWT_SECRET", _DEFAULT_JWT_SECRET)
    JWT_ALG: str = "HS256"
    JWT_EXPIRE_MIN: int = int(os.getenv("JWT_EXPIRE_MIN", "720"))
    # 凭据捕获模拟器（演示用），需要时通过环境变量 SIMULATE=1 开启
    SIMULATE: bool = os.getenv("SIMULATE", "0") == "1"
    # 钓鱼页提交后跳转地址（降低警觉）
    REDIRECT_AFTER_SUBMIT: str = os.getenv("REDIRECT_AFTER_SUBMIT", "https://www.microsoft.com")
    # CORS 允许来源白名单（逗号分隔），默认仅允许本机前端
    CORS_ORIGINS: list = [o.strip() for o in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",") if o.strip()]
    # 登录速率限制：每个 IP+username 在 WINDOW 秒内最多 MAX_ATTEMPTS 次失败
    LOGIN_MAX_ATTEMPTS: int = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
    LOGIN_WINDOW_SEC: int = int(os.getenv("LOGIN_WINDOW_SEC", "300"))


settings = Settings()


def check_jwt_secret() -> None:
    """启动时校验 JWT_SECRET，默认值时仅警告。"""
    if settings.JWT_SECRET == _DEFAULT_JWT_SECRET:
        import warnings
        warnings.warn(
            "JWT_SECRET 仍为默认值，生产环境请通过环境变量 JWT_SECRET 设置随机长字符串。",
            RuntimeWarning
        )

