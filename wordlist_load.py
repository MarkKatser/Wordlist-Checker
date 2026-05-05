"""
Загрузка вордлиста из CSV, Word (.docx) или PDF (.pdf).
"""

from __future__ import annotations

import csv
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

EN_HEADER_KEYS = frozenset(
    {"en", "english", "word", "term", "phrase", "word / phrase", "word/phrase"}
)
RU_HEADER_KEYS = frozenset({"ru", "russian", "translation", "перевод"})


def _cell_text(tc: ET.Element) -> str:
    parts: list[str] = []
    for el in tc.iter():
        if el.tag == f"{{{W_NS}}}t" and el.text:
            parts.append(el.text)
    return "".join(parts).strip()


def _table_rows(tbl: ET.Element) -> list[list[str]]:
    rows: list[list[str]] = []
    for tr in tbl:
        if tr.tag != f"{{{W_NS}}}tr":
            continue
        cells: list[str] = []
        for tc in tr:
            if tc.tag == f"{{{W_NS}}}tc":
                cells.append(_cell_text(tc))
        rows.append(cells)
    return rows


def _normalize_header(s: str) -> str:
    return " ".join(s.lower().split())


def _find_col(row: list[str], keys: frozenset[str]) -> int | None:
    for i, cell in enumerate(row):
        hnorm = _normalize_header(cell)
        if hnorm in keys:
            return i
        for k in keys:
            if k in hnorm or hnorm in k:
                return i
    return None


def _rows_to_pairs(rows: list[list[str]]) -> list[tuple[str, str]]:
    if not rows:
        return []
    first = rows[0]
    if not first:
        return []

    joined = " ".join(first).lower()
    looks_header = any(
        w in joined
        for w in ("definition", "translation", "example", "перевод", "пример", "определение")
    )

    if looks_header:
        i_en = _find_col(first, EN_HEADER_KEYS)
        i_ru = _find_col(first, RU_HEADER_KEYS)
        if i_en is None:
            i_en = 0
        if i_ru is None:
            i_ru = len(first) - 1 if len(first) >= 2 else 0
        data_rows = rows[1:]
    else:
        if len(first) == 2:
            i_en, i_ru = 0, 1
        elif len(first) >= 4:
            i_en, i_ru = 0, len(first) - 1
        else:
            i_en, i_ru = 0, min(1, len(first) - 1)
        data_rows = rows

    out: list[tuple[str, str]] = []
    for row in data_rows:
        if i_en >= len(row) or i_ru >= len(row):
            continue
        en = row[i_en].strip()
        ru = row[i_ru].strip()
        if en and ru:
            out.append((en, ru))
    return out


def load_wordlist_docx(path: Path) -> list[tuple[str, str]]:
    words: list[tuple[str, str]] = []
    with zipfile.ZipFile(path, "r") as zf:
        try:
            xml_bytes = zf.read("word/document.xml")
        except KeyError:
            return words

    root = ET.fromstring(xml_bytes)
    for tbl in root.iter():
        if tbl.tag != f"{{{W_NS}}}tbl":
            continue
        rows = _table_rows(tbl)
        words.extend(_rows_to_pairs(rows))
    return words


def load_wordlist_csv(path: Path) -> list[tuple[str, str]]:
    words: list[tuple[str, str]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        first = f.readline()
        f.seek(0)
        semi = first.count(";")
        comma = first.count(",")
        tab = first.count("\t")
        if tab >= max(semi, comma, 1) and tab > 0:
            delim = "\t"
        elif semi >= comma:
            delim = ";"
        else:
            delim = ","
        reader = csv.DictReader(f, delimiter=delim)
        for row in reader:
            nrow: dict[str, str] = {}
            for k, v in row.items():
                if k is None:
                    continue
                key = k.strip().lower()
                if not key:
                    continue
                nrow[key] = (v or "").strip()

            en = nrow.get("en") or nrow.get("english") or nrow.get("term") or ""
            ru = nrow.get("ru") or nrow.get("russian") or nrow.get("translation") or ""
            if en and ru:
                words.append((en, ru))
    return words


def pdfplumber_available() -> bool:
    try:
        import pdfplumber  # noqa: F401

        return True
    except ImportError:
        return False


def _pdf_text_fallback_rows(page) -> list[list[str]]:
    """Строки из «сырого» текста страницы: ; табуляция или большой пробел."""
    text = page.extract_text() or ""
    rows: list[list[str]] = []
    for line in text.splitlines():
        line = line.strip()
        if len(line) < 2:
            continue
        parts: list[str] = []
        if ";" in line:
            parts = [p.strip() for p in line.split(";")]
        elif "\t" in line:
            parts = [p.strip() for p in line.split("\t")]
        else:
            parts = [p.strip() for p in re.split(r"\s{2,}", line) if p.strip()]
        if len(parts) >= 2:
            rows.append(parts)
    return rows


def load_wordlist_pdf(path: Path) -> list[tuple[str, str]]:
    if not pdfplumber_available():
        return []
    import pdfplumber

    from_tables: list[tuple[str, str]] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables() or []:
                norm = [[(c or "").strip() for c in row] for row in table if row]
                norm = [r for r in norm if any(cell for cell in r)]
                if norm:
                    from_tables.extend(_rows_to_pairs(norm))

        if from_tables:
            return from_tables

        fallback_rows: list[list[str]] = []
        for page in pdf.pages:
            fallback_rows.extend(_pdf_text_fallback_rows(page))

    if not fallback_rows:
        return []
    return _rows_to_pairs(fallback_rows)


def load_wordlist(path: Path) -> list[tuple[str, str]]:
    if not path.exists():
        return []
    suf = path.suffix.lower()
    if suf == ".docx":
        return load_wordlist_docx(path)
    if suf == ".doc":
        return []
    if suf == ".pdf":
        return load_wordlist_pdf(path)
    return load_wordlist_csv(path)
