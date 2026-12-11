"""Nomenclátor: lugar -> parroquia(s), diócesis por fechas, archivo que custodia los libros.

Datos en assets/nomenclator/*.yaml (conocimiento público, sin datos personales); fuentes y archivos en
_fuentes.yaml. Cada dato lleva su estado (verificado, secundario, inferido, sin_verificar).

El emparejado lugar de Gramps -> entrada del nomenclátor de cada árbol vive en arboles/<árbol>/lugares.yaml
(solo IDs de lugar de Gramps e IDs del nomenclátor: se sube a git).
"""
from __future__ import annotations

import unicodedata
from collections import Counter
from pathlib import Path

import yaml

from common import ARBOLES, SourceError, comprobar_escritura

DIR = Path(__file__).resolve().parent.parent / "assets" / "nomenclator"
ESTADOS = ("verificado", "secundario", "inferido", "sin_verificar")


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(s.replace("'", " ").replace("-", " ").split())


def cargar() -> tuple[dict, list[dict]]:
    base = yaml.safe_load((DIR / "_fuentes.yaml").read_text(encoding="utf-8")) or {}
    lugares, vistos = [], set()
    for f in sorted(DIR.glob("*.yaml")):
        if f.name.startswith("_"):
            continue
        d = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        for l in d.get("lugares") or []:
            if l["id"] in vistos:
                raise SourceError(f"nomenclátor: id repetido {l['id']} ({f.name})")
            vistos.add(l["id"])
            l["region"] = d.get("region", f.stem)
            lugares.append(l)
    return base, lugares


def validar() -> dict:
    """Comprobaciones mecánicas del nomenclátor: estados válidos, fuentes y archivos conocidos."""
    base, lugares = cargar()
    fuentes, archivos = base.get("fuentes", {}), base.get("archivos", {})
    errores = []
    for l in lugares:
        for d in l.get("diocesis") or []:
            if d.get("estado") not in ESTADOS:
                errores.append(f"{l['id']}: estado de diócesis no válido: {d.get('estado')}")
            if d.get("fuente") and d["fuente"] not in fuentes:
                errores.append(f"{l['id']}: fuente desconocida {d['fuente']}")
        for p in l.get("parroquias") or []:
            if p.get("estado") not in ESTADOS:
                errores.append(f"{l['id']}: estado de parroquia no válido en {p.get('nombre')}")
        arch = l.get("archivo") or []
        for a in [arch] if isinstance(arch, str) else arch:
            if a not in archivos:
                errores.append(f"{l['id']}: archivo desconocido {a}")
    claves = Counter(k for l in lugares for k in _claves(l))
    repetidas = sorted(k for k, n in claves.items() if n > 1)
    return {"lugares": len(lugares), "errores": errores, "nombres_ambiguos": repetidas}


def _claves(l: dict) -> set[str]:
    return {_norm(x) for x in [l["nombre"], l["id"].replace("-", " "), *(l.get("variantes") or [])]}


def diocesis_en(l: dict, anio: int) -> list[dict]:
    res = []
    for d in l.get("diocesis") or []:
        desde = d.get("desde") if d.get("desde") is not None else -10**6
        hasta = d.get("hasta") if d.get("hasta") is not None else 10**6
        if desde <= anio < hasta:
            res.append(d)
    return res


def _expandir(l: dict, base: dict, anio: int | None) -> dict:
    fuentes, archivos = base.get("fuentes", {}), base.get("archivos", {})
    e = dict(l)
    usadas = {d["fuente"] for d in l.get("diocesis") or [] if d.get("fuente")}
    usadas |= {p["fuente"] for p in l.get("parroquias") or [] if p.get("fuente")}
    e["fuentes"] = {k: fuentes[k] for k in sorted(usadas) if k in fuentes}
    arch = l.get("archivo") or []
    e["archivo"] = [{"id": a, **archivos.get(a, {})} for a in ([arch] if isinstance(arch, str) else arch)]
    if anio is not None:
        e["diocesis_en_anio"] = {"anio": anio, "diocesis": diocesis_en(l, anio)}
    return e


