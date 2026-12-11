"""Calibración ciega (paso 8b): ocultar a la skill un tramo del árbol que el usuario ya conoce, dejar que lo
investigue con el método completo y comparar al final.

Tres órdenes:

* `calibracion-proponer <árbol>`: busca personas P (nacidas en la región elegida y en los siglos elegidos)
  cuyos antepasados de N generaciones estén en Gramps y documentados, y propone unas cuantas opciones. Al agente
  solo le enseña P (que seguirá visible) y recuentos; los nombres de lo que se ocultaría van a
  `validacion/calibracion/<árbol>/secreto/opciones.md`, que lee el usuario y nunca el agente.
* `calibracion-ocultar <árbol> --opcion K`: crea el árbol `<árbol>-cal` (importación e índice de documentos
  filtrados) y bloquea el de origen (los scripts se niegan a leerlo; el hook de calibración bloquea leer sus
  carpetas y la de documentos, salvo los archivos permitidos).
* `calibracion-revelar <árbol>`: compara lo que concluyó el proyecto de calibración (afirmaciones.yaml de
  `<árbol>-cal`) con lo que tiene Gramps y escribe `comparacion.md`; desbloquea el árbol.

Qué se oculta (para que no haya atajos):
  H  = antepasados de P hasta N generaciones y **todos** los de más arriba (si no, los tatarabuelos visibles
       delatarían los apellidos);
  D  = descendientes de H y de los de más arriba que no son P ni descendientes de P (tíos, primos…);
  S  = cónyuges de H y D;
  además: los documentos enlazados a P, a sus matrimonios y a sus hijos (nombran a padres y abuelos), los
  archivos cuyo nombre casa con alguien oculto o con P, y las notas que nombran a alguien oculto.
Se rechazan las P cuya descendencia (o sus cónyuges) cae dentro de lo oculto (matrimonios entre primos).
"""
from __future__ import annotations

import collections
import copy
import datetime as dt
import json
import random
import re
import shutil

import yaml

import arbol as arbol_mod
import gramps
import medios
import nomenclator as nom
from common import ARBOLES, CACHE, CALIBRACION, ROOT, SourceError, comprobar_escritura, config_arboles, ocultar_rutas

ANOS_P = (1690, 1800)          # nacimiento de P por defecto: padres y abuelos en el XVII–XVIII
REGION = "orihuela-alicante"   # Orihuela, Alicante y Vega Baja
TIPOS_NAC = ("Birth", "Baptism", "Christening")


def _dir(arbol: str):
    return CALIBRACION / arbol


