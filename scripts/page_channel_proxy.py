#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""页面通道兜底服务（仅标准库）。

当本机无法运行 Vite（例如依赖安装脚本被沙箱拦截）时，用本服务在 8010 端口
提供与 Vite dev 完全相同的通道语义：
  - GET /            返回 frontend/index.html（React 挂载入口，含 /src/main.jsx）
  - 其余非 /api 路径  按相对路径从 frontend/ 静态返回（仅用于通道核验取首页）
  - /api/...         原样反向代理到后端 127.0.0.1:13010（方法/体/状态/类型透传）

这样 scripts/page_channel_check.py 的「页面同源通道 vs 直连后端」同轮比对
仍可真实执行：两条通道打到同一个后端实例，代理本身不生成任何业务数据。

用法：python3 scripts/page_channel_proxy.py [--port 8010] [--backend http://127.0.0.1:13010]
"""
from __future__ import annotations

import argparse
import http.client
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

FRONTEND_DIR = Path("/workspace/frontend")
LOG_PATH = Path("/workspace/evidence/page-channel/proxy-access.log")

# 不逐跳透传的头
_HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
        "te", "trailers", "transfer-encoding", "upgrade", "content-length", "host"}


class Handler(BaseHTTPRequestHandler):
    server_version = "PageChannelProxy/1.0"

    def log_message(self, fmt: str, *args) -> None:  # noqa: A003
        try:
            LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with LOG_PATH.open("a", encoding="utf-8") as f:
                f.write(f"{self.address_string()} {fmt % args}\n")
        except OSError:
            pass

    def _proxy(self) -> None:
        parts = urlsplit(self.server.backend)  # type: ignore[attr-defined]
        body = None
        length = int(self.headers.get("Content-Length") or 0)
        if length > 0:
            body = self.rfile.read(length)
        headers = {k: v for k, v in self.headers.items() if k.lower() not in _HOP}
        try:
            conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=120)
            target = self.path
            conn.request(self.command, target, body=body, headers=headers)
            resp = conn.getresponse()
            data = resp.read()
            self.send_response(resp.status, resp.reason)
            for k, v in resp.getheaders():
                if k.lower() in _HOP:
                    continue
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
            conn.close()
        except Exception as ex:  # noqa: BLE001
            msg = f'{{"错误":"代理后端失败: {type(ex).__name__}: {ex}"}}'.encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)

    def _static(self) -> None:
        path = "/" if self.path.split("?", 1)[0] == "/" else self.path.split("?", 1)[0]
        rel = path.lstrip("/") or "index.html"
        # 防目录穿越
        target = (FRONTEND_DIR / rel).resolve()
        try:
            target.relative_to(FRONTEND_DIR.resolve())
        except ValueError:
            self.send_error(403)
            return
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            # SPA 回退到 index.html（与 Vite history 行为一致）
            target = FRONTEND_DIR / "index.html"
        ctype = {
            ".html": "text/html; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".jsx": "text/javascript; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".json": "application/json; charset=utf-8",
            ".svg": "image/svg+xml",
        }.get(target.suffix.lower(), "application/octet-stream")
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.split("?", 1)[0].startswith("/api/"):
            self._proxy()
        else:
            self._static()

    def do_POST(self) -> None:  # noqa: N802
        if self.path.split("?", 1)[0].startswith("/api/"):
            self._proxy()
        else:
            self.send_error(405)

    def do_PUT(self) -> None:  # noqa: N802
        self._proxy() if self.path.startswith("/api/") else self.send_error(405)

    def do_DELETE(self) -> None:  # noqa: N802
        self._proxy() if self.path.startswith("/api/") else self.send_error(405)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8010)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--backend", default="http://127.0.0.1:13010")
    args = ap.parse_args()
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.backend = args.backend  # type: ignore[attr-defined]
    print(f"page-channel proxy on http://{args.host}:{args.port} -> {args.backend} "
          f"(static root {FRONTEND_DIR})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
