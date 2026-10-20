import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import CloneSite, Tunnel, User
from ..schemas import tunnel_to_dict

router = APIRouter(prefix="/tunnels", tags=["隧道发布"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
BIN_DIR = os.path.join(BASE_DIR, "bin")
CONFIG_PATH = os.path.join(BASE_DIR, "tunnel_config.json")

TUNNEL_PROCESSES = {}

IS_WINDOWS = sys.platform == "win32"
DETACHED = 0x00000008 if IS_WINDOWS else 0
CREATE_NEW_PROCESS_GROUP = 0x00000200 if IS_WINDOWS else 0

LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 8000


def ok(data):
    return {"code": 0, "data": data}


class TunnelIn(BaseModel):
    site_id: int
    provider: str = "localtunnel"
    mask: bool = True
    short: bool = True


class TunnelConfigIn(BaseModel):
    ngrok_token: str = ""
    cloudflared_token: str = ""
    localtunnel_subdomain: str = ""


def _load_config() -> dict:
    defaults = {"ngrok_token": "", "cloudflared_token": "", "localtunnel_subdomain": ""}
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
                defaults.update(saved)
    except Exception:
        pass
    return defaults


def _save_config():
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(TUNNEL_CONFIG, f, ensure_ascii=False, indent=2)


TUNNEL_CONFIG = _load_config()


def _which(name: str) -> str:
    if IS_WINDOWS:
        return shutil.which(name + ".exe") or shutil.which(name + ".cmd") or shutil.which(name) or ""
    return shutil.which(name) or ""


def _get_local_bin(name: str) -> str:
    path = os.path.join(BIN_DIR, name)
    if os.path.exists(path):
        return path
    return ""


def _get_node_bin() -> str:
    return shutil.which("node") or shutil.which("node.exe") or ""


_NPM_ROOT_CACHE = None


def _get_npm_root() -> str:
    global _NPM_ROOT_CACHE
    if _NPM_ROOT_CACHE is not None:
        return _NPM_ROOT_CACHE
    npm_bin = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_bin:
        _NPM_ROOT_CACHE = ""
        return ""
    try:
        result = subprocess.run(
            [npm_bin, "root", "-g"], capture_output=True, text=True, timeout=5
        )
        root = result.stdout.strip()
        _NPM_ROOT_CACHE = root
        return root
    except Exception:
        _NPM_ROOT_CACHE = ""
        return ""


def _get_npm_script(package: str, rel_path: str) -> str:
    npm_root = _get_npm_root()
    if npm_root:
        candidate = os.path.join(npm_root, package, rel_path)
        if os.path.exists(candidate):
            return candidate
    return ""


def _detect_provider_available(provider: str) -> bool:
    if provider == "localtunnel":
        return True
    if provider == "cloudflared":
        return bool(_get_local_bin("cloudflared.exe") or _which("cloudflared"))
    if provider == "ngrok":
        return bool(TUNNEL_CONFIG.get("ngrok_token")) and bool(
            _get_local_bin("ngrok.exe") or _which("ngrok")
        )
    return False


def _with_site(db: Session, t: Tunnel) -> dict:
    site = db.get(CloneSite, t.site_id)
    result = tunnel_to_dict(t, site.name if site else "-")
    result["health"] = _check_health(t)
    if site and site.slug:
        result["targetUrl"] = t.public_url.rstrip("/") + "/phish/" + site.slug
    else:
        result["targetUrl"] = t.public_url
    return result


def _check_health(t: Tunnel) -> dict:
    if t.status == "已停止":
        return {"status": "stopped", "message": "隧道已停止"}
    if t.process_id:
        if not _process_alive(t.process_id):
            return {"status": "crashed", "message": "隧道进程已退出，请重启"}
        return {"status": "healthy", "message": "隧道运行正常"}
    import urllib.request
    import urllib.error
    try:
        req = urllib.request.Request(t.public_url, method="GET")
        resp = urllib.request.urlopen(req, timeout=5)
        return {"status": "healthy", "message": "隧道运行正常"}
    except urllib.error.HTTPError as e:
        if 400 <= e.code < 600:
            return {"status": "healthy", "message": "隧道运行正常"}
        return {"status": "unhealthy", "message": "隧道不可达"}
    except Exception:
        return {"status": "unhealthy", "message": "隧道不可达"}


def _process_alive(pid: int) -> bool:
    if not pid:
        return False
    if IS_WINDOWS:
        try:
            result = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}"],
                capture_output=True, text=True, timeout=3
            )
            return str(pid) in result.stdout
        except Exception:
            return False
    else:
        try:
            os.kill(pid, 0)
            return True
        except (OSError, ProcessLookupError):
            return False


