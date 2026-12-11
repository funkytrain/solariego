"""Puente de solo lectura a GenHelper (Rayzes). Se ejecuta con el Python del venv de GenHelper, nunca con el
del registro, en un proceso aparte lanzado por genhelper.py:

    <genhelper>\\venv\\Scripts\\python.exe -I -B genhelper_puente.py --genhelper DIR --export FICHERO
        --analisis inconsistencias|extremos|testigos --proteger RUTA [--proteger RUTA ...]

Garantías (además de la comparación de listados que hace genhelper.py antes y después):
  * -B y sys.dont_write_bytecode: no se escriben .pyc dentro de GenHelper;
  * un audit hook bloquea toda escritura (open para escribir, mkdir, remove, rename, copias…) dentro de las
    rutas protegidas, y toda conexión de red (los datos del árbol no salen del equipo);
  * solo se llaman funciones puras de GenHelper; sus archivos de decisiones (confirmed_links.json,
    dismissed_inconsistencies.json, gen_record_dates.json) se LEEN, nunca se escriben;
  * nunca se usa el write-back ni la sincronización con la API de GenHelper.

Salida: un único JSON por stdout. Los avisos de Streamlit y similares van a stderr.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.dont_write_bytecode = True
_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _AQUI)  # para proteger.py (solo biblioteca estándar)

from proteger import Protegidas  # noqa: E402

_EVENTOS_ESCRITURA = {
    "os.mkdir": (0,), "os.remove": (0,), "os.rmdir": (0,), "os.rename": (0, 1), "os.link": (0, 1),
    "os.symlink": (0, 1), "os.truncate": (0,), "os.chmod": (0,), "os.utime": (0,), "os.chown": (0,),
    "shutil.copyfile": (1,), "shutil.copymode": (1,), "shutil.copystat": (1,), "shutil.copytree": (1,),
    "shutil.move": (0, 1), "shutil.rmtree": (0,), "shutil.unpack_archive": (1,),
}
_FLAGS_ESCRITURA = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC
_RED = {"socket.connect", "socket.getaddrinfo", "socket.bind", "socket.sendto", "urllib.Request", "http.client.connect"}
_LOCAL = {"127.0.0.1", "localhost", "::1", "", "0.0.0.0", None}


def _destino_local(evento: str, args: tuple) -> bool:
    """asyncio crea en Windows un par de sockets en 127.0.0.1: eso no sale del equipo y se permite."""
    try:
        if evento == "socket.getaddrinfo":
            return args[0] in _LOCAL
        if evento in ("socket.connect", "socket.bind", "socket.sendto"):
            dire = args[-1]
            return isinstance(dire, tuple) and dire[0] in _LOCAL
    except (IndexError, TypeError):
        pass
    return False
PROT = Protegidas()
BLOQUEOS: list[str] = []


class Bloqueado(RuntimeError):
    pass


def _auditoria(evento: str, args: tuple) -> None:
    if evento in _RED:
        if _destino_local(evento, args):
            return
        BLOQUEOS.append(f"red: {evento} {args[-1] if args else ''}")
        raise Bloqueado(f"PROTEGIDA: el puente a GenHelper no usa la red ({evento} bloqueado).")
    if evento == "open":
        if len(args) < 3:
            return
        path, mode, flags = args[:3]
        escribe = (any(c in mode for c in "wax+") if isinstance(mode, str)
                   else bool((flags or 0) & _FLAGS_ESCRITURA))
        if not escribe:
            return
        destinos = [path]
    else:
        pos = _EVENTOS_ESCRITURA.get(evento)
        if pos is None:
            return
        destinos = [args[i] for i in pos if i < len(args)]
    for d in destinos:
        if d is None or isinstance(d, int):
            continue
        ruta = PROT.contiene(d)
        if ruta:
            BLOQUEOS.append(f"{evento}: {d}")
            raise Bloqueado(f"PROTEGIDA: {evento} sobre {d} bloqueado (dentro de {ruta}).")


class AlmacenSoloLectura:
    """Sustituto de ConfirmedLinksStore: lee confirmed_links.json y nunca lo crea ni lo escribe."""

    def __init__(self, path: str):
        self._path = path
        self._data: dict = {}

    def load(self) -> None:
        try:
            with open(self._path, encoding="utf-8") as f:
                self._data = json.load(f)
        except (OSError, ValueError):
            self._data = {}
        for k in ("witness_links", "gramps_links", "event_links", "meta"):
            self._data.setdefault(k, {})

    def get_all(self) -> dict:
        return self._data

    def save(self, *a, **k):  # pragma: no cover - nunca se llama; por si acaso
        raise Bloqueado("PROTEGIDA: el puente a GenHelper no guarda confirmaciones.")


def _leer_json(path: str, defecto):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


def inconsistencias(raw: bytes, gh: str) -> dict:
    from modules.general import app as g
    from modules.shared.gramps_parser import parse_gramps
    from modules.shared.santoral import build_baptism_date_map
    people, families = g.parse_gramps_extended(raw)
    stats = g.compute_file_statistics(people, families)
    G = g.build_graph(people, families)
    fechas = build_baptism_date_map(parse_gramps(raw))
    issues = g.detect_inconsistencies(people, families, stats, G, fechas)
    descartadas = set(_leer_json(os.path.join(gh, "data", "dismissed_inconsistencies.json"), []))
    activas = [i for i in issues if g._dismissed_key(i) not in descartadas]
    return {
        "umbrales": {k: stats.get(k) for k in ("marriage_age_m", "marriage_age_f", "parenthood_age",
                                               "father_age_last", "mother_age_last", "inter_birth")},
        "total": len(issues), "descartadas_por_el_usuario_en_genhelper": len(issues) - len(activas),
        "inconsistencias": [{"id": i.get("gramps_id"), "nombre": i.get("name"), "categoria": i.get("category"),
                             "detalle": i.get("detail"), "gravedad": i.get("severity")} for i in activas],
    }


def extremos(raw: bytes, gh: str) -> dict:
    from modules.general import app as g
    people, families = g.parse_gramps_extended(raw)
    stats = g.compute_file_statistics(people, families)
    ventanas = g.compute_windowed_stats(people, families)
    fechas_registros = _leer_json(os.path.join(gh, "data", "gen_record_dates.json"), {})
    filas = []
    for pid in g.find_leaf_individuals(people, families):
        p = people.get(pid, {})
        f = g.compute_feasibility(pid, people, families, stats, ventanas, fechas_registros)
        filas.append({"id": p.get("id", pid), "nombre": p.get("name"),
                      "nacimiento": p.get("birth_year") or p.get("baptism_year"),
                      "lugar": p.get("birth_place") or p.get("baptism_place"),
                      "nacimiento_padres_estimado": f.get("estimated_parent_birth"),
                      "viabilidad": f.get("feasibility"), "nacimiento_estimado": f.get("birth_year_estimated")})
    return {"lugares_con_fechas_de_registros": len(fechas_registros), "extremos": filas}


def testigos(raw: bytes, gh: str, max_pares: int = 200_000) -> dict:
    import dataclasses

    import pandas as pd
    from modules.shared.gramps_parser import parse_gramps
    from modules.testigos.dataset import build_witness_dataset
    from modules.testigos.identity_resolution import (build_candidate_pairs, prioritize_pairs,
                                                      score_candidate_pairs)
    db = parse_gramps(raw)
    almacen = AlmacenSoloLectura(os.path.join(gh, "data", "confirmed_links.json"))
    ds = build_witness_dataset(db, almacen, pd.DataFrame(), pd.DataFrame())
    conf = almacen.get_all()
    confirmados = conf.get("gramps_links", {}).get("confirmed", {}) or {}
    descartados = conf.get("gramps_links", {}).get("discarded", []) or []
    pares, truncado = build_candidate_pairs(ds.by_witness, db, set(confirmados), set(descartados),
                                            time_window=50, geo_km=150, name_threshold=0.65, max_pairs=max_pares)
    pares = prioritize_pairs(score_candidate_pairs(pares, ds.by_witness, db, ds.places_index))
    salida = []
    for p in pares:
        if p.recommendation == "different":
            continue
        d = dataclasses.asdict(p)
        br = d.get("bayesian_result") or {}
        salida.append({"testigo": d["witness_name"], "id": d["gramps_id"], "persona": d["person_name"],
                       "probabilidad": round(d.get("probability") or 0, 3), "recomendacion": d["recommendation"],
                       "actividad_testigo": [d.get("witness_year_min"), d.get("witness_year_max")],
                       "nacimiento_persona": d.get("person_birth_year"), "defuncion_persona": d.get("person_death_year"),
                       "lugares_testigo": d.get("witness_places"), "lugares_persona": d.get("person_places"),
                       "apariciones": len(ds.by_witness.get(d["witness_name"], [])),
                       "factores": br.get("feature_contributions")})
    conf_ids = {}
    for testigo, v in confirmados.items():
        gid = v.get("gramps_id") if isinstance(v, dict) else v
        conf_ids[testigo] = gid
    return {"testigos_canonicos": len(ds.by_witness), "pares_candidatos": len(pares), "truncado": truncado,
            "pares": salida, "confirmados_por_el_usuario_en_genhelper": conf_ids,
            "descartados_por_el_usuario_en_genhelper": len(descartados)}


def prueba(raw: bytes, gh: str) -> dict:
    """Comprueba las guardas del puente: una escritura en GenHelper y una conexión de red deben fallar.
    El archivo de prueba no existe ('x' = crear en exclusiva): nunca se trunca nada; si la guarda fallara,
    se borra y se informa."""
    import socket
    destino = os.path.join(gh, "data", "_prueba_genealogia_espana.tmp")
    res = {}
    try:
        with open(destino, "x", encoding="utf-8") as f:
            f.write("x")
        os.remove(destino)
        res["escritura_en_genhelper"] = "FALLO: se pudo escribir (archivo borrado)"
    except Bloqueado:
        res["escritura_en_genhelper"] = "bloqueada"
    try:
        socket.getaddrinfo("example.org", 443)
        res["red"] = "FALLO: hubo resolución DNS"
    except Bloqueado:
        res["red"] = "bloqueada"
    from modules.shared import gramps_parser  # importar GenHelper no debe dejar .pyc
    res["importacion_de_genhelper"] = "hecha"
    res["superada"] = res["escritura_en_genhelper"] == "bloqueada" and res["red"] == "bloqueada"
    return res


ANALISIS = {"inconsistencias": inconsistencias, "extremos": extremos, "testigos": testigos, "prueba": prueba}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--genhelper", required=True)
    ap.add_argument("--export", required=True)
    ap.add_argument("--analisis", required=True, choices=sorted(ANALISIS))
    ap.add_argument("--proteger", action="append", default=[])
    a = ap.parse_args()
    for r in a.proteger + [a.genhelper]:
        PROT.agregar(r)
    sys.addaudithook(_auditoria)
    sys.path.insert(0, a.genhelper)
    import gzip
    with open(a.export, "rb") as f:
        raw = f.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    try:
        res = ANALISIS[a.analisis](raw, a.genhelper)
        res = {"ok": True, "analisis": a.analisis, **res}
    except Bloqueado as e:
        res = {"ok": False, "error": str(e)}
    except Exception as e:  # el error de GenHelper se devuelve, no se esconde
        res = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    res["bloqueos"] = BLOQUEOS
    sys.stdout.buffer.write(json.dumps(res, ensure_ascii=False, default=str).encode("utf-8"))
    return 0 if res["ok"] else 3


if __name__ == "__main__":
    sys.exit(main())
