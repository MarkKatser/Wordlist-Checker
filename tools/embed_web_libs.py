"""
Собирает web/libraries.embedded.js (JSZip + pdf.js + worker из строки) и вшивает его в web/index.html
между <!--BEGIN_WEB_LIBS--> и <!--END_WEB_LIBS--> — для открытия одного index.html с телефона (file://).

Запуск: python tools/embed_web_libs.py
Источники: web/vendor/*.min.js (если есть), иначе скачивание с jsdelivr.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    import urllib.request
except ImportError:
    urllib = None  # type: ignore

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "web" / "vendor"
OUT = ROOT / "web" / "libraries.embedded.js"

URLS = {
    "jszip.min.js": "https://cdn.jsdelivr.net/npm/jszip@3.10.1/dist/jszip.min.js",
    "pdf.min.js": "https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/legacy/build/pdf.min.js",
    "pdf.worker.min.js": "https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/legacy/build/pdf.worker.min.js",
}


def ensure_file(name: str) -> str:
    p = VENDOR / name
    if p.exists():
        return p.read_text(encoding="utf-8")
    if not urllib:
        raise SystemExit(f"Нет {p} и нет urllib для скачивания.")
    VENDOR.mkdir(parents=True, exist_ok=True)
    url = URLS[name]
    print("Скачиваю", url)
    urllib.request.urlretrieve(url, p)  # noqa: S310
    return p.read_text(encoding="utf-8")


def main() -> None:
    jszip = ensure_file("jszip.min.js")
    pdf = ensure_file("pdf.min.js")
    worker = ensure_file("pdf.worker.min.js")

    setup = (
        "\n;(function(){\n"
        'if (typeof pdfjsLib !== "undefined") {\n'
        "  try {\n"
        f"    pdfjsLib.GlobalWorkerOptions.workerSrc = URL.createObjectURL(new Blob([{json.dumps(worker)}], "
        "      { type: 'application/javascript' }));\n"
        "  } catch (e) { console.warn('pdf worker', e); }\n"
        "}\n})();\n"
    )

    OUT.write_text(jszip + "\n" + pdf + setup, encoding="utf-8")
    n = OUT.stat().st_size
    print(f"OK: {OUT} ({n // 1024} KB)")
    inline_libs_into_index_html()


def inline_libs_into_index_html() -> None:
    """Вшивает библиотеки в web/index.html — один файл открывается с телефона по file://."""
    import re

    idx_path = ROOT / "web" / "index.html"
    libs = OUT.read_text(encoding="utf-8")
    safe = libs.replace("</script>", "<\\/script>")
    begin = "  <!--BEGIN_WEB_LIBS-->\n"
    end = "  <!--END_WEB_LIBS-->\n"
    block_src = begin + '  <script src="libraries.embedded.js"></script>\n' + end
    block_in = begin + "  <script>\n" + safe + "\n  </script>\n" + end
    idx = idx_path.read_text(encoding="utf-8")
    if block_src in idx:
        idx = idx.replace(block_src, block_in, 1)
    elif begin in idx and end in idx:
        pat = re.compile(
            r"  <!--BEGIN_WEB_LIBS-->.*?  <!--END_WEB_LIBS-->\n",
            re.DOTALL,
        )
        idx_new, n = pat.subn(block_in, idx, count=1)
        if n != 1:
            print("Предупреждение: не удалось заменить блок BEGIN_WEB_LIBS в index.html")
            return
        idx = idx_new
    else:
        print("Предупреждение: маркеры BEGIN_WEB_LIBS / END_WEB_LIBS не найдены — index.html не трогаем.")
        return
    idx_path.write_text(idx, encoding="utf-8")
    print(f"OK: библиотеки вшиты в {idx_path} (один HTML для iPhone / file://)")


if __name__ == "__main__":
    main()
