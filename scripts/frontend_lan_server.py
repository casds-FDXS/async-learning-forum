from __future__ import annotations

import argparse
import http.server
import socketserver
import urllib.error
import urllib.request
from pathlib import Path


class LanFrontendHandler(http.server.SimpleHTTPRequestHandler):
    backend_api_base = "http://127.0.0.1:8080/api"

    def end_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header(
            "Access-Control-Allow-Headers",
            "Accept, Authorization, Content-Type, Origin, X-Admin-Token, X-Requested-With",
        )
        super().end_headers()

    def do_OPTIONS(self) -> None:
        self.send_response(200)
        self.end_headers()

    def do_GET(self) -> None:
        if self.path.startswith("/api"):
            self.proxy_api()
            return
        super().do_GET()

    def do_POST(self) -> None:
        if self.path.startswith("/api"):
            self.proxy_api()
            return
        self.send_error(405, "Method not allowed")

    def proxy_api(self) -> None:
        suffix = self.path[len("/api") :]
        target_url = f"{self.backend_api_base}{suffix}"
        body = None
        if self.command in {"POST", "PUT", "PATCH"}:
            content_length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(content_length) if content_length else None

        headers = {
            key: value
            for key, value in self.headers.items()
            if key.lower() not in {"host", "content-length", "connection", "accept-encoding"}
        }
        request = urllib.request.Request(target_url, data=body, headers=headers, method=self.command)

        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                payload = response.read()
                self.send_response(response.status)
                for key, value in response.headers.items():
                    if key.lower() not in {"transfer-encoding", "connection"}:
                        self.send_header(key, value)
                self.end_headers()
                self.wfile.write(payload)
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            self.send_response(exc.code)
            for key, value in exc.headers.items():
                if key.lower() not in {"transfer-encoding", "connection"}:
                    self.send_header(key, value)
            self.end_headers()
            self.wfile.write(payload)
        except Exception as exc:  # noqa: BLE001
            message = (
                '{"success": false, "message": "前端代理无法连接后端 API，'
                '请确认后端服务已启动。"}'
            ).encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(message)))
            self.end_headers()
            self.wfile.write(message)


class ThreadingTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve frontend files and proxy /api to Django.")
    parser.add_argument("--bind", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5500)
    parser.add_argument("--directory", default="Tzy1234")
    parser.add_argument("--backend-api-base", default="http://127.0.0.1:8080/api")
    args = parser.parse_args()

    directory = Path(args.directory).resolve()

    class Handler(LanFrontendHandler):
        backend_api_base = args.backend_api_base.rstrip("/")

        def __init__(self, *handler_args, **handler_kwargs):
            super().__init__(*handler_args, directory=str(directory), **handler_kwargs)

    with ThreadingTCPServer((args.bind, args.port), Handler) as httpd:
        print(f"Serving frontend on http://{args.bind}:{args.port}/")
        print(f"Proxying /api to {Handler.backend_api_base}")
        httpd.serve_forever()


if __name__ == "__main__":
    main()