def buscar(texto: str, anio: int | None = None) -> dict:
    base, lugares = cargar()
    q = _norm(texto)
    exactos = [l for l in lugares if q in _claves(l)]
    if not exactos:
        exactos = [l for l in lugares if any(q in k for k in _claves(l))]
    if not exactos:
        return {"consulta": texto, "resultados": [],
                "nota": "No está en el nomenclátor. Comprueba parroquia, diócesis histórica y archivo a mano y "
                        "añade la entrada en assets/nomenclator/ con su fuente y estado."}
    return {"consulta": texto, "resultados": [_expandir(l, base, anio) for l in exactos]}


def _ruta_mapa(arbol: str) -> Path:
    return ARBOLES / arbol / "lugares.yaml"


def _leer_mapa(arbol: str) -> dict:
    p = _ruta_mapa(arbol)
    return ((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("lugares") or {}) if p.exists() else {}


def arbol(nombre: str, emparejar: bool = False, asignar: tuple[str, str] | None = None) -> dict:
    """Lugares de Gramps del árbol con su entrada del nomenclátor; --emparejar añade las coincidencias únicas
    por nombre exacto; --asignar LUGAR ID fija una a mano (ID 'no' la quita)."""
    import arbol as arbol_mod  # import tardío: evita el ciclo con gr.py

    datos = arbol_mod.cargar(nombre)
    base, lugares = cargar()
    por_id = {l["id"]: l for l in lugares}
    mapa = _leer_mapa(nombre)
    usos = Counter(e.get("lugar") for e in datos["eventos"].values() if e.get("lugar"))

    cambios = 0
    if asignar:
        lid, nid = asignar
        if lid not in datos["lugares"]:
            raise SourceError(f"lugar {lid} no está en la importación de {nombre}")
        if nid == "no":
            cambios += mapa.pop(lid, None) is not None
        else:
            if nid not in por_id:
                raise SourceError(f"{nid} no está en el nomenclátor")
            mapa[lid] = {"nomenclator": nid, "nombre_gramps": datos["lugares"][lid]["nombre"], "modo": "manual"}
            cambios += 1
    if emparejar:
        for lid, lg in datos["lugares"].items():
            if lid in mapa:
                continue
            cand = [l for l in lugares if _norm(lg["nombre"]) in _claves(l)]
            if len(cand) == 1:
                mapa[lid] = {"nomenclator": cand[0]["id"], "nombre_gramps": lg["nombre"], "modo": "automatico"}
                cambios += 1
    if cambios:
        p = comprobar_escritura(_ruta_mapa(nombre))
        p.write_text(f"# Lugar de Gramps -> entrada del nomenclátor, árbol '{nombre}'.\n"
                     "# modo: automatico (nombre exacto, único) | manual (gr.py nomenclator --arbol A --asignar LUGAR ID)\n"
                     + yaml.safe_dump({"lugares": dict(sorted(mapa.items()))}, allow_unicode=True, sort_keys=False,
                                      width=120),
                     encoding="utf-8")

    filas, sin = [], []
    for lid, lg in sorted(datos["lugares"].items(), key=lambda x: (-usos[x[0]], x[0])):
        m = mapa.get(lid)
        if m and m["nomenclator"] in por_id:
            l = por_id[m["nomenclator"]]
            estados = sorted({d.get("estado") for d in l.get("diocesis") or []})
            filas.append({"lugar": lid, "nombre": lg["nombre"], "eventos": usos[lid], "nomenclator": l["id"],
                          "region": l["region"], "modo": m.get("modo"), "estados_diocesis": estados})
        else:
            sin.append({"lugar": lid, "nombre": lg["nombre"], "eventos": usos[lid]})
    eventos_total = sum(usos.values())
    eventos_ok = sum(f["eventos"] for f in filas)
    return {
        "arbol": nombre, "cambios_guardados": cambios,
        "lugares": len(datos["lugares"]), "emparejados": len(filas), "sin_emparejar": len(sin),
        "eventos_con_lugar_emparejado": f"{eventos_ok}/{eventos_total}",
        "por_region": dict(Counter(f["region"] for f in filas)),
        "solo_inferido_o_sin_verificar": [f for f in filas
                                          if not set(f["estados_diocesis"]) & {"verificado", "secundario"}][:40],
        "sin_emparejar_lista": sin,
    }