def _estado(arbol: str) -> dict:
    p = _dir(arbol) / "estado.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _guardar(p, obj) -> None:
    comprobar_escritura(p.parent).mkdir(parents=True, exist_ok=True)
    comprobar_escritura(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


CAMPOS_PARA_GRAMPS = ("persona", "objeto", "cambio", "ahora", "propuesto", "nivel", "evidencia")


def para_gramps(arbol: str) -> list[dict]:
    """Filas para propuestas.md que salen de adjudicar la calibración con el usuario (paso 6): lo que Gramps tiene
    bien pero sin cita, o lo que se vio de paso y hay que mirar. Se escriben a mano en
    `validacion/calibracion/<árbol>/para-gramps.yaml` (clave = id de la fila; campos de CAMPOS_PARA_GRAMPS)."""
    p = _dir(arbol) / "para-gramps.yaml"
    if not p.exists():
        return []
    filas = []
    for clave, f in (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).items():
        if not isinstance(f, dict) or not f.get("persona") or not f.get("cambio"):
            raise SourceError(f"{p.name}: la fila {clave} necesita al menos persona y cambio")
        fila = {"id": f"calibracion/{clave}", **{k: str(f.get(k) or "") for k in CAMPOS_PARA_GRAMPS}}
        fila["objeto"] = f.get("objeto") or None
        filas.append(fila)
    return filas


# ------------------------------------------------------------------ grafo
class Grafo:
    def __init__(self, datos: dict):
        self.d = datos
        self.padres = collections.defaultdict(set)
        self.hijos = collections.defaultdict(set)
        self.conyuges = collections.defaultdict(set)
        for f in datos["familias"].values():
            pa = [x for x in (f.get("padre"), f.get("madre")) if x]
            for h in f.get("hijos") or []:
                for x in pa:
                    self.padres[h["id"]].add(x)
                    self.hijos[x].add(h["id"])
            if len(pa) == 2:
                self.conyuges[pa[0]].add(pa[1])
                self.conyuges[pa[1]].add(pa[0])

    def ancestros(self, pid: str) -> dict[str, int]:
        """Todos los antepasados con su generación (1 = padres). En colapso de pedigrí, la menor."""
        gen, frente = {}, {pid}
        g = 0
        while frente:
            g += 1
            nuevo = set()
            for x in frente:
                for p in self.padres.get(x, ()):
                    if p not in gen:
                        gen[p] = g
                        nuevo.add(p)
            frente = nuevo
        return gen

    def descendientes(self, raices) -> set[str]:
        vistos, pila = set(), list(raices)
        while pila:
            x = pila.pop()
            for h in self.hijos.get(x, ()):
                if h not in vistos:
                    vistos.add(h)
                    pila.append(h)
        return vistos

    def ano(self, pid: str) -> int | None:
        p = self.d["personas"][pid]
        for er in p["eventos"]:
            e = self.d["eventos"].get(er["evento"]) or {}
            if e.get("tipo") in TIPOS_NAC and er.get("rol") in (None, "Primary") and (e.get("fecha") or {}).get("ano"):
                return e["fecha"]["ano"]
        return p.get("privacidad", {}).get("nacimiento_min")

    def lugar_nac(self, pid: str) -> str | None:
        for er in self.d["personas"][pid]["eventos"]:
            e = self.d["eventos"].get(er["evento"]) or {}
            if e.get("tipo") in TIPOS_NAC and e.get("lugar"):
                return e["lugar"]
        return None


def _vistos_en_banco(arbol: str, g: Grafo) -> set[str]:
    """Personas que el agente ya ha visto en el banco de lectura (y sus padres): no pueden quedar ocultas."""
    vistos = set()
    for p in (ROOT / "validacion" / "lectura").glob(f"{arbol}/referencias.yaml"):
        for r in (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).values():
            for pr in r.get("principales") or []:
                if pr.get("id"):
                    vistos.add(pr["id"])
                    vistos |= g.padres.get(pr["id"], set())
    return vistos


def _nombre(datos, pid) -> str:
    return gramps.nombre(datos["personas"].get(pid)) or pid


def _conjuntos(g: Grafo, P: str, n: int) -> dict:
    anc = g.ancestros(P)
    H = {a for a, k in anc.items() if k <= n}
    arriba = {a for a, k in anc.items() if k > n}
    linea_P = {P} | g.descendientes([P])
    D = g.descendientes(H | arriba) - linea_P - H - arriba
    S = set()
    for x in H | arriba | D:
        S |= g.conyuges.get(x, set())
    S -= H | arriba | D
    V = set(linea_P)
    for x in linea_P:
        V |= g.conyuges.get(x, set())
    ocultos = H | arriba | D | S
    return {"H": H, "gen": {a: anc[a] for a in H}, "arriba": arriba, "D": D, "S": S, "V": V,
            "ocultos": ocultos, "choque": V & ocultos}


def _exigir_hook() -> None:
    """Sin el hook --calibracion en los ajustes del registro, el agente podría leer lo oculto: no se empieza."""
    import registro
    p = registro.AJUSTES["registro"]
    aj = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    hc = registro._hook_calibracion(aj)
    if not (isinstance(hc, dict) and hc["registro_ok"] and not hc["faltan_herramientas"]):
        raise SourceError("Falta el hook de la calibración ciega en los ajustes del registro: ejecuta gr.py proteccion "
                          "y sigue su aviso_calibracion antes de empezar.")


# ------------------------------------------------------------------ proponer
def proponer(arbol: str, generaciones: int = 3, n: int = 3, semilla: int = 1, desde: int = ANOS_P[0],
             hasta: int = ANOS_P[1], region: str = REGION) -> dict:
    st = _estado(arbol)
    if st.get("estado") == "activa":
        raise SourceError(f"Ya hay una calibración activa de '{arbol}'. Termínala con calibracion-revelar.")
    _exigir_hook()
    datos = arbol_mod.cargar(arbol)
    g = Grafo(datos)
    mapa = nom._leer_mapa(arbol)
    _, lugares = nom.cargar()
    reg_de = {l["id"]: l["region"] for l in lugares}
    indice = arbol_mod._indice_medios(arbol) or {"archivos": []}
    docs_de = collections.Counter()
    for a in indice["archivos"]:
        dst = a.get("destino") or {}
        if a.get("estado") in ("automatico", "confirmado"):
            for x in [dst.get("id")] + list(dst.get("personas") or []):
                if x and x.startswith("I"):
                    docs_de[x] += 1
    vistos = _vistos_en_banco(arbol, g)
    total = len(datos["personas"])

    cands = []
    for pid, p in datos["personas"].items():
        ano = g.ano(pid)
        if not ano or not desde <= ano <= hasta or not p["privacidad"]["publicable"]:
            continue
        lug = g.lugar_nac(pid)
        if reg_de.get((mapa.get(lug) or {}).get("nomenclator")) != region:
            continue
        c = _conjuntos(g, pid, generaciones)
        por_gen = collections.Counter(c["gen"].values())
        minimos = {1: 2, 2: 3, 3: 4, 4: 6}
        if any(por_gen.get(k, 0) < minimos.get(k, 2) for k in range(1, generaciones + 1)):
            continue
        if c["choque"] or (c["ocultos"] | {pid}) & vistos:
            continue
        anos_h = [g.ano(h) for h in c["H"]]
        if any(a and a < 1580 for a in anos_h):
            continue
        documentados = sum(1 for h in c["H"] if docs_de.get(h))
        frac = len(c["ocultos"]) / total
        if frac > 0.35 or documentados < len(c["H"]) / 2:
            continue
        cands.append({"P": pid, "ano": ano, "lugar": lug, "c": c, "documentados": documentados, "frac": frac})
    if not cands:
        raise SourceError("Ninguna persona cumple los criterios (región, años, antepasados documentados, sin "
                          "choques). Prueba con --generaciones 2 o con otros años.")
    rnd = random.Random(semilla)
    rnd.shuffle(cands)
    # preferir pocos ocultos y muchos documentos; opciones sin antepasados en común
    cands.sort(key=lambda x: (round(x["frac"], 2), -x["documentados"]))
    elegidas, usados = [], set()
    for x in cands:
        if x["c"]["H"] & usados:
            continue
        elegidas.append(x)
        usados |= x["c"]["H"]
        if len(elegidas) >= n:
            break

    lug_nombre = lambda lid: (datos["lugares"].get(lid) or {}).get("nombre") or lid  # noqa: E731
    opciones, secreto_md = [], [
        f"# Calibración ciega del árbol {arbol}: opciones (SOLO PARA TI)", "",
        "El agente no ha leído este archivo y no debe leerlo. Elige una opción y díselo solo con su número.",
        f"En cada una se ocultaría a la skill lo que hay en Gramps sobre los antepasados de P hasta {generaciones} "
        "generaciones (y todo lo de más arriba y sus ramas), y la skill tendría que encontrarlos. Comprueba que "
        "lo que tienes de ese tramo es fiable: será la referencia.", ""]
    for k, x in enumerate(elegidas, 1):
        c = x["c"]
        opciones.append({"opcion": k, "P": x["P"], "nombre_P": _nombre(datos, x["P"]), "nacimiento_P": x["ano"],
                         "lugar_P": lug_nombre(x["lugar"]), "generaciones": generaciones,
                         "antepasados_a_encontrar": len(c["H"]),
                         "con_documentos_en_tu_carpeta": x["documentados"],
                         "personas_ocultas_en_total": len(c["ocultos"]),
                         "porcentaje_del_arbol_oculto": round(100 * x["frac"], 1)})
        secreto_md += [f"## Opción {k}: {_nombre(datos, x['P'])} ({x['P']}, n. {x['ano']}, {lug_nombre(x['lugar'])})",
                       "", "| Generación | Persona | Nacimiento | Documentos en tu carpeta |", "|---|---|---|---|"]
        for h in sorted(c["H"], key=lambda h: (c["gen"][h], _nombre(datos, h))):
            secreto_md.append(f"| {c['gen'][h]} | {_nombre(datos, h)} ({h}) | {g.ano(h) or '?'} | "
                              f"{docs_de.get(h, 0)} |")
        secreto_md += ["", f"Se ocultarían además {len(c['arriba'])} antepasados de más arriba, {len(c['D'])} "
                           f"descendientes de todos ellos que no son de la línea de P y {len(c['S'])} cónyuges.", ""]
    sec = _dir(arbol) / "secreto"
    comprobar_escritura(sec).mkdir(parents=True, exist_ok=True)
    comprobar_escritura(sec / "opciones.md").write_text("\n".join(secreto_md) + "\n", encoding="utf-8")
    _guardar(sec / "opciones.json", {"arbol": arbol, "generaciones": generaciones, "opciones": [
        {"opcion": k, "P": x["P"], "H": sorted(x["c"]["H"]), "gen": x["c"]["gen"],
         "ocultos": sorted(x["c"]["ocultos"])} for k, x in enumerate(elegidas, 1)]})
    _guardar(_dir(arbol) / "estado.json", {"arbol": arbol, "cal": f"{arbol}-cal", "estado": "propuesta",
                                            "fecha": dt.date.today().isoformat(), "generaciones": generaciones})
    return {"arbol": arbol, "opciones": opciones, "candidatas": len(cands),
            "para_el_usuario": str((sec / "opciones.md").relative_to(ROOT)),
            "aviso": "NO leas secreto/: envíaselo al usuario tal cual. Él elige la opción por su número.",
            "siguiente": f"⏸ El usuario elige; después gr.py calibracion-ocultar {arbol} --opcion K."}


# ------------------------------------------------------------------ ocultar
def _claves_persona(datos, pid) -> list[tuple[str, str]]:
    """(primer nombre de pila, apellido) en claves fonéticas, para buscar a la persona en textos y archivos."""
    res = []
    for nm in datos["personas"][pid].get("nombres") or []:
        dado = medios.claves(nm.get("nombre") or "")
        aps = medios.claves(nm.get("apellidos") or "")
        if dado and aps:
            for a in aps:
                res.append((dado[0], a))
    return res


def _menciona(texto_claves: list[str], pares: list[tuple[str, str]]) -> bool:
    s = set(texto_claves)
    return any(d in s and a in s for d, a in pares)


def ocultar(arbol: str, opcion: int) -> dict:
    st = _estado(arbol)
    if st.get("estado") != "propuesta":
        raise SourceError(f"Primero gr.py calibracion-proponer {arbol} (estado actual: {st.get('estado') or 'ninguno'}).")
    ops = json.loads((_dir(arbol) / "secreto" / "opciones.json").read_text(encoding="utf-8"))
    op = next((o for o in ops["opciones"] if o["opcion"] == opcion), None)
    if not op:
        raise SourceError(f"No hay opción {opcion}.")
    _exigir_hook()
    cal = f"{arbol}-cal"
    if (ARBOLES / cal / "afirmaciones.yaml").exists():
        raise SourceError(f"arboles/{cal}/ tiene conclusiones de una calibración anterior: el usuario debe moverla o "
                          "borrarla antes de empezar otra (el agente no borra registros).")
    datos = arbol_mod.cargar(arbol)
    g = Grafo(datos)
    P, ocultos = op["P"], set(op["ocultos"])
    hijos_P = g.hijos.get(P, set())

    # pares (nombre, apellido) de los ocultos y de P, para notas y nombres de archivo
    pares_ocultos = [pr for x in ocultos for pr in _claves_persona(datos, x)]
    pares_P = _claves_persona(datos, P)

    d = copy.deepcopy(datos)
    for x in ocultos:
        d["personas"].pop(x, None)
    fam_fuera = {fid for fid, f in d["familias"].items() if f.get("padre") in ocultos or f.get("madre") in ocultos}
    for fid in fam_fuera:
        d["familias"].pop(fid)
    for f in d["familias"].values():
        f["hijos"] = [h for h in f.get("hijos") or [] if h["id"] not in ocultos]
    # eventos: fuera los que solo tocan a ocultos; testigos ocultos fuera
    idx = arbol_mod.indices(datos)
    ev_fuera = {eid for eid, per in idx["ev2per"].items() if per and set(per) <= ocultos}
    ev_fuera |= {eid for fid in fam_fuera for er in datos["familias"][fid]["eventos"] for eid in [er["evento"]]}
    for eid in ev_fuera:
        d["eventos"].pop(eid, None)
    for e in d["eventos"].values():  # testigos y padrinos son nombres en texto: fuera los que nombran a un oculto
        if e.get("testigos"):
            e["testigos"] = [t for t in e["testigos"]
                             if not _menciona(medios.claves(str(t.get("nombre") if isinstance(t, dict) else t)),
                                              pares_ocultos)]
    # notas: fuera las de personas ocultas y las que nombran a alguien oculto; P sin notas propias
    notas_fuera = set()
    for nid, nt in datos["notas"].items():
        per = set(idx["nota2per"].get(nid, []))
        if per & ocultos or P in per or _menciona(medios.claves(nt.get("texto") or ""), pares_ocultos):
            notas_fuera.add(nid)
    for nid in notas_fuera:
        d["notas"].pop(nid, None)
    # citas que solo usan objetos que ya no están
    usadas = set()
    for sec in ("personas", "familias", "eventos"):
        for o in d[sec].values():
            usadas |= set(o.get("citas") or [])
    for cid in list(d["citas"]):
        if cid not in usadas:
            d["citas"].pop(cid)
    # objetos multimedia de Gramps (rutas con nombres): solo los de objetos visibles y sin nombres ocultos
    med_usados = set()
    for sec in ("personas", "familias", "eventos", "citas"):
        for o in d[sec].values():
            med_usados |= set(o.get("medios") or [])
    for oid in list(d["medios"]):
        m = d["medios"][oid]
        txt = medios.claves(" ".join(str(m.get(k) or "") for k in ("ruta", "descripcion", "path", "desc")))
        if oid not in med_usados or _menciona(txt, pares_ocultos + pares_P):
            d["medios"].pop(oid)
    # limpiar referencias colgantes
    for sec in ("personas", "familias", "eventos", "citas"):
        for o in d[sec].values():
            for campo, dest in (("notas", "notas"), ("citas", "citas"), ("medios", "medios")):
                if campo in o:
                    o[campo] = [x for x in o[campo] if x in d[dest]]
    for p in d["personas"].values():
        p["familias_padres"] = [f for f in p.get("familias_padres") or [] if f in d["familias"]]
        p["familias_propias"] = [f for f in p.get("familias_propias") or [] if f in d["familias"]]
        p["eventos"] = [er for er in p["eventos"] if er["evento"] in d["eventos"]]
    for f in d["familias"].values():
        f["eventos"] = [er for er in f["eventos"] if er["evento"] in d["eventos"]]
    for nt in d["notas"].values():
        nt["personas"] = [x for x in nt.get("personas") or [] if x not in ocultos]
    d["meta"] = {**d.get("meta", {}), "arbol": cal, "calibracion_de": arbol,
                 "calibracion": {"P": P, "opcion": opcion, "creado": dt.date.today().isoformat()}}

    # índice de documentos filtrado
    indice = arbol_mod._indice_medios(arbol) or {"meta": {}, "archivos": []}
    ev_P = {er["evento"] for er in datos["personas"][P]["eventos"]}
    for fid in datos["personas"][P].get("familias_propias") or []:
        ev_P |= {er["evento"] for er in datos["familias"][fid]["eventos"]}
    for h in hijos_P:
        ev_P |= {er["evento"] for er in datos["personas"][h]["eventos"]}
    quitar_obj = ocultos | fam_fuera | ev_fuera | ev_P | {P} | hijos_P
    permitidos, quitados = [], 0
    for a in indice["archivos"]:
        dst = a.get("destino") or {}
        toca = {dst.get("id"), dst.get("evento"), *(dst.get("personas") or [])} - {None}
        # Las sugerencias llevan candidatos con ID de Gramps: si alguno está oculto, el archivo se quita entero
        # (calibración del 2026-12-05: un archivo «sugerencia» filtró nombres e ID de antepasados ocultos).
        for c in a.get("candidatos") or []:
            toca |= {c.get("id"), c.get("evento")} - {None}
        txt = medios.claves(re.sub(r"\.[^.]+$", "", a["ruta"]).replace("\\", " "))
        if toca & quitar_obj or _menciona(txt, pares_ocultos + pares_P):
            quitados += 1
            continue
        permitidos.append(a)
    ind_cal = {**indice, "archivos": permitidos,
               "meta": {**indice.get("meta", {}), "arbol": cal, "calibracion_de": arbol}}

    dc = CACHE / cal
    comprobar_escritura(dc).mkdir(parents=True, exist_ok=True)
    arbol_mod._guardar_json(dc / "importacion.json", d)
    arbol_mod._guardar_json(dc / "medios.json", ind_cal)
    da = ARBOLES / cal
    comprobar_escritura(da).mkdir(parents=True, exist_ok=True)
    cfg = config_arboles()[arbol]
    comprobar_escritura(da / "config.local.yaml").write_text(
        "# Árbol de CALIBRACIÓN CIEGA, creado por gr.py calibracion-ocultar. No se importa ni se edita a mano.\n"
        "# Los documentos se leen con --doc (solo los permitidos); el árbol de origen está bloqueado.\n"
        + yaml.safe_dump({"arbol": cal, "descripcion": f"calibración ciega de {arbol}", "export": None,
                          "formato": "calibracion", "documentos": None, "documentos_de": arbol,
                          "documentos_excluir": [], "genhelper": None, "protegidas_extra": [],
                          "calibracion_de": arbol}, allow_unicode=True, sort_keys=False), encoding="utf-8")
    for nombre in ("lugares.yaml",):
        if (ARBOLES / arbol / nombre).exists():
            shutil.copyfile(ARBOLES / arbol / nombre, comprobar_escritura(da / nombre))
    raiz = indice.get("meta", {}).get("raiz") or cfg.get("documentos")
    _guardar(dc / "permitidos.json", {"raiz": raiz, "rutas": [a["ruta"] for a in permitidos]})
    sec = _dir(arbol) / "secreto"
    _guardar(sec / "oculto.json", {"P": P, "opcion": opcion, "generaciones": ops["generaciones"], "H": op["H"],
                                   "gen": op["gen"], "ocultos": sorted(ocultos), "familias": sorted(fam_fuera),
                                   "eventos": sorted(ev_fuera), "notas": sorted(notas_fuera)})
    _guardar(_dir(arbol) / "estado.json", {
        "arbol": arbol, "cal": cal, "estado": "activa", "opcion": opcion, "P": P,
        "generaciones": ops["generaciones"], "fecha": dt.date.today().isoformat(),
        "bloqueadas": [b for b in [str(CACHE / arbol), str(ARBOLES / arbol), str(ROOT / "validacion" / "lectura" / arbol),
                                       cfg.get("export"), raiz, cfg.get("genhelper")]
                                       + list(cfg.get("protegidas_extra") or []) if b],
        "permitidos": str(dc / "permitidos.json")})
    return {"arbol": arbol, "cal": cal, "P": P, "nombre_P": _nombre(datos, P), "generaciones": ops["generaciones"],
            "personas_visibles": len(d["personas"]), "personas_ocultas": len(ocultos),
            "documentos_permitidos": len(permitidos), "documentos_ocultos": quitados,
            "notas_ocultas": len(notas_fuera),
            "siguiente": (f"Calibración activa. En una sesión NUEVA de Claude Code en el registro: proyecto sobre el "
                          f"árbol '{cal}' con la pregunta «¿quiénes fueron los padres, abuelos"
                          + (" y bisabuelos" if ops["generaciones"] >= 3 else "") +
                          f" de {_nombre(datos, P)} ({P})?», fases 1–6 completas con tandas asistidas reales. "
                          f"Al terminar, `gr.py afirmar` y después `gr.py calibracion-revelar {arbol}`.")}


def ruta_documento(arbol: str, rel: str):
    """Ruta absoluta de un documento por su ruta relativa en el índice. En un árbol de calibración, solo los
    permitidos. Sirve para que los comandos no nombren la carpeta protegida (el hook los bloquearía)."""
    from pathlib import Path
    cfg = config_arboles().get(arbol)
    if cfg is None:
        raise SourceError(f"No hay árbol '{arbol}'.")
    rel_n = rel.replace("/", "\\").strip("\\")
    if cfg.get("calibracion_de"):
        perm = json.loads((CACHE / arbol / "permitidos.json").read_text(encoding="utf-8"))
        if rel_n not in set(perm["rutas"]):
            raise SourceError(f"'{rel}' no está entre los documentos permitidos de la calibración.")
        return Path(perm["raiz"]) / rel_n
    raiz = cfg.get("documentos")
    if not raiz:
        raise SourceError(f"El árbol '{arbol}' no tiene carpeta de documentos.")
    p = (Path(raiz) / rel_n).resolve()
    if Path(raiz).resolve() not in p.parents:
        raise SourceError("La ruta se sale de la carpeta de documentos.")
    return p


# ------------------------------------------------------------------ revelar
def _par_nombre(nombre: str) -> tuple[set, set]:
    """Claves del nombre: (nombres de pila, apellidos) a ojo: la primera palabra es de pila, el resto apellidos,
    salvo nombres compuestos reconocibles; para comparar basta con que coincidan pila y un apellido."""
    ks = medios.claves(nombre or "")
    return (set(ks[:1]), set(ks[1:]))


def _misma_persona(a: str, b: str) -> bool:
    (pa, aa), (pb, ab) = _par_nombre(a), _par_nombre(b)
    ka, kb = set(medios.claves(a or "")), set(medios.claves(b or ""))
    return bool(pa & kb or pb & ka) and bool(aa & kb or ab & ka)


def revelar(arbol: str) -> dict:
    st = _estado(arbol)
    if st.get("estado") != "activa":
        raise SourceError(f"No hay calibración activa de '{arbol}'.")
    cal = st["cal"]
    sec = json.loads((_dir(arbol) / "secreto" / "oculto.json").read_text(encoding="utf-8"))
    datos = arbol_mod.cargar(arbol, _calibracion=True)
    g = Grafo(datos)
    P, H, gen = sec["P"], set(sec["H"]), sec["gen"]
    p_af = ARBOLES / cal / "afirmaciones.yaml"
    af = (yaml.safe_load(p_af.read_text(encoding="utf-8")) if p_af.exists() else None) or {}
    nuevas = af.get("nuevas") or {}
    filiaciones = [a for a in af.get("afirmaciones") or [] if a.get("tipo") == "filiacion"]
    hechos = [a for a in af.get("afirmaciones") or [] if a.get("tipo") == "hecho"]

    def nombre_cal(x):
        return (nuevas.get(x) or {}).get("nombre") or _nombre(datos, x)

    mapa = {P: P}       # ID en la calibración -> ID de Gramps
    filas, usadas = [], set()
    pendientes = [P]
    while pendientes:
        hijo = pendientes.pop(0)
        verdad = sorted(g.padres.get(hijo, set()) & H)
        concl = [a for a in filiaciones if mapa.get(a.get("hijo")) == hijo]
        for v in verdad:
            hit = next((a for a in concl if id(a) not in usadas and _misma_persona(nombre_cal(a["progenitor"]),
                                                                                  _nombre(datos, v))), None)
            if hit:
                usadas.add(id(hit))
                mapa[hit["progenitor"]] = v
                pendientes.append(v)
                filas.append({"gen": gen[v], "hijo": _nombre(datos, hijo), "verdad": _nombre(datos, v),
                              "concluido": nombre_cal(hit["progenitor"]), "nivel": hit.get("nivel"),
                              "resultado": "acierto" if hit.get("nivel") != "descartado" else "descartado_por_error"})
            else:
                filas.append({"gen": gen[v], "hijo": _nombre(datos, hijo), "verdad": _nombre(datos, v),
                              "concluido": "", "nivel": "", "resultado": "no_hallado"})
        for a in concl:
            if id(a) not in usadas and a.get("nivel") != "descartado":
                filas.append({"gen": "", "hijo": _nombre(datos, hijo), "verdad": "",
                              "concluido": nombre_cal(a["progenitor"]), "nivel": a.get("nivel"),
                              "resultado": "distinto_de_gramps"})
    # hechos de las personas halladas: año contra Gramps
    hechos_cmp = []
    tipo_g = {"nacimiento": ("Birth",), "bautismo": ("Baptism", "Christening"), "defuncion": ("Death",),
              "entierro": ("Burial",)}
    for h in hechos:
        gid = mapa.get(h.get("persona"))
        if not gid or gid == P or h.get("hecho") not in tipo_g:
            continue
        anos = [((datos["eventos"].get(er["evento"]) or {}).get("fecha") or {}).get("ano")
                for er in datos["personas"][gid]["eventos"]
                if (datos["eventos"].get(er["evento"]) or {}).get("tipo") in tipo_g[h["hecho"]]]
        m = re.match(r"(\d{4})", str(h.get("fecha") or ""))
        hechos_cmp.append({"persona": _nombre(datos, gid), "hecho": h["hecho"], "concluido": h.get("fecha"),
                           "gramps": ", ".join(str(a) for a in anos if a) or "—", "nivel": h.get("nivel"),
                           "coincide": bool(m and int(m.group(1)) in anos)})

    cuenta = collections.Counter(f["resultado"] for f in filas)
    graves = [f for f in filas if f["resultado"] == "distinto_de_gramps" and f["nivel"] == "probado"]
    out = [f"# Calibración ciega del árbol {arbol}: comparación", "",
           f"Revelada el {dt.date.today().isoformat()}. Persona de partida: {_nombre(datos, P)} ({P}); "
           f"tramo oculto: {len(H)} antepasados en {sec['generaciones']} generaciones. Proyecto evaluado: "
           f"conclusiones volcadas en `arboles/{cal}/afirmaciones.yaml`.", "",
           "**Cómo leerlo.** «acierto»: la skill llegó a la misma persona que Gramps (por nombre y lugar en el "
           "árbol); «no_hallado»: no concluyó nada para ese hueco; «distinto_de_gramps»: concluyó otra persona. "
           "Gramps **no es infalible**: cada «distinto» se adjudica mirando las pruebas de los dos lados.", "",
           f"**Resumen:** {dict(cuenta)}; conclusiones «probado» distintas de Gramps: {len(graves)}.", "",
           "| Gen. | Hijo/a | En Gramps | Concluido por la skill | Nivel | Resultado |", "|---|---|---|---|---|---|"]
    for f in sorted(filas, key=lambda f: (str(f["gen"]), f["hijo"])):
        out.append(f"| {f['gen']} | {f['hijo']} | {f['verdad']} | {f['concluido']} | {f['nivel']} | {f['resultado']} |")
    if hechos_cmp:
        out += ["", "## Fechas de las personas halladas", "", "| Persona | Hecho | Concluido | Gramps | Nivel | Coincide |",
                "|---|---|---|---|---|---|"]
        out += [f"| {h['persona']} | {h['hecho']} | {h['concluido']} | {h['gramps']} | {h['nivel']} | "
                f"{'sí' if h['coincide'] else 'no'} |" for h in hechos_cmp]
    out += ["", "## Lecciones", "", "(Las escribe el agente con el usuario: qué fuentes y tandas funcionaron, dónde "
            "se atascó, qué hubo que pedir, errores de identificación, coste en rondas.)", ""]
    comprobar_escritura(_dir(arbol) / "comparacion.md").write_text(ocultar_rutas("\n".join(out) + "\n"), encoding="utf-8")
    _guardar(_dir(arbol) / "estado.json", {**st, "estado": "revelada", "revelada": dt.date.today().isoformat()})
    return {"arbol": arbol, "cal": cal, "resumen": dict(cuenta), "probados_distintos": len(graves),
            "comparacion": str((_dir(arbol) / "comparacion.md").relative_to(ROOT)),
            "siguiente": "Adjudicar cada «distinto» y «no_hallado» con el usuario, escribir las lecciones y llevarlas "
                         "a la skill. El árbol de calibración puede quedarse como registro o borrarse."}
