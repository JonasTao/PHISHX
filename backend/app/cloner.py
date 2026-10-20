"""真实页面克隆器（基于 Playwright + BeautifulSoup4）。

设计要点：
- Playwright 启动 headless Chromium，等待网络空闲后取渲染后的 HTML（绕过 SPA 动态加载）
- BeautifulSoup 重写表单：所有 <form> 的 action 改为相对路径 "submit"，method="post"
- 剥离外部 <script> 与事件属性，防止 XSS 反弹到原站点或第三方
- 内联 <link rel=stylesheet>：fetch 外部 CSS 并嵌入 <style> 标签，保证样式在钓鱼域可用
- CSS 内 url() 引用绝对化（背景图、字体等）
- 所有 <img>/<a href> 改为绝对 URL，防止相对路径打不开
- 注入追踪像素（可选）

依赖可选：若 playwright 或 bs4 未安装，抛出 ImportError，上层降级到内置登录页骨架。
"""
from __future__ import annotations

import asyncio
import base64
import logging
import mimetypes
import os
import re
import sys
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

# Windows + Python 3.8 默认使用 SelectorEventLoop，不支持子进程，会导致 Playwright
# 启动 Chromium 时抛 NotImplementedError。切换到 ProactorEventLoop 修复。
if sys.platform == "win32":
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except Exception:
        pass

try:
    from bs4 import BeautifulSoup
    _HAS_BS4 = True
except ImportError:
    _HAS_BS4 = False

try:
    from playwright.sync_api import sync_playwright
    _HAS_PLAYWRIGHT = True
except ImportError:
    _HAS_PLAYWRIGHT = False

log = logging.getLogger(__name__)


def is_available() -> bool:
    """克隆能力是否可用（依赖是否就绪）。"""
    return _HAS_PLAYWRIGHT and _HAS_BS4


# 1x1 透明 GIF（用于打开追踪像素）
_PIXEL_GIF = (
    "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
)

# CSS 单文件最大内联字节数（防止超大样式表把 HTML 撑爆）
_MAX_CSS_INLINE = 2 * 1024 * 1024  # 2MB

# CSS 抓取超时（秒）
_CSS_FETCH_TIMEOUT = 10

# 单张图片最大内联字节数（20KB，超过则保留原 URL）
_MAX_IMAGE_INLINE = 20 * 1024

# 最多内联的图片总数（防止 HTML 膨胀）
_MAX_IMAGE_COUNT = 80

# 单个字体文件最大内联字节数（2MB，覆盖绝大多数图标字体）
_MAX_FONT_INLINE = 2 * 1024 * 1024

# 最多内联的字体总数
_MAX_FONT_COUNT = 10

# 单张图片抓取超时（秒）
_IMAGE_FETCH_TIMEOUT = 5

# 字体文件抓取超时（秒，字体文件通常较大）
_FONT_FETCH_TIMEOUT = 15

# 可内联的图片 MIME 类型
_INLINEABLE_MIMES = frozenset({
    "image/png", "image/jpeg", "image/gif", "image/svg+xml",
    "image/webp", "image/x-icon", "image/vnd.microsoft.icon",
    "image/avif", "image/bmp",
})

# 可内联的字体 MIME 类型
_FONT_MIMES = frozenset({
    "font/ttf", "font/otf", "font/woff", "font/woff2",
    "application/font-ttf", "application/font-otf",
    "application/vnd.ms-fontobject",
    "font/eot",
})

# 字体文件扩展名到 MIME 的映射
_FONT_EXT_MAP = {
    ".ttf": "font/ttf",
    ".otf": "font/otf",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".eot": "application/vnd.ms-fontobject",
}


def _guess_image_mime(url: str) -> str:
    """从 URL 推断图片的 MIME 类型。"""
    parsed = urlparse(url)
    ext = os.path.splitext(parsed.path)[1].lower()
    if ext in (".svg",):
        return "image/svg+xml"
    if ext in (".ico",):
        return "image/x-icon"
    if ext in (".png",):
        return "image/png"
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext in (".gif",):
        return "image/gif"
    if ext in (".webp",):
        return "image/webp"
    if ext in (".avif",):
        return "image/avif"
    if ext in (".bmp",):
        return "image/bmp"
    guessed, _ = mimetypes.guess_type(url)
    if guessed and guessed.startswith("image/"):
        return guessed
    return "image/png"


