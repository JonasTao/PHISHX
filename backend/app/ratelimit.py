"""轻量级内存速率限制器与去重器。

设计权衡：单进程内存实现，重启即清空。适合 MVP 防爆破/防刷，不适合多 worker
生产部署（多 worker 应换用 Redis）。仅记录失败次数，成功自动清零。
"""
from __future__ import annotations

import time
from collections import defaultdict
from threading import Lock

from .config import settings


_lock = Lock()
# key -> [(timestamp, ...)]；这里只存失败时间戳列表
_attempts: dict[str, list[float]] = defaultdict(list)
# 去重缓存：key -> 最近一次记录时间戳，用于"近期不重复 +1"
_seen: dict[str, float] = {}


def _key(ip: str, identity: str) -> str:
    return f"{ip}:{identity}"


def check(ip: str, identity: str) -> bool:
    """检查是否允许尝试。返回 True 表示允许，False 表示已被限流。"""
    now = time.time()
    k = _key(ip, identity)
    with _lock:
        hist = _attempts[k]
        # 清理过期记录
        cutoff = now - settings.LOGIN_WINDOW_SEC
        _attempts[k] = [t for t in hist if t > cutoff]
        return len(_attempts[k]) < settings.LOGIN_MAX_ATTEMPTS


def record_failure(ip: str, identity: str) -> None:
    """记录一次失败尝试。"""
    with _lock:
        _attempts[_key(ip, identity)].append(time.time())


def clear(ip: str, identity: str) -> None:
    """登录成功后清零。"""
    with _lock:
        _attempts.pop(_key(ip, identity), None)


def is_rate_limited(ip: str, identity: str) -> bool:
    """等价于 not check(ip, identity)，便于在路由中直接断言。"""
    return not check(ip, identity)


def seen_recently(key: str, window_sec: int = 300) -> bool:
    """key 是否在 window_sec 秒内被记录过。配合 mark_seen 使用做去重。"""
    now = time.time()
    with _lock:
        # 顺便清理过期项，防止 _seen 无限增长
        if len(_seen) > 10000:
            cutoff = now - max(window_sec, settings.LOGIN_WINDOW_SEC)
            for k in list(_seen.keys()):
                if _seen[k] < cutoff:
                    del _seen[k]
        last = _seen.get(key)
        return last is not None and (now - last) < window_sec


def mark_seen(key: str) -> None:
    """记录 key 已被处理。"""
    with _lock:
        _seen[key] = time.time()