def _kill_process(pid: int):
    if not pid:
        return
    if IS_WINDOWS:
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                capture_output=True, timeout=5
            )
        except Exception:
            pass
    else:
        try:
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
    TUNNEL_PROCESSES.pop(pid, None)


def _read_log(log_path: str, keyword_patterns: list, timeout: float = 15.0, interval: float = 0.3) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with open(log_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            for pat in keyword_patterns:
                m = re.search(pat, content)
                if m:
                    return m.group(0) if m.groups() == () else m.group(1)
        except Exception:
            pass
        time.sleep(interval)
    return ""


def _start_detached(cmd: list, log_path: str, extra_kwargs: dict = None) -> subprocess.Popen:
    kwargs = {
        "stdout": open(log_path, "w"),
        "stderr": subprocess.STDOUT,
    }
    if extra_kwargs:
        kwargs.update(extra_kwargs)

    if IS_WINDOWS:
        kwargs["creationflags"] = DETACHED
        kwargs["close_fds"] = True
    else:
        kwargs["start_new_session"] = True

    proc = subprocess.Popen(cmd, **kwargs)
    TUNNEL_PROCESSES[proc.pid] = True
    return proc


def _start_localtunnel(subdomain=None) -> tuple:
    node_bin = _get_node_bin()
    if not node_bin:
        raise HTTPException(500, "Node.js 未安装，请先安装 Node.js")

    lt_script = _get_npm_script("localtunnel", "bin/lt.js")
    lt_bin = _which("lt")

    if lt_script and os.path.exists(lt_script):
        cmd = [node_bin, lt_script, "--port", str(LOCAL_PORT)]
        if subdomain:
            cmd.extend(["--subdomain", subdomain])
    elif lt_bin:
        cmd = [lt_bin, "--port", str(LOCAL_PORT)]
        if subdomain:
            cmd.extend(["--subdomain", subdomain])
    else:
        raise HTTPException(500, "localtunnel 未安装，请先运行: npm install -g localtunnel")

    log_fd, log_path = tempfile.mkstemp(suffix=".log", prefix="lt_")
    os.close(log_fd)

    proc = _start_detached(cmd, log_path)

    url = _read_log(log_path, [r"https?://[\w\-]+\.loca\.lt"], timeout=20)
    if not url:
        _kill_process(proc.pid)
        try:
            os.unlink(log_path)
        except Exception:
            pass
        raise HTTPException(500, "localtunnel 启动失败，无法获取公网地址")

    return proc.pid, url


def _start_cloudflared() -> tuple:
    cf_local = _get_local_bin("cloudflared.exe")
    cf_npm = _get_local_bin("cloudflared")
    cf_script = _get_npm_script("cloudflared", "lib/cloudflared.js")
    cf_bin = _which("cloudflared")

    if cf_local:
        cmd = [cf_local, "tunnel", "--url", f"http://{LOCAL_HOST}:{LOCAL_PORT}", "--no-autoupdate"]
    elif cf_npm:
        cmd = [cf_npm, "tunnel", "--url", f"http://{LOCAL_HOST}:{LOCAL_PORT}", "--no-autoupdate"]
    elif cf_script and _get_node_bin() and os.path.exists(cf_script):
        cmd = [_get_node_bin(), cf_script, "tunnel", "--url", f"http://{LOCAL_HOST}:{LOCAL_PORT}", "--no-autoupdate"]
    elif cf_bin:
        cmd = [cf_bin, "tunnel", "--url", f"http://{LOCAL_HOST}:{LOCAL_PORT}", "--no-autoupdate"]
    else:
        raise HTTPException(
            500,
            "cloudflared 未安装。请下载: https://github.com/cloudflare/cloudflared/releases"
        )

    log_fd, log_path = tempfile.mkstemp(suffix=".log", prefix="cf_")
    os.close(log_fd)

    proc = _start_detached(cmd, log_path)

    url = _read_log(log_path, [r"https?://[\w\-]+\.trycloudflare\.com"], timeout=30)
    if not url:
        _kill_process(proc.pid)
        try:
            os.unlink(log_path)
        except Exception:
            pass
        raise HTTPException(500, "Cloudflare Tunnel 启动失败，无法获取公网地址")

    return proc.pid, url


def _ensure_ngrok() -> str:
    ngrok_local = _get_local_bin("ngrok.exe") or _get_local_bin("ngrok")
    if ngrok_local:
        return ngrok_local

    ngrok_bin = _which("ngrok")
    if ngrok_bin:
        return ngrok_bin

    ngrok_path = os.path.join(BIN_DIR, "ngrok.exe")
    os.makedirs(BIN_DIR, exist_ok=True)

    import urllib.request
    import platform
    machine = platform.machine().lower()
    if machine in ("amd64", "x86_64"):
        arch = "amd64"
    elif machine in ("arm64", "aarch64"):
        arch = "arm64"
    else:
        arch = "386"

    url = f"https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-windows-{arch}.zip"
    try:
        print(f"[tunnels] Downloading ngrok from {url} ...")
        urllib.request.urlretrieve(url, ngrok_path + ".zip")
        import zipfile
        with zipfile.ZipFile(ngrok_path + ".zip", "r") as zf:
            zf.extractall(BIN_DIR)
        os.unlink(ngrok_path + ".zip")
        if os.path.exists(ngrok_path):
            return ngrok_path
    except Exception as e:
        try:
            if os.path.exists(ngrok_path + ".zip"):
                os.unlink(ngrok_path + ".zip")
        except Exception:
            pass
        raise HTTPException(500, f"ngrok 自动下载失败: {str(e)}。请手动安装 ngrok")

    return ""


def _start_ngrok(token: str) -> tuple:
    ngrok_bin = _ensure_ngrok()

    log_fd, log_path = tempfile.mkstemp(suffix=".log", prefix="ngrok_")
    os.close(log_fd)

    cmd = [ngrok_bin, "http", str(LOCAL_PORT), "--authtoken", token, "--log=stdout"]
    extra = {}
    if IS_WINDOWS and ngrok_bin.endswith(".cmd"):
        extra["shell"] = True

    proc = _start_detached(cmd, log_path, extra_kwargs=extra)

    url = _read_log(log_path, [
        r"https?://[\w\-]+\.ngrok-free\.app",
        r"https?://[\w\-]+\.ngrok\.io",
    ], timeout=20)

    if not url:
        _kill_process(proc.pid)
        try:
            os.unlink(log_path)
        except Exception:
            pass
        raise HTTPException(500, "ngrok 启动失败，请检查 Token 是否正确")

    return proc.pid, url


@router.get("")
def list_tunnels(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(Tunnel).order_by(Tunnel.id.desc()).all()
    return ok([_with_site(db, t) for t in rows])


@router.get("/config")
def get_tunnel_config(_: User = Depends(get_current_user)):
    masked = {}
    for k, v in TUNNEL_CONFIG.items():
        if v and len(v) > 4:
            masked[k] = v[:4] + "*" * (len(v) - 4)
        elif v:
            masked[k] = v
        else:
            masked[k] = ""
    return ok(masked)


@router.put("/config")
def update_tunnel_config(data: TunnelConfigIn, _: User = Depends(get_current_user)):
    global TUNNEL_CONFIG
    changed = False
    for key, new_val in [
        ("ngrok_token", data.ngrok_token),
        ("cloudflared_token", data.cloudflared_token),
        ("localtunnel_subdomain", data.localtunnel_subdomain),
    ]:
        if new_val and "*" not in new_val and new_val != TUNNEL_CONFIG.get(key, ""):
            TUNNEL_CONFIG[key] = new_val
            changed = True
    if changed:
        _save_config()
    return ok({"updated": changed})


@router.post("")
def create_tunnel(data: TunnelIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    site = db.get(CloneSite, data.site_id)
    if not site:
        raise HTTPException(404, "站点不存在")

    provider = data.provider
    config = TUNNEL_CONFIG

    if provider == "localtunnel":
        sub = config.get("localtunnel_subdomain") or secrets.token_hex(4)
        pid, public_url = _start_localtunnel(sub)
    elif provider == "cloudflared":
        pid, public_url = _start_cloudflared()
    elif provider == "ngrok":
        if not config.get("ngrok_token"):
            raise HTTPException(400, "请先在「隧道配置」中配置 ngrok Token")
        pid, public_url = _start_ngrok(config["ngrok_token"])
    else:
        raise HTTPException(400, f"未知的隧道提供商: {provider}")

    site.status = "已发布"
    short_url = f"https://s.plab.cn/{secrets.token_hex(2)}" if data.short else "-"
    tunnel = Tunnel(
        site_id=site.id, provider=provider,
        public_url=public_url, short_url=short_url,
        status="运行中", process_id=pid,
    )
    db.add(tunnel)
    db.commit()
    db.refresh(tunnel)
    return ok(_with_site(db, tunnel))


@router.post("/{tunnel_id}/toggle")
def toggle_tunnel(tunnel_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    tunnel = db.get(Tunnel, tunnel_id)
    if not tunnel:
        raise HTTPException(404, "隧道不存在")

    if tunnel.status == "运行中":
        if tunnel.process_id:
            _kill_process(tunnel.process_id)
        tunnel.status = "已停止"
    else:
        if tunnel.process_id and _process_alive(tunnel.process_id):
            tunnel.status = "运行中"
        else:
            provider = tunnel.provider
            try:
                if provider == "localtunnel":
                    pid, url = _start_localtunnel()
                elif provider == "cloudflared":
                    pid, url = _start_cloudflared()
                elif provider == "ngrok":
                    if not TUNNEL_CONFIG.get("ngrok_token"):
                        raise HTTPException(400, "ngrok Token 未配置")
                    pid, url = _start_ngrok(TUNNEL_CONFIG["ngrok_token"])
                else:
                    raise HTTPException(400, f"未知提供商: {provider}")
                tunnel.process_id = pid
                tunnel.public_url = url
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(500, f"隧道重启失败: {str(e)}")
            tunnel.status = "运行中"

    db.commit()
    return ok(_with_site(db, tunnel))


@router.post("/{tunnel_id}/health")
def health_check(tunnel_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    tunnel = db.get(Tunnel, tunnel_id)
    if not tunnel:
        raise HTTPException(404, "隧道不存在")
    health = _check_health(tunnel)
    return ok({
        "id": tunnel.id,
        "provider": tunnel.provider,
        "public_url": tunnel.public_url,
        "status": tunnel.status,
        "health": health,
        "uptime": str(datetime.now() - tunnel.start_time),
    })


@router.delete("/{tunnel_id}")
def delete_tunnel(tunnel_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    tunnel = db.get(Tunnel, tunnel_id)
    if not tunnel:
        raise HTTPException(404, "隧道不存在")
    if tunnel.process_id:
        _kill_process(tunnel.process_id)
    db.delete(tunnel)
    db.commit()
    return ok(True)