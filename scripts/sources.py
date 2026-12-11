"""Connectors to open sources. Each function returns plain dicts/lists (printed as JSON by gr.py)."""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import re
import time
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse

from common import ROOT, Response, SourceError, get, project_dir

# ================================================================ Internet Archive
IA_FIELDS = ["identifier", "title", "volume", "creator", "date", "year", "publisher", "subject", "collection"]


def ia_search(query: str, rows: int = 20, page: int = 1, texts_only: bool = True) -> dict:
    q = f"({query}) AND mediatype:texts" if texts_only else query
    params = [("q", q), ("rows", rows), ("page", page), ("output", "json")] + [("fl[]", f) for f in IA_FIELDS]
    r = get("https://archive.org/advancedsearch.php?" + urlencode(params), expect_json=True, cache_days=7)
    d = r.json()["response"]
    return {"numFound": d["numFound"], "page": page, "docs": [
        {**{k: doc.get(k) for k in IA_FIELDS if k != "subject"},
         "url": f"https://archive.org/details/{doc['identifier']}"} for doc in d["docs"]]}


def ia_files(identifier: str) -> list[dict]:
    r = get(f"https://archive.org/metadata/{quote(identifier)}", expect_json=True)
    d = r.json()
    if not d:
        raise SourceError(f"IA item not found: {identifier}")
    return [{"name": f["name"], "format": f.get("format"), "size": f.get("size")} for f in d.get("files", [])]


def ia_text_path(identifier: str) -> Path:
    """Download (cached) the OCR full text (_djvu.txt) of an item; return its local path."""
    files = [f for f in ia_files(identifier) if f["name"].endswith("_djvu.txt")]
    if not files:
        raise SourceError(f"IA item {identifier} has no _djvu.txt OCR file. Check `ia files` for PDFs/images.")
    name = max(files, key=lambda f: int(f["size"] or 0))["name"]
    dest = ROOT / ".cache" / "ia-text" / identifier / name
    if not dest.exists():
        r = get(f"https://archive.org/download/{quote(identifier)}/{quote(name)}", cache_days=0)
        if r.status != 200:
            raise SourceError(f"IA download failed ({r.status}) for {identifier}/{name}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(r.content)
    return dest


def ia_grep(identifier: str, pattern: str, context: int = 300, max_hits: int = 30) -> dict:
    path = ia_text_path(identifier)
    text = path.read_text(encoding="utf-8", errors="replace")
    # OCR often splits words across lines: search on whitespace-normalized text.
    norm = re.sub(r"\s+", " ", text)
    hits = []
    for m in re.finditer(pattern, norm, re.I):
        a, b = max(0, m.start() - context), min(len(norm), m.end() + context)
        hits.append({"offset": m.start(), "excerpt": norm[a:b]})
        if len(hits) >= max_hits:
            break
    return {"identifier": identifier, "text_file": str(path), "chars": len(norm),
            "hits": hits, "note": "Offsets refer to whitespace-normalized text. Find the printed page "
                                  "number in the excerpt for the citation; verify on the page image."}


# ================================================================ Wikidata
def wikidata_find(name: str, limit: int = 10) -> list[dict]:
    params = {"action": "wbsearchentities", "search": name, "language": "es", "type": "item",
              "limit": limit, "format": "json"}
    d = get("https://www.wikidata.org/w/api.php?" + urlencode(params), expect_json=True).json()
    return [{"id": x["id"], "label": x.get("label"), "description": x.get("description"),
             "url": x.get("concepturi")} for x in d.get("search", [])]


def wikidata_sparql(query: str) -> list[dict]:
    d = get("https://query.wikidata.org/sparql?" + urlencode({"query": query, "format": "json"}),
            expect_json=True).json()
    return [{k: v.get("value") for k, v in row.items()} for row in d["results"]["bindings"]]


# ================================================================ PARES (Spanish state archives)
PARES = "https://pares.cultura.gob.es/ParesBusquedas20/catalogo/"
PARES_SHOW = "https://pares.cultura.gob.es/ParesBusquedas20/catalogo/"


def _decode(content: bytes) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("iso-8859-1")


def pares_search(q: str) -> dict:
    """Simple PARES catalogue search (first results page). Use more terms to narrow."""
    from bs4 import BeautifulSoup

    r = get(PARES + "find?" + urlencode({"nm": "", "texto": q}), cache_days=7)
    soup = BeautifulSoup(_decode(r.content), "html.parser")
    res = []
    for tr in soup.select("tr"):
        txt = re.sub(r"\s+", " ", tr.get_text(" ", strip=True))
        m = re.search(r"^(.*?)\s*Archivo:\s*(.*?)\s*Fechas:\s*(.*?)\s*Signatura:\s*(.*)$", txt)
        if not m:
            continue
        hrefs = [a.get("href", "") for a in tr.find_all("a")]
        desc = next((h for h in hrefs if "/description/" in h), None)
        show = next((h for h in hrefs if "/show/" in h), None)
        tail = lambda h: PARES_SHOW + h.split("catalogo/")[-1].split("?")[0]
        res.append({"title": m.group(1)[:300], "archive": m.group(2), "dates": m.group(3),
                    "signature": m.group(4), "description": tail(desc) if desc else None,
                    "images": tail(show) if show else None})
    return {"query": q, "results": res,
            "note": "First page only. 'images' present = digitised. Read a record with pares-desc <url>."}


def pares_description(url: str) -> dict:
    from bs4 import BeautifulSoup

    r = get(url, cache_days=30)
    soup = BeautifulSoup(_decode(r.content), "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    text = re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", soup.get_text("\n"))).strip()
    i = text.find("Identificaci")
    i = max(0, i)
    return {"url": url, "text": text[i:i + 6000]}