def _guess_font_mime(url: str) -> str:
    """从 URL 推断字体的 MIME 类型。"""
    parsed = urlparse(url)
    ext = os.path.splitext(parsed.path)[1].lower()
    if ext in _FONT_EXT_MAP:
        return _FONT_EXT_MAP[ext]
    guessed, _ = mimetypes.guess_type(url)
    if guessed and guessed in _FONT_MIMES:
        return guessed
    return _FONT_EXT_MAP.get(ext, "font/ttf")


def _is_font_url(url: str) -> bool:
    """判断 URL 是否指向字体文件。"""
    if not url:
        return False
    parsed = urlparse(url)
    ext = os.path.splitext(parsed.path)[1].lower()
    return ext in _FONT_EXT_MAP


def _inline_asset_url(url: str) -> str | None:
    """下载资源（图片或字体）并转为 base64 data: URI。失败或过大返回 None。"""
    if not url or not url.startswith(("http://", "https://")):
        return None
    is_font = _is_font_url(url)
    max_size = _MAX_FONT_INLINE if is_font else _MAX_IMAGE_INLINE
    timeout = _FONT_FETCH_TIMEOUT if is_font else _IMAGE_FETCH_TIMEOUT
    clean_url = url.split("#")[0] if "#" in url else url
    data = _fetch_url(clean_url, timeout=timeout, max_size=max_size)
    if data is None:
        if is_font:
            log.info("font fetch failed: %s", url)
        return None
    if len(data) > max_size:
        return None
    if is_font:
        mime = _guess_font_mime(url)
        log.info("inlined font: %s (%dB, %s)", url, len(data), mime)
    else:
        mime = _guess_image_mime(url)
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _absolute(url: str, base: str) -> str:
    """把可能相对的 URL 解析为绝对 URL；解析失败则原样返回。"""
    if not url or url.startswith(("data:", "javascript:", "mailto:", "tel:", "#")):
        return url
    return urljoin(base, url)


def _fetch_url(url: str, timeout: int = _CSS_FETCH_TIMEOUT, max_size: int = _MAX_CSS_INLINE) -> bytes | None:
    """用 urllib 抓取 URL 内容（支持代理）。失败返回 None。"""
    try:
        parsed = urlparse(url)
        referer = f"{parsed.scheme}://{parsed.netloc}/"
        proxy_url = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
        req = Request(url, headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/126.0.0.0 Safari/537.36"
            ),
            "Referer": referer,
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })
        if proxy_url:
            from urllib.request import ProxyHandler, build_opener
            scheme = "https" if url.startswith("https") else "http"
            opener = build_opener(ProxyHandler({scheme: proxy_url}))
            with opener.open(req, timeout=timeout) as resp:
                data = resp.read(max_size + 1)
        else:
            with urlopen(req, timeout=timeout) as resp:
                data = resp.read(max_size + 1)
        if len(data) > max_size:
            log.debug("file too large (%dB), skipping: %s", len(data), url)
            return None
        return data
    except Exception as e:
        log.debug("fetch CSS failed %s: %s", url, e)
        return None


class _ImageInliner:
    """资源内联器：并发下载图片和字体，统一替换 URL。"""

    def __init__(self, max_img_count: int = _MAX_IMAGE_COUNT, max_font_count: int = _MAX_FONT_COUNT):
        self.max_img_count = max_img_count
        self.max_font_count = max_font_count
        self._cache: dict[str, str | None] = {}
        self._img_ok = 0
        self._font_ok = 0

    def prefetch(self, urls: list[str]) -> None:
        """并发预下载 URL，填充缓存。成功和失败都缓存，避免重复下载。"""
        from concurrent.futures import ThreadPoolExecutor, as_completed
        seen = set()
        to_fetch = []
        for url in urls:
            if url not in self._cache and url not in seen and url.startswith(("http://", "https://")):
                seen.add(url)
                to_fetch.append(url)
        if not to_fetch:
            return
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(_inline_asset_url, url): url for url in to_fetch}
            for future in as_completed(futures):
                url = futures[future]
                try:
                    data_uri = future.result()
                except Exception:
                    data_uri = None
                self._cache[url] = data_uri  # 缓存结果（含 None），避免重复下载
                if data_uri:
                    if _is_font_url(url):
                        self._font_ok += 1
                    else:
                        self._img_ok += 1

    def inline(self, url: str) -> str | None:
        """从缓存返回 data: URI；达到对应上限则返回 None。失败也缓存避免重复下载。"""
        if url in self._cache:
            return self._cache[url]
        is_font = _is_font_url(url)
        if is_font:
            if self._font_ok >= self.max_font_count:
                return None
        else:
            if self._img_ok >= self.max_img_count:
                return None
        data_uri = _inline_asset_url(url)
        self._cache[url] = data_uri  # 缓存结果（含 None），避免重复下载
        if data_uri:
            if is_font:
                self._font_ok += 1
            else:
                self._img_ok += 1
        return data_uri


def _inline_img_tags(soup, inliner: _ImageInliner) -> int:
    """把 <img>/<source> 标签的 src/srcset 从外部 URL 替换为 base64 data: URI。
    同时把 <link rel=icon> 的 href 也内联。
    返回成功内联的图片数量。
    """
    count = 0
    for tag in soup.find_all(["img", "source"]):
        src = tag.get("src", "")
        if src and src.startswith(("http://", "https://")):
            data_uri = inliner.inline(src)
            if data_uri:
                tag["src"] = data_uri
                count += 1
        # 处理 srcset（多分辨率图片）
        srcset = tag.get("srcset", "")
        if srcset:
            new_parts = []
            for part in srcset.split(","):
                part = part.strip()
                tokens = part.split()
                if tokens:
                    url = tokens[0]
                    descriptor = " ".join(tokens[1:]) if len(tokens) > 1 else ""
                    if url.startswith(("http://", "https://")):
                        data_uri = inliner.inline(url)
                        if data_uri:
                            url = data_uri
                            count += 1
                new_parts.append(f"{url} {descriptor}".strip())
            tag["srcset"] = ", ".join(new_parts)

    # 内联 favicon / icon
    for link in soup.find_all("link"):
        rel = (link.get("rel") or [""])[0].lower()
        href = link.get("href", "")
        if "icon" in rel and href and href.startswith(("http://", "https://")):
            data_uri = inliner.inline(href)
            if data_uri:
                link["href"] = data_uri
                count += 1

    return count


def _inline_css_content(css_text: str, css_base_url: str, depth: int = 0, inline_images: bool = True, inliner: _ImageInliner | None = None) -> str:
    """内联处理 CSS 内容：
    - 解析 @import 规则并递归内联
    - 把 url() 中的相对路径改为绝对 URL
    """
    if depth > 3:
        return css_text

    lines = css_text.split("\n")
    out_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        # 处理 @import url(...) 或 @import "..."
        import_match = re.match(
            r'@import\s+(?:url\()?([\'"]?)([^\'")]+)\1\)?\s*;?\s*$',
            line.strip()
        )
        if import_match:
            import_path = import_match.group(2).strip()
            abs_url = _absolute(import_path, css_base_url)
            css_bytes = _fetch_url(abs_url)
            if css_bytes:
                try:
                    imported = css_bytes.decode("utf-8", errors="replace")
                except Exception:
                    imported = css_bytes.decode("latin-1", errors="replace")
                imported = _inline_css_content(imported, abs_url, depth + 1, inline_images=inline_images, inliner=inliner)
                out_lines.append(f"/* @import inlined from {abs_url} */")
                out_lines.append(imported)
            # 抓取失败则跳过该 @import 行
            i += 1
            continue

        # 处理 url(...) 引用
        def _replace_url(m: re.Match) -> str:
            url_val = m.group(1).strip().strip("'\"")
            if url_val.startswith(("data:", "javascript:", "#")):
                return m.group(0)
            abs_url = _absolute(url_val, css_base_url)
            # 尝试内联图片（背景图、图标等）
            if inline_images and abs_url.startswith(("http://", "https://")) and inliner is not None:
                data_uri = inliner.inline(abs_url)
                if data_uri:
                    return f'url("{data_uri}")'
            return f'url("{abs_url}")'

        line = re.sub(r'url\(([^)]+)\)', _replace_url, line)
        out_lines.append(line)
        i += 1

    return "\n".join(out_lines)


