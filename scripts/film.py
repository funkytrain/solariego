"""Navegar volúmenes escaneados del Internet Archive (libros impresos, protocolos o registros digitalizados) por
número de imagen. `film_sheet` arma una hoja de contactos (recortes rotulados de muchas páginas) para que una sola
lectura diga hacia dónde seguir una búsqueda binaria; `film_page` guarda una imagen.
"""
from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import quote

from common import ROOT, SourceError, get

FILM_CACHE = ROOT / ".cache" / "film"

PRESETS = {
    # fracciones x0,y0,x1,y1 de la imagen
    "full": (0.0, 0.0, 1.0, 1.0),
    "cabecera": (0.0, 0.0, 1.0, 0.18),
    "margen": (0.0, 0.0, 0.3, 1.0),        # nombres al margen en libros sacramentales
    "izquierda": (0.0, 0.0, 0.55, 1.0),
    "derecha": (0.45, 0.0, 1.0, 1.0),
}

def film_page(identifier: str, n: int) -> Path:
    dest = FILM_CACHE / identifier / f"n{n}.jpg"
    if not dest.exists():
        r = get(f"https://archive.org/download/{quote(identifier)}/page/n{n}.jpg", cache_days=0)
        if r.status != 200 or "image" not in r.content_type:
            raise SourceError(f"No image {identifier} n{n} (HTTP {r.status}, {r.content_type})")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(r.content)
    return dest


def _pages(spec: str, count: int | None) -> list[int]:
    if ":" in spec:
        parts = [int(p) for p in spec.split(":")]
        a, b = parts[0], parts[1]
        if count:
            if count == 1:
                return [a]
            return sorted({round(a + i * (b - a) / (count - 1)) for i in range(count)})
        step = parts[2] if len(parts) > 2 else 1
        return list(range(a, b + 1, step))
    return [int(p) for p in spec.split(",")]


def film_sheet(identifier: str, pages: str, out: str, count: int | None = None, box: str = "full",
               cols: int = 4, tile_width: int = 700) -> dict:
    from PIL import Image, ImageDraw, ImageFont

    frac = PRESETS[box] if box in PRESETS else tuple(float(v) for v in box.split(","))
    ns = _pages(pages, count)
    if len(ns) > 40:
        raise SourceError("Como mucho 40 páginas por hoja; usa --count para muestrear un intervalo.")
    tiles = []
    for n in ns:
        im = Image.open(film_page(identifier, n)).convert("L")
        W, H = im.size
        c = im.crop((int(frac[0] * W), int(frac[1] * H), int(frac[2] * W), int(frac[3] * H)))
        c = c.resize((tile_width, max(1, int(c.height * tile_width / c.width))))
        tiles.append((n, c))
    th = max(t.height for _, t in tiles) + 50
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("L", (cols * (tile_width + 10), rows * th), 255)
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.load_default(size=36)
    except TypeError:
        font = ImageFont.load_default()
    for i, (n, t) in enumerate(tiles):
        x, y = (i % cols) * (tile_width + 10), (i // cols) * th
        draw.rectangle([x, y, x + tile_width, y + 44], fill=0)
        draw.text((x + 8, y + 4), f"n{n}", fill=255, font=font)
        sheet.paste(t, (x, y + 48))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=85)
    return {"saved": out, "identifier": identifier, "pages": ns, "box": box,
            "siguiente": "Lee la hoja; estrecha el intervalo alrededor del objetivo y repite; después "
                         "`film-page` de la imagen exacta (con --project para guardarla como evidencia)."}
