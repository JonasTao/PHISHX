"""序列化辅助：ORM → 前端字典结构（与前端字段对齐）。"""

from __future__ import annotations

from .models import CloneSite, Credential, Tunnel


def dt(t) -> str:
    return t.strftime("%Y-%m-%d %H:%M:%S") if t else ""


def parse_ua(ua: str) -> tuple[str, str]:
    browser = (
        "Edge" if "Edg" in ua else
        "Chrome" if "Chrome" in ua else
        "Firefox" if "Firefox" in ua else
        "Safari" if "Safari" in ua else "Browser"
    )
    os_ = (
        "Windows" if "Windows" in ua else
        "iPhone" if "iPhone" in ua else
        "Android" if "Android" in ua else
        "macOS" if "Mac OS" in ua else "Linux"
    )
    return browser, os_


def site_to_dict(s: CloneSite) -> dict:
    return {
        "id": s.id, "name": s.name, "source": s.source, "origin": s.origin_url,
        "category": s.category, "vector": s.vector, "status": s.status,
        "slug": s.slug, "visits": s.visits, "created": dt(s.create_time)[:10],
    }


def tunnel_to_dict(t: Tunnel, site_name: str) -> dict:
    return {
        "id": t.id, "siteId": t.site_id, "site": site_name, "provider": t.provider,
        "publicUrl": t.public_url, "shortUrl": t.short_url, "status": t.status,
        "visits": t.visits, "startTime": dt(t.start_time)[:16],
    }


def cred_to_dict(c: Credential, site_name: str) -> dict:
    payload = c.payload or {}
    browser, os_ = parse_ua(c.ua or "")
    return {
        "id": c.id,
        "site": site_name,
        "username": payload.get("username") or payload.get("email") or "-",
        "password": payload.get("password", "-"),
        "ip": c.ip, "browser": browser, "os": os_, "geo": c.geo or "未知",
        "time": dt(c.time),
    }