def _inline_stylesheets(soup, base_url: str, inliner: _ImageInliner | None = None) -> int:
    """把 <link rel=stylesheet> 的外部 CSS 抓取并内联为 <style>。
    返回成功内联的样式表数量。
    """
    count = 0
    links = []
    for link in soup.find_all("link"):
        rel = (link.get("rel") or [""])[0].lower()
        href = link.get("href", "")
        if rel == "stylesheet" and href and not href.startswith("data:"):
            links.append(link)

    # 先抓取所有 CSS，收集其中的图片 URL，并发预下载
    css_contents: list[tuple] = []  # (link, css_text, href)
    all_img_urls: list[str] = []
    for link in links:
        href = link.get("href", "")
        css_bytes = _fetch_url(href)
        if css_bytes is None:
            log.debug("skip inline CSS (fetch failed): %s", href)
            continue
        try:
            css_text = css_bytes.decode("utf-8", errors="replace")
        except Exception:
            css_text = css_bytes.decode("latin-1", errors="replace")
        css_contents.append((link, css_text, href))
        # 提取 CSS 中的 url() 图片 URL
        for m in re.finditer(r'url\(([^)]+)\)', css_text):
            url_val = m.group(1).strip().strip("'\"")
            if url_val and not url_val.startswith(("data:", "javascript:", "#")):
                abs_url = _absolute(url_val, href)
                if abs_url.startswith(("http://", "https://")):
                    all_img_urls.append(abs_url)

    # 并发预下载 CSS 中的图片
    if inliner is not None and all_img_urls:
        inliner.prefetch(all_img_urls)

    # 执行内联替换
    for link, css_text, href in css_contents:
        css_text = _inline_css_content(css_text, href, inline_images=True, inliner=inliner)
        style_tag = soup.new_tag("style")
        style_tag.string = css_text
        link.replace_with(style_tag)
        count += 1
        log.debug("inlined CSS: %s", href)

    return count