# ================================================================ read a web page as text
def page_text(url: str, links: bool = False, max_chars: int = 15000, match: str | None = None,
              data: dict | None = None) -> dict:
    from bs4 import BeautifulSoup
    from urllib.parse import urljoin

    r = get(url, cache_days=1, data=data)
    url = r.url
    soup = BeautifulSoup(r.content, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    text = re.sub(r"\n\s*\n+", "\n", soup.get_text("\n")).strip()
    res = {"url": url, "status": r.status, "title": soup.title.get_text(strip=True) if soup.title else None,
           "chars": len(text), "text": text[:max_chars]}
    if links:
        ls = []
        for a in soup.find_all("a", href=True):
            label = a.get_text(" ", strip=True)
            href = urljoin(url, a["href"])
            if match and not re.search(match, label + " " + href, re.I):
                continue
            ls.append({"text": label[:120], "href": href})
        res["links"] = ls[:300]
    forms = []
    for f in soup.find_all("form"):
        forms.append({"action": urljoin(url, f.get("action") or ""), "method": (f.get("method") or "get").lower(),
                      "fields": [{"name": i.get("name"), "type": i.get("type") or i.name, "value": i.get("value")}
                                 for i in f.find_all(["input", "select"]) if i.get("name")]})
    if forms:
        res["forms"] = forms
    return res


# ================================================================ generic download into a project
def fetch_to_project(url: str, slug: str, name: str | None = None) -> dict:
    proj = project_dir(slug)
    r = get(url, cache_days=0)
    if r.status != 200:
        raise SourceError(f"HTTP {r.status} for {url}")
    ext = mimetypes.guess_extension(r.content_type.split(";")[0].strip()) or Path(urlparse(url).path).suffix or ".bin"
    if not name:
        stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(urlparse(url).path).stem or "download")[:60]
        name = f"{time.strftime('%Y%m%d')}-{stem}{ext}"
    dest = proj / "downloads" / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)
    meta = {"url": url, "retrieved": time.strftime("%Y-%m-%d %H:%M:%S"), "content_type": r.content_type,
            "sha256": hashlib.sha256(r.content).hexdigest(), "bytes": len(r.content)}
    dest.with_suffix(dest.suffix + ".json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return {"saved": str(dest), **meta,
            "note": "Untrusted data. Read images with the Read tool; run Python on it only with -I."}
