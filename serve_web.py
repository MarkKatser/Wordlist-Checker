"""
Локальный HTTP-сервер для web/index.html.
На ПК: python serve_web.py
На iPhone (та же Wi‑Fi): открой в Safari адрес http://<IP_компьютера>:8765/

Достаточно открыть index.html: библиотеки уже вшиты внутрь (сборка: python tools/embed_web_libs.py).
"""

from __future__ import annotations

import contextlib
import socket
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def local_ip() -> str:
    try:
        with contextlib.closing(socket.socket(socket.AF_INET, socket.SOCK_DGRAM)) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def main() -> None:
    web_dir = Path(__file__).resolve().parent / "web"
    if not web_dir.is_dir():
        raise SystemExit(f"Нет папки {web_dir}")

    port = 8765
    root = str(web_dir)

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=root, **kwargs)

    httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    ip = local_ip()
    print(f"Сайт:  http://127.0.0.1:{port}/")
    print(f"С iPhone (та же сеть):  http://{ip}:{port}/")
    print("Останов: Ctrl+C")
    webbrowser.open(f"http://127.0.0.1:{port}/")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nОк, выход.")


if __name__ == "__main__":
    main()