def _rewrite_dom(html: str, base_url: str, inject_pixel: bool, pixel_url: str | None) -> str:
    """用 BeautifulSoup 重写 DOM：
    - form action / method 改为本地捕获
    - 资源绝对化（若存在 <base href>，以其为准）
    - 剥离脚本、事件属性、meta refresh（防跳转丢失凭据）
    - 外部 CSS 内联为 <style>（保证钓鱼域样式可用）
    - 可选注入追踪像素
    """
    soup = BeautifulSoup(html, "html.parser")

    # 0) 处理 <base href>：若存在则以之为准绝对化；并移除 base 标签
    base_tag = soup.find("base", href=True)
    if base_tag:
        base_url = _absolute(base_tag["href"], base_url)
        base_tag.decompose()

    # 1) 剥离 meta refresh / meta refresh 跳转，防止原页面把用户带走
    for meta in soup.find_all("meta"):
        equiv = (meta.get("http-equiv") or "").lower()
        if equiv == "refresh":
            meta.decompose()

    # 2) 重写所有 form：指向相对路径 submit（路由层会处理 /api/phish/{slug}/submit）
    for form in soup.find_all("form"):
        form["action"] = "submit"
        form["method"] = "post"
        for attr in list(form.attrs):
            if attr.startswith("on"):
                del form[attr]

    # 3) 资源绝对化（先让 link/img/script 的 URL 都变绝对，便于后续内联和抓取）
    for tag in soup.find_all(["img", "source"]):
        if tag.get("src"):
            tag["src"] = _absolute(tag["src"], base_url)
        if tag.get("srcset"):
            tag["srcset"] = ", ".join(
                _absolute(part.strip().split(" ")[0], base_url) + " " + " ".join(part.strip().split(" ")[1:])
                for part in tag["srcset"].split(",")
            )
    for tag in soup.find_all(["a", "link"]):
        if tag.get("href"):
            tag["href"] = _absolute(tag["href"], base_url)
        if tag.name == "a":
            tag["target"] = "_blank"
    for tag in soup.find_all(["script", "iframe"]):
        if tag.get("src"):
            tag["src"] = _absolute(tag["src"], base_url)

    # 3.5) 并发预下载图片，内联为 base64 data: URI
    inliner = _ImageInliner()

    # 收集 <img>/<source>/<link icon> 的图片 URL
    img_urls = []
    for tag in soup.find_all(["img", "source"]):
        src = tag.get("src", "")
        if src and src.startswith(("http://", "https://")):
            img_urls.append(src)
        srcset = tag.get("srcset", "")
        if srcset:
            for part in srcset.split(","):
                tokens = part.strip().split()
                if tokens and tokens[0].startswith(("http://", "https://")):
                    img_urls.append(tokens[0])
    for link in soup.find_all("link"):
        rel = (link.get("rel") or [""])[0].lower()
        href = link.get("href", "")
        if "icon" in rel and href and href.startswith(("http://", "https://")):
            img_urls.append(href)

    # 先下载 <img> 图片（并发）
    if img_urls:
        inliner.prefetch(img_urls)

    # 替换 <img>/<source>/<link icon> 的 src/href
    _inline_img_tags(soup, inliner)

    # 3.6) 内联外部样式表（CSS 中的图片也会被并发下载）
    inlined = _inline_stylesheets(soup, base_url, inliner)
    if inlined:
        log.info("inlined %d stylesheet(s) for %s", inlined, base_url)

    # 3.7) 处理内联 <style> 标签中的 @import 和 url()，先预下载图片
    style_urls = []
    for style_tag in soup.find_all("style"):
        if style_tag.string and style_tag.string.strip():
            for m in re.finditer(r'url\(([^)]+)\)', style_tag.string):
                url_val = m.group(1).strip().strip("'\"")
                if url_val and not url_val.startswith(("data:", "javascript:", "#")):
                    abs_url = _absolute(url_val, base_url)
                    if abs_url.startswith(("http://", "https://")):
                        style_urls.append(abs_url)
    if inliner is not None and style_urls:
        inliner.prefetch(style_urls)

    for style_tag in soup.find_all("style"):
        if style_tag.string and style_tag.string.strip():
            processed = _inline_css_content(style_tag.string, base_url, inline_images=True, inliner=inliner)
            style_tag.string = processed

    # 4) 剥离所有 <script> 内容与事件属性，防 XSS 反弹
    for script in soup.find_all("script"):
        script.decompose()
    for tag in soup.find_all(True):
        for attr in list(tag.attrs):
            if attr.startswith("on"):
                del tag[attr]

    # 5) 注入追踪像素（在 body 末尾）
    if inject_pixel and pixel_url:
        img = soup.new_tag("img", src=pixel_url, attrs={
            "style": "display:none;width:1px;height:1px;", "alt": ""
        })
        body = soup.body or soup
        body.append(img)

    # 6) 注入 meta：禁止缓存，便于演练期间迭代
    if soup.head:
        meta = soup.new_tag("meta", attrs={"http-equiv": "Cache-Control", "content": "no-store"})
        soup.head.insert(0, meta)

    return str(soup)


