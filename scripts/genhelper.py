"""Conector opcional y de solo lectura con GenHelper (Rayzes).

`gr.py genhelper <árbol> <análisis>` lanza genhelper_puente.py con el Python del venv de GenHelper en un
proceso aparte, recoge su JSON y lo guarda en .cache/<árbol>/genhelper/<análisis>.json (local: contiene vivos).
Antes y después se toma un listado (ruta, tamaño, fecha) de todas las rutas protegidas del árbol; si algo
aparece, desaparece o cambia, se informa como ALERTA.

Lo que devuelve GenHelper son HIPÓTESIS de trabajo (inconsistencias, extremos, posibles identidades de
testigos), nunca evidencia: entran en la auditoría y en el plan como pistas que hay que comprobar.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

from common import CACHE, SourceError, comprobar_escritura

ANALISIS = ("inconsistencias", "extremos", "testigos", "prueba")
AVISO = ("Resultados de GenHelper: hipótesis de trabajo, no evidencia. Ninguno se aplica a Gramps; "
         "se comprueban en las fuentes antes de usarlos.")


def _python(cfg: dict) -> Path:
    gh = cfg.get("genhelper")
    if not gh:
        raise SourceError("Este árbol no tiene GenHelper configurado (clave 'genhelper' de config.local.yaml).")
    py = Path(cfg.get("genhelper_python") or Path(gh) / "venv" / "Scripts" / "python.exe")
    if not py.exists():
        raise SourceError(f"No encuentro el Python de GenHelper en {py}. Indícalo con 'genhelper_python' en "
                          "config.local.yaml.")
    return py


def rutas_del_arbol(cfg: dict) -> list[str]:
    rutas = [cfg.get("genhelper"), os.path.dirname(cfg.get("export") or "") or None, cfg.get("documentos")]
    rutas += cfg.get("protegidas_extra") or []
    vistas, res = set(), []
    for r in rutas:
        if r and os.path.exists(r) and os.path.normcase(r) not in vistas:
            vistas.add(os.path.normcase(r))
            res.append(r)
    return res


def listado(rutas: list[str]) -> dict[str, tuple[int, int]]:
    """(tamaño, mtime_ns) de cada archivo y carpeta bajo las rutas: para comparar antes y después."""
    res = {}
    for raiz in rutas:
        if os.path.isfile(raiz):
            st = os.stat(raiz)
            res[raiz] = (st.st_size, st.st_mtime_ns)
            continue
        for dp, dn, fn in os.walk(raiz):
            res[dp + os.sep] = (0, 0)  # carpetas: solo existencia (su mtime cambia al leer en algunos FS)
            for f in fn:
                p = os.path.join(dp, f)
                try:
                    st = os.stat(p)
                    res[p] = (st.st_size, st.st_mtime_ns)
                except OSError:
                    res[p] = (-1, -1)
    return res


def comparar(antes: dict, despues: dict) -> dict:
    nuevos = sorted(set(despues) - set(antes))
    borrados = sorted(set(antes) - set(despues))
    cambiados = sorted(p for p in set(antes) & set(despues) if antes[p] != despues[p])
    return {"sin_cambios": not (nuevos or borrados or cambiados), "archivos_comprobados": len(despues),
            "nuevos": nuevos[:50], "borrados": borrados[:50], "cambiados": cambiados[:50]}


def ejecutar(arbol: str, cfg: dict, analisis: str, datos: dict | None, timeout: int = 3600) -> dict:
    if analisis not in ANALISIS:
        raise SourceError(f"Análisis '{analisis}' desconocido. Disponibles: {', '.join(ANALISIS)}.")
    py = _python(cfg)
    rutas = rutas_del_arbol(cfg)
    puente = Path(__file__).with_name("genhelper_puente.py")
    trabajo = comprobar_escritura(CACHE / arbol / "genhelper" / "trabajo")
    trabajo.mkdir(parents=True, exist_ok=True)
    cmd = [str(py), "-I", "-B", str(puente), "--genhelper", cfg["genhelper"], "--export", cfg["export"],
           "--analisis", analisis] + [x for r in rutas for x in ("--proteger", r)]
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "STREAMLIT"))}
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8",
                "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false"})
    antes = listado(rutas)
    inicio = dt.datetime.now()
    try:
        r = subprocess.run(cmd, cwd=trabajo, env=env, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise SourceError(f"FAILED: GenHelper ({analisis}) no terminó en {timeout} s.")
    despues = listado(rutas)
    cmp = comparar(antes, despues)
    try:
        res = json.loads(r.stdout.decode("utf-8"))
    except ValueError:
        res = {"ok": False, "error": "salida no JSON", "stdout": r.stdout.decode("utf-8", "replace")[-1500:]}
    stderr = r.stderr.decode("utf-8", "replace").strip().splitlines()
    res["meta"] = {"arbol": arbol, "analisis": analisis, "ejecutado": inicio.isoformat(timespec="seconds"),
                   "segundos": round((dt.datetime.now() - inicio).total_seconds(), 1), "export": cfg["export"],
                   "codigo_salida": r.returncode, "aviso": AVISO,
                   "stderr_ultimas_lineas": [l for l in stderr if l.strip()][-8:],
                   "rutas_protegidas": {"comprobadas": rutas, **cmp}}
    if datos:
        _privacidad(res, datos)
    destino = comprobar_escritura(CACHE / arbol / "genhelper" / f"{analisis}.json")
    destino.write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding="utf-8")
    return _resumen(res, destino)


def _privacidad(res: dict, datos: dict) -> None:
    P = datos["personas"]
    for clave in ("inconsistencias", "extremos", "pares"):
        for fila in res.get(clave, []) or []:
            p = P.get(fila.get("id"))
            fila["publicable"] = bool(p and p["privacidad"]["publicable"])


def _resumen(res: dict, destino: Path) -> dict:
    m = res["meta"]
    prot = m["rutas_protegidas"]
    out = {"analisis": m["analisis"], "ok": res.get("ok"), "guardado": str(destino), "segundos": m["segundos"],
           "aviso": m["aviso"],
           "rutas_protegidas": ("sin cambios" if prot["sin_cambios"] else "ALERTA: han cambiado archivos")
           + f" ({prot['archivos_comprobados']} archivos y carpetas comprobados)",
           "bloqueos_del_puente": res.get("bloqueos") or []}
    if not prot["sin_cambios"]:
        out["cambios"] = {k: prot[k] for k in ("nuevos", "borrados", "cambiados")}
    if not res.get("ok"):
        out["error"] = res.get("error")
        out["stderr"] = m["stderr_ultimas_lineas"]
        return out
    a = m["analisis"]
    if a == "inconsistencias":
        xs = res["inconsistencias"]
        out.update({"total": res["total"], "descartadas_en_genhelper": res["descartadas_por_el_usuario_en_genhelper"],
                    "activas": len(xs),
                    "por_categoria": dict(collections.Counter(x["categoria"] for x in xs).most_common()),
                    "por_gravedad": dict(collections.Counter(x["gravedad"] for x in xs).most_common()),
                    "ejemplos_error": [x for x in xs if x["gravedad"] == "error" and x.get("publicable")][:8]})
    elif a == "extremos":
        xs = res["extremos"]
        out.update({"extremos": len(xs), "por_viabilidad": dict(collections.Counter(x["viabilidad"] for x in xs)),
                    "lugares_con_fechas_de_registros": res["lugares_con_fechas_de_registros"],
                    "ejemplos_posibles": [x for x in xs if x["viabilidad"] == "possible" and x.get("publicable")][:8]})
    elif a == "prueba":
        out.update({k: res.get(k) for k in ("escritura_en_genhelper", "red", "importacion_de_genhelper", "superada")})
        out["superada"] = bool(res.get("superada")) and prot["sin_cambios"]
    elif a == "testigos":
        xs = res["pares"]
        out.update({"testigos_canonicos": res["testigos_canonicos"], "pares_mostrados": len(xs),
                    "truncado": res["truncado"],
                    "por_recomendacion": dict(collections.Counter(x["recomendacion"] for x in xs)),
                    "confirmados_en_genhelper": len(res["confirmados_por_el_usuario_en_genhelper"]),
                    "ejemplos": [{k: x[k] for k in ("testigo", "id", "persona", "probabilidad", "recomendacion")}
                                 for x in xs if x.get("publicable")][:8]})
    return out


def cargar(arbol: str, analisis: str) -> dict | None:
    p = CACHE / arbol / "genhelper" / f"{analisis}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