def clone_site(
    url: str,
    *,
    inject_pixel: bool = True,
    pixel_url: str | None = None,
    timeout_ms: int = 15000,
    wait_until: str = "networkidle",
) -> str:
    """克隆指定 URL 的渲染后 HTML。

    参数：
        url: 目标站点 URL（含协议）
        inject_pixel: 是否注入打开追踪像素
        pixel_url: 追踪像素 URL；None 时不注入，调用方负责拼装
        timeout_ms: 单次导航超时
        wait_until: 等待策略，默认 networkidle（适配 SPA）

    返回：重写后的 HTML 字符串。

    异常：
        ImportError: 依赖未安装
        Exception: Playwright 抓取失败（网络、超时等）
    """
    if not is_available():
        raise ImportError(
            "克隆依赖未安装：请执行 pip install playwright beautifulsoup4 "
            "并 python -m playwright install chromium"
        )

    # 从环境变量读取代理（HTTPS_PROXY 优先），让 Chromium 能访问受限网络
    proxy_url = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
    launch_kwargs = {"headless": True, "args": ["--no-sandbox"]}
    if proxy_url:
        launch_kwargs["proxy"] = {"server": proxy_url}

    # 在独立线程运行 Playwright，避免 uvicorn 主事件循环（SelectorEventLoop）
    # 不支持子进程的问题（Windows + Python 3.8）
    result = {"html": None, "error": None}
    def _run():
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(**launch_kwargs)
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                               "AppleWebKit/537.36 (KHTML, like Gecko) "
                               "Chrome/126.0.0.0 Safari/537.36",
                    viewport={"width": 1280, "height": 800},
                )
                page = context.new_page()
                try:
                    page.goto(url, timeout=timeout_ms, wait_until=wait_until)
                    try:
                        page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
                    except Exception:
                        pass
                    result["html"] = page.content()
                finally:
                    context.close()
                    browser.close()
        except Exception as e:
            result["error"] = e

    import threading
    t = threading.Thread(target=_run, daemon=True)
    t.start()
    t.join(timeout=timeout_ms / 1000 + 30)  # 等待线程结束，额外留 30s 余量
    if result["error"]:
        raise result["error"]
    if result["html"] is None:
        raise TimeoutError("Playwright 克隆超时")

    return _rewrite_dom(result["html"], url, inject_pixel, pixel_url)


def guess_name_from_url(url: str) -> str:
    """从 URL 推断站点显示名：取 host 去掉 www. 前缀。"""
    host = urlparse(url).netloc or url
    if host.startswith("www."):
        host = host[4:]
    return host


# 内置模板对应的真实登录页 URL（用于按需真实克隆）。
# 仅配置公开可访问的登录/认证页；未列出的模板将降级到通用登录页骨架。
BUILTIN_TEMPLATE_URLS: dict[str, str] = {
    # 邮箱
    "Gmail": "https://accounts.google.com/",
    "Outlook": "https://login.live.com/",
    "Yahoo Mail": "https://login.yahoo.com/",
    "ProtonMail": "https://account.proton.me/login",
    "Zoho Mail": "https://accounts.zoho.com/",
    "iCloud Mail": "https://www.icloud.com/",
    "AOL Mail": "https://login.aol.com/",
    # 社交
    "Facebook": "https://www.facebook.com/login.php",
    "X (Twitter)": "https://twitter.com/i/flow/login",
    "LinkedIn": "https://www.linkedin.com/login",
    "Reddit": "https://www.reddit.com/login/",
    "Telegram": "https://web.telegram.org/",
    # 云盘
    "Google Drive": "https://accounts.google.com/",
    "OneDrive": "https://login.live.com/",
    "Dropbox": "https://www.dropbox.com/login",
    "Box": "https://account.box.com/login",
    "MEGA": "https://mega.nz/login",
    # 流媒体
    "Netflix": "https://www.netflix.com/login",
    "Spotify": "https://accounts.spotify.com/en/login",
    "Twitch": "https://www.twitch.tv/login",
    "Hulu": "https://www.hulu.com/login",
    "Disney+": "https://www.disneyplus.com/login",
    # 办公
    "Office 365": "https://www.office.com/",
    "Slack": "https://slack.com/signin",
    "Notion": "https://www.notion.so/login",
    "Zoom": "https://zoom.us/signin",
    # 金融
    "PayPal": "https://www.paypal.com/signin",
    "Stripe": "https://dashboard.stripe.com/login",
    "Coinbase": "https://www.coinbase.com/signin",
    "Binance": "https://accounts.binance.com/en/login",
    # 开发
    "GitHub": "https://github.com/login",
    "GitLab": "https://gitlab.com/users/sign_in",
    "npm": "https://www.npmjs.com/login",
    "Docker Hub": "https://hub.docker.com/login",
    "StackOverflow": "https://stackoverflow.com/users/login",
    "Vercel": "https://vercel.com/login",
    # 电商
    "Amazon": "https://www.amazon.com/ap/signin",
    "eBay": "https://signin.ebay.com/",
    "Shopify": "https://accounts.shopify.com/store-login",
    # 游戏
    "Steam": "https://store.steampowered.com/login/",
    "Epic Games": "https://www.epicgames.com/login",
    "EA Origin": "https://www.ea.com/login",
}
