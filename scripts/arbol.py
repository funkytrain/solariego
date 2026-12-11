"""Órdenes sobre los árboles: importar el export de Gramps, ficha de persona, línea de antepasados, notas.

La importación vive en .cache/<árbol>/ (no se sube: contiene vivos). Lo que sale de aquí hacia fuera
del registro debe filtrarse con la privacidad calculada (campo `publicable`).
"""
from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
from pathlib import Path

import yaml

import gramps
import notas as clasif
from common import ARBOLES, CACHE, SourceError, comprobar_escritura, comprobar_no_oculto, config_arboles

SECCIONES = ["personas", "familias", "eventos", "citas", "fuentes", "lugares", "notas", "medios", "repositorios"]
XML_DE = {"personas": "person", "familias": "family", "eventos": "event", "citas": "citation", "fuentes": "source",
          "lugares": "placeobj", "notas": "note", "medios": "object", "repositorios": "repository"}
BANDERAS = ["identificacion_indice", "duda", "ia", "arbol_ajeno", "testimonio_oral", "indice"]


# ------------------------------------------------------------------ ficheros
def _cfg(arbol: str) -> dict:
    cfgs = config_arboles()
    if arbol not in cfgs:
        raise SourceError(f"No hay árbol '{arbol}'. Árboles: {sorted(cfgs)}. Créalo con gr.py arbol-nuevo.")
    return cfgs[arbol]


def _dir_cache(arbol: str) -> Path:
    return CACHE / arbol


def _correcciones(arbol: str) -> dict:
    p = ARBOLES / arbol / "notas-correcciones.yaml"
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("correcciones", {}) if p.exists() else {}


def cargar(arbol: str, _calibracion: bool = False) -> dict:
    if not _calibracion:
        comprobar_no_oculto(arbol)
    p = _dir_cache(arbol) / "importacion.json"
    if not p.exists():
        raise SourceError(f"El árbol '{arbol}' no está importado. Ejecuta: gr.py arbol-importar {arbol}")
    return json.loads(p.read_text(encoding="utf-8"))


def _guardar_json(path: Path, obj) -> None:
    comprobar_escritura(path.parent).mkdir(parents=True, exist_ok=True)
    tmp = comprobar_escritura(path.with_suffix(".tmp"))
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=0), encoding="utf-8")
    tmp.replace(comprobar_escritura(path))


# ------------------------------------------------------------------ índices inversos
def indices(datos: dict) -> dict:
    """evento -> personas, familia -> personas, cita -> objetos que la usan, nota -> personas."""
    ev2per = collections.defaultdict(set)
    for pid, p in datos["personas"].items():
        for er in p["eventos"]:
            ev2per[er["evento"]].add(pid)
    for f in datos["familias"].values():
        miembros = {x for x in (f.get("padre"), f.get("madre")) if x}
        for er in f["eventos"]:
            ev2per[er["evento"]] |= miembros
    cit2 = collections.defaultdict(list)
    for sec in ("personas", "familias", "eventos"):
        for oid, o in datos[sec].items():
            for c in o.get("citas", []):
                cit2[c].append((sec, oid))
    nota2per = {}
    for nid, n in datos["notas"].items():
        per = set()
        for d in n.get("dueños", []):
            t, i = d["tipo"], d["id"]
            if t in ("persona", "atributo_persona", "medio_persona"):
                per.add(i)
            elif t in ("evento", "testigo", "atributo_evento"):
                per |= ev2per.get(i, set())
            elif t == "familia":
                f = datos["familias"].get(i, {})
                per |= {x for x in (f.get("padre"), f.get("madre")) if x}
            elif t == "cita":
                for sec, oid in cit2.get(i, []):
                    if sec == "personas":
                        per.add(oid)
                    elif sec == "eventos":
                        per |= ev2per.get(oid, set())
                    else:
                        f = datos["familias"].get(oid, {})
                        per |= {x for x in (f.get("padre"), f.get("madre")) if x}
        nota2per[nid] = sorted(per)
    return {"ev2per": {k: sorted(v) for k, v in ev2per.items()}, "cit2": dict(cit2), "nota2per": nota2per}


# ------------------------------------------------------------------ importar
def _huella(o) -> str:
    return hashlib.sha1(json.dumps(o, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _diferencias(antes: dict, ahora: dict) -> dict:
    res = {"importacion_anterior": antes["meta"].get("importado"), "export_anterior": antes["meta"].get("export")}
    for sec in SECCIONES:
        a = {k: _huella({kk: vv for kk, vv in v.items() if kk not in ("clasificacion",)})
             for k, v in antes.get(sec, {}).items()}
        b = {k: _huella({kk: vv for kk, vv in v.items() if kk not in ("clasificacion",)})
             for k, v in ahora.get(sec, {}).items()}
        nuevos, quitados = sorted(set(b) - set(a)), sorted(set(a) - set(b))
        cambiados = sorted(k for k in set(a) & set(b) if a[k] != b[k])
        if nuevos or quitados or cambiados:
            res[sec] = {"nuevos": len(nuevos), "quitados": len(quitados), "cambiados": len(cambiados),
                        "ejemplos": {"nuevos": nuevos[:15], "quitados": quitados[:15], "cambiados": cambiados[:15]}}
    return res


def _anomalias(datos: dict, idx: dict) -> dict:
    res = {}
    def anota(clave, valor):
        res.setdefault(clave, []).append(valor)
    for eid, e in datos["eventos"].items():
        for a in e["atributos"]:
            if a["tipo"] not in ("Cause", "Occupation", "Description", "Age", "Identification Number"):
                anota("atributo_evento_tipo_raro", f"{eid}: {a['tipo']}={a['valor']}")
        if eid not in idx["ev2per"]:
            anota("evento_sin_persona", eid)
    for pid, p in datos["personas"].items():
        if not any(n["nombre"] or n["apellidos"] for n in p["nombres"]):
            anota("persona_sin_nombre", pid)
        if len(p["familias_padres"]) > 1:
            anota("persona_con_varias_familias_de_origen", pid)
        for a in p["atributos"]:
            if (a["tipo"] or "").lower() == "witness":
                anota("testigo_como_atributo_de_persona", pid)
    for fid, f in datos["familias"].items():
        if not f["padre"] and not f["madre"]:
            anota("familia_sin_progenitores", fid)
    for nid, n in datos["notas"].items():
        if not n["dueños"]:
            anota("nota_huerfana", nid)
    for cid, c in datos["citas"].items():
        if not c["fuente"]:
            anota("cita_sin_fuente", cid)
        if cid not in idx["cit2"]:
            anota("cita_sin_uso_en_persona_familia_o_evento", cid)
    rotas = []
    for sec in ("personas", "familias", "eventos"):
        for oid, o in datos[sec].items():
            for campo in ("familias_padres", "familias_propias", "notas", "citas", "medios"):
                for r in o.get(campo, []) or []:
                    if isinstance(r, str) and r.startswith("_"):
                        rotas.append(f"{oid}.{campo}")
    if rotas:
        res["referencias_rotas"] = rotas
    return {k: {"n": len(v), "ejemplos": v[:12]} for k, v in res.items()}


def importar(arbol: str, forzar: bool = False) -> dict:
    comprobar_no_oculto(arbol)
    cfg = _cfg(arbol)
    if cfg.get("calibracion_de"):
        raise SourceError(f"'{arbol}' es un árbol de calibración: no se importa, lo crea gr.py calibracion-ocultar.")
    if cfg.get("formato") != "gramps-xml":
        raise SourceError(f"Formato '{cfg.get('formato')}' aún no soportado por el importador (solo gramps-xml).")
    datos = gramps.leer_export(cfg["export"], forzar=forzar)
    priv = gramps.estimar_privacidad(datos)
    for pid, est in priv["personas"].items():
        datos["personas"][pid]["privacidad"] = est
    corr = _correcciones(arbol)
    for nid, n in datos["notas"].items():
        n["clasificacion"] = clasif.clasificar(n, corr)
    idx = indices(datos)
    for nid, n in datos["notas"].items():
        n["personas"] = idx["nota2per"][nid]
        n["publicable"] = all(datos["personas"][p]["privacidad"]["publicable"] for p in n["personas"]) if n["personas"] else False
    datos["meta"].update({"arbol": arbol, "importado": dt.datetime.now().isoformat(timespec="seconds"),
                          "corte_privacidad": priv["corte"]})

    d = _dir_cache(arbol)
    actual, anterior = d / "importacion.json", d / "importacion-anterior.json"
    diferencias = None
    if actual.exists():
        previo = json.loads(actual.read_text(encoding="utf-8"))
        diferencias = _diferencias(previo, datos)
        comprobar_escritura(anterior)
        actual.replace(anterior)
    _guardar_json(actual, datos)

    recuentos = {sec: len(datos[sec]) for sec in SECCIONES}
    xml = datos["meta"]["recuentos_xml"]
    cuadran = {sec: recuentos[sec] == xml[XML_DE[sec]] for sec in SECCIONES}
    est = collections.Counter(p["privacidad"]["estado"] for p in datos["personas"].values())
    princ = collections.Counter(n["clasificacion"]["principal"] for n in datos["notas"].values())
    etq = collections.Counter(e for n in datos["notas"].values() for e in n["clasificacion"]["etiquetas"])
    subt = collections.Counter(n["clasificacion"].get("subcategoria") for n in datos["notas"].values()
                               if "subcategoria" in n["clasificacion"])
    return {
        "arbol": arbol, "guardado": str(actual),
        "export": {k: datos["meta"][k] for k in ("export", "xml_version", "gramps_version", "export_creado", "sha256")},
        "recuentos": recuentos, "cuadran_con_el_xml": all(cuadran.values()) or cuadran,
        "privacidad": {"corte": f"nacidos desde {priv['corte']} sin defunción registrada = privados",
                       "estados": dict(est),
                       "no_publicables": sum(1 for p in datos["personas"].values() if not p["privacidad"]["publicable"])},
        "notas": {"principal": dict(princ.most_common()), "etiquetas": dict(etq.most_common()),
                  "testigos_subcategoria": dict(subt.most_common()),
                  "identificaciones_por_indice": princ.get("identificacion_indice", 0),
                  "correcciones_aplicadas": len(corr)},
        "anomalias": _anomalias(datos, idx),
        "diferencias_con_la_importacion_anterior": diferencias,
    }


# ------------------------------------------------------------------ fichas
def _lugar(datos, lid):
    l = datos["lugares"].get(lid) if lid else None
    return l["nombre"] if l else None


def _cita(datos, cid) -> dict:
    c = datos["citas"].get(cid) or {}
    f = datos["fuentes"].get(c.get("fuente")) or {}
    return {"id": cid, "fuente": " — ".join(x for x in (f.get("titulo"), f.get("autor")) if x) or None,
            "pagina": c.get("pagina"), "confianza": c.get("confianza"),
            "notas": [_nota(datos, n) for n in c.get("notas", [])]}


def _nota(datos, nid, largo: int = 600) -> dict:
    n = datos["notas"].get(nid) or {}
    cl = n.get("clasificacion", {})
    texto = n.get("texto", "")
    return {"id": nid, "principal": cl.get("principal"), "etiquetas": cl.get("etiquetas"),
            **({"subcategoria": cl["subcategoria"]} if "subcategoria" in cl else {}),
            "texto": texto if len(texto) <= largo else texto[:largo] + "…"}


def _fecha(e) -> str | None:
    return (e.get("fecha") or {}).get("texto") if e else None


def _resumen_vital(datos, pid) -> dict:
    p = datos["personas"].get(pid)
    if not p:
        return {"id": pid}
    nac = (gramps.eventos_de(datos, p, {"Birth"}) or gramps.eventos_de(datos, p, {"Baptism", "Christening"}) or [None])[0]
    mue = (gramps.eventos_de(datos, p, {"Death"}) or gramps.eventos_de(datos, p, {"Burial"}) or [None])[0]
    r = {"id": pid, "nombre": gramps.nombre(p)}
    if nac and (_fecha(nac) or nac.get("lugar")):
        r["nac"] = " ".join(x for x in (_fecha(nac), _lugar(datos, nac.get("lugar"))) if x)
    if mue and (_fecha(mue) or mue.get("lugar")):
        r["def"] = " ".join(x for x in (_fecha(mue), _lugar(datos, mue.get("lugar"))) if x)
    if not p["privacidad"]["publicable"]:
        r["privacidad"] = p["privacidad"]["estado"]
    return r


def _evento(datos, eid, rol=None) -> dict:
    e = datos["eventos"].get(eid) or {}
    r = {"id": eid, "tipo": e.get("tipo")}
    if rol and rol != "Primary":
        r["rol"] = rol
    for k, v in (("fecha", _fecha(e)), ("lugar", _lugar(datos, e.get("lugar"))), ("descripcion", e.get("descripcion"))):
        if v:
            r[k] = v
    if e.get("testigos"):
        r["testigos"] = [{"nombre": t["nombre"], **({"nota": "; ".join((datos["notas"].get(n) or {}).get("texto", "") for n in t["notas"])}
                                                   if t["notas"] else {})} for t in e["testigos"]]
    if e.get("atributos"):
        r["atributos"] = [f"{a['tipo']}: {a['valor']}" for a in e["atributos"]]
    if e.get("citas"):
        r["citas"] = [_cita(datos, c) for c in e["citas"]]
    if e.get("notas"):
        r["notas"] = [_nota(datos, n) for n in e["notas"]]
    if e.get("medios"):
        r["medios"] = [datos["medios"].get(m, {}).get("ruta") for m in e["medios"]]
    if not evento_vacio_ok(e):
        r["vacio"] = True
    return r


def evento_vacio_ok(e) -> bool:
    return gramps.evento_con_contenido(e) or bool(e.get("testigos"))


def _afirmaciones(arbol: str, pid: str) -> list:
    p = ARBOLES / arbol / "afirmaciones.yaml"
    if not p.exists():
        return []
    afs = (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("afirmaciones") or []
    return [a for a in afs if pid in (a.get("progenitor"), a.get("hijo"), a.get("persona"), *(a.get("pareja") or []))]


def buscar(datos: dict, consulta: str, limite: int = 10) -> list[dict]:
    from rapidfuzz import fuzz, process
    c = consulta.strip()
    if c.upper() in datos["personas"]:
        return [{"id": c.upper(), "puntuacion": 100}]
    opciones = {}
    for pid, p in datos["personas"].items():
        for n in p["nombres"]:
            opciones[f"{pid}|{n['nombre']} {n['apellidos']}"] = clasif.norm(f"{n['nombre']} {n['apellidos']}")
    def parecido(a, b, **_):
        return 0.5 * fuzz.token_set_ratio(a, b) + 0.5 * fuzz.token_sort_ratio(a, b)

    res = process.extract(clasif.norm(c), opciones, scorer=parecido, limit=limite * 3)
    vistos, out = set(), []
    for _, punt, clave in res:
        pid = clave.split("|")[0]
        if pid not in vistos:
            vistos.add(pid)
            out.append({**_resumen_vital(datos, pid), "puntuacion": round(punt)})
        if len(out) >= limite:
            break
    return out


def _documentos_persona(arbol: str, datos: dict, pid: str):
    import medios
    indice = _indice_medios(arbol)
    if not indice:
        return "sin índice de documentos: gr.py medios-indexar " + arbol if _cfg(arbol).get("documentos") else None
    r = medios.destinos_persona(indice, datos, pid)
    return {k: v for k, v in r.items() if v} or None


def persona(arbol: str, consulta: str) -> dict:
    datos = cargar(arbol)
    cands = buscar(datos, consulta)
    if not cands:
        raise SourceError(f"Nadie coincide con '{consulta}'.")
    top = cands[0]["puntuacion"]
    segundo = cands[1]["puntuacion"] if len(cands) > 1 else -100
    unico = len(cands) == 1 or (top >= 90 and top - segundo >= 8) or (top == 100 and segundo < 100)
    if not unico:
        return {"consulta": consulta, "candidatos": cands, "aviso": "Varias coincidencias: repite con el ID."}
    pid = cands[0]["id"]
    p = datos["personas"][pid]
    padres = []
    for fid in p["familias_padres"]:
        f = datos["familias"].get(fid, {})
        rel = next((h for h in f.get("hijos", []) if h["id"] == pid), {})
        padres.append({"familia": fid, "padre": _resumen_vital(datos, f.get("padre")) if f.get("padre") else None,
                       "madre": _resumen_vital(datos, f.get("madre")) if f.get("madre") else None,
                       **({"relacion": f"{rel.get('rel_padre')}/{rel.get('rel_madre')}"}
                          if (rel.get("rel_padre"), rel.get("rel_madre")) != ("Birth", "Birth") else {})})
    familias = []
    for fid in p["familias_propias"]:
        f = datos["familias"].get(fid, {})
        cony = f.get("madre") if f.get("padre") == pid else f.get("padre")
        familias.append({"familia": fid, "relacion": f.get("relacion"),
                         "conyuge": _resumen_vital(datos, cony) if cony else None,
                         "eventos": [_evento(datos, er["evento"], er["rol"]) for er in f.get("eventos", [])],
                         "notas": [_nota(datos, n) for n in f.get("notas", [])],
                         "hijos": [_resumen_vital(datos, h["id"]) for h in f.get("hijos", [])]})
    priv = p["privacidad"]
    ficha = {
        "id": pid, "nombre": gramps.nombre(p),
        **({"otros_nombres": [f"{n['nombre']} {n['apellidos']}".strip() for n in p["nombres"][1:]]} if len(p["nombres"]) > 1 else {}),
        "sexo": p["sexo"],
        "privacidad": priv,
        "eventos": [_evento(datos, er["evento"], er["rol"]) for er in p["eventos"]],
        "padres": padres, "familias": familias,
        "notas": [_nota(datos, n, 2000) for n in p["notas"]],
        "citas": [_cita(datos, c) for c in p["citas"]],
        "atributos": [f"{a['tipo']}: {a['valor']}" for a in p["atributos"]],
        "medios": [datos["medios"].get(m, {}).get("ruta") for m in p["medios"]],
        "afirmaciones": _afirmaciones(arbol, pid),
        "documentos": _documentos_persona(arbol, datos, pid),
    }
    if not priv["publicable"]:
        ficha["AVISO"] = ("PERSONA PRIVADA (o sin fechas para descartarlo): no usar en consultas externas ni en nada "
                          "que se suba o se comparta.")
    return {k: v for k, v in ficha.items() if v not in ([], None, "")}


# ------------------------------------------------------------------ línea
def evidencia_filiacion(datos: dict, pid: str) -> dict:
    """Qué sostiene, en Gramps, que `pid` es hijo de sus padres registrados."""
    p = datos["personas"][pid]
    citas_bautismo, citas_otras = [], []
    for e in gramps.eventos_de(datos, p, gramps.TIPOS_NACIMIENTO):
        citas_bautismo += [f"{e['tipo']}: " + _txt_cita(datos, c) for c in e["citas"]]
    for fid in p["familias_propias"]:
        for er in datos["familias"].get(fid, {}).get("eventos", []):
            e = datos["eventos"].get(er["evento"], {})
            if e.get("tipo") == "Marriage":
                citas_otras += ["Marriage: " + _txt_cita(datos, c) for c in e.get("citas", [])]
    for e in gramps.eventos_de(datos, p, gramps.TIPOS_DEFUNCION):
        citas_otras += [f"{e['tipo']}: " + _txt_cita(datos, c) for c in e["citas"]]
    notas_ids = list(p["notas"]) + [n for e in gramps.eventos_de(datos, p) for n in e["notas"]]
    banderas = sorted({b for n in notas_ids for b in (datos["notas"].get(n, {}).get("clasificacion", {}).get("etiquetas") or [])
                       if b in BANDERAS})
    estado = "cita_bautismo" if citas_bautismo else ("cita_otra" if citas_otras else "sin_cita")
    r = {"estado": estado}
    if citas_bautismo:
        r["bautismo"] = citas_bautismo
    if citas_otras:
        r["otras"] = citas_otras
    if banderas:
        r["banderas"] = banderas
        r["notas"] = [n for n in notas_ids if set(datos["notas"].get(n, {}).get("clasificacion", {}).get("etiquetas") or []) & set(BANDERAS)]
    return r


def _txt_cita(datos, cid) -> str:
    c = _cita(datos, cid)
    return f"{c['fuente'] or '?'}, {c['pagina'] or 's/p'} [{cid}]"


def linea(arbol: str, pid: str, generaciones: int) -> dict:
    datos = cargar(arbol)
    pid = pid.upper()
    if pid not in datos["personas"]:
        raise SourceError(f"No existe {pid} en '{arbol}'. Busca el ID con gr.py persona {arbol} \"nombre\".")
    filas, cola = [], [(1, pid)]
    resumen = collections.defaultdict(collections.Counter)
    while cola:
        n, i = cola.pop(0)
        gen = n.bit_length()
        p = datos["personas"][i]
        fila = {"n": n, "gen": gen, **_resumen_vital(datos, i)}
        if gen < generaciones + 1 and p["familias_padres"]:
            f = datos["familias"].get(p["familias_padres"][0], {})
            ev = evidencia_filiacion(datos, i)
            fila["filiacion"] = ev
            resumen[gen][ev["estado"]] += 1
            for b in ev.get("banderas", []):
                resumen[gen][b] += 1
            if len(p["familias_padres"]) > 1:
                fila["aviso"] = f"varias familias de origen: {p['familias_padres']}"
            if f.get("padre") and gen < generaciones + 1:
                cola.append((2 * n, f["padre"]))
            if f.get("madre") and gen < generaciones + 1:
                cola.append((2 * n + 1, f["madre"]))
        elif gen <= generaciones:
            fila["filiacion"] = {"estado": "sin_padres_en_gramps"}
            resumen[gen]["sin_padres_en_gramps"] += 1
        filas.append(fila)
    return {"arbol": arbol, "raiz": pid, "generaciones": generaciones,
            "leyenda": {"cita_bautismo": "el nacimiento/bautismo tiene cita", "cita_otra": "solo matrimonio/defunción con cita",
                        "sin_cita": "relación sin cita en Gramps"},
            "resumen_por_generacion": {g: dict(c) for g, c in sorted(resumen.items())}, "personas": filas}


# ------------------------------------------------------------------ notas
def listar_notas(arbol: str, categoria: str | None, etiqueta: str | None, persona_id: str | None, texto: str | None,
                 maximo: int, incluir_privados: bool) -> dict:
    datos = cargar(arbol)
    sel = []
    for nid, n in datos["notas"].items():
        cl = n.get("clasificacion", {})
        if categoria and cl.get("principal") != categoria and cl.get("subcategoria") != categoria:
            continue
        if etiqueta and etiqueta not in (cl.get("etiquetas") or []):
            continue
        if persona_id and persona_id.upper() not in n.get("personas", []):
            continue
        if texto and clasif.norm(texto) not in clasif.norm(n.get("texto")):
            continue
        if not incluir_privados and not n.get("publicable"):
            continue
        sel.append({**_nota(datos, nid, 400), "personas": [gramps.nombre(datos["personas"][p]) + f" ({p})" for p in n.get("personas", [])][:4],
                    "corregida": cl.get("corregida", False)})
    return {"total": len(sel), "mostradas": min(len(sel), maximo), "notas": sel[:maximo],
            **({"aviso": "Se omiten las notas de personas privadas; --incluir-privados para verlas (solo en local)."}
               if not incluir_privados else {})}


def revision_notas(arbol: str, por_categoria: int = 15) -> dict:
    """Documento local (.cache, no se sube) con ejemplos por categoría para revisar la clasificación."""
    import random
    datos = cargar(arbol)
    por = collections.defaultdict(list)
    for n in datos["notas"].values():
        por[n["clasificacion"]["principal"]].append(n)
    rnd = random.Random(1)
    L = [f"# Revisión de la clasificación de notas — árbol '{arbol}'", "",
         "Documento local (está en .cache, no se sube). Para corregir una nota:",
         f"`gr.py notas {arbol} --corregir N0000 <categoria>`. Categorías: " + ", ".join(clasif.CATEGORIAS) + ".",
         "Subcategorías de testigo: " + ", ".join(clasif.SUBCATEGORIAS_TESTIGO) + ".", "",
         "Las notas marcadas [PRIVADA] son de personas vivas o sin fechas: no salen del registro.", ""]
    for cat in clasif.CATEGORIAS:
        xs = por.get(cat, [])
        if not xs:
            continue
        L += [f"## {cat} ({len(xs)})", ""]
        for n in rnd.sample(xs, min(por_categoria, len(xs))):
            cl = n["clasificacion"]
            otras = [e for e in cl["etiquetas"] if e != cat]
            texto = n["texto"].replace("\n", " ⏎ ")
            L.append(f"- **{n['id']}**{' [PRIVADA]' if not n['publicable'] else ''}"
                     f"{' (' + cl['subcategoria'] + ')' if 'subcategoria' in cl else ''}"
                     f"{' — también: ' + ', '.join(otras) if otras else ''}: {texto[:400]}{'…' if len(texto) > 400 else ''}")
        L.append("")
    p = _dir_cache(arbol) / "revision-notas.md"
    comprobar_escritura(p).write_text("\n".join(L), encoding="utf-8")
    return {"guardado": str(p), "categorias": {c: len(v) for c, v in por.items()}}


def corregir_nota(arbol: str, nid: str, categoria: str) -> dict:
    validas = clasif.CATEGORIAS + clasif.SUBCATEGORIAS_TESTIGO
    if categoria not in validas:
        raise SourceError(f"Categoría '{categoria}' no válida. Válidas: {validas}")
    datos = cargar(arbol)
    nid = nid.upper()
    if nid not in datos["notas"]:
        raise SourceError(f"No existe la nota {nid} en '{arbol}'.")
    p = ARBOLES / arbol / "notas-correcciones.yaml"
    corr = _correcciones(arbol)
    corr[nid] = categoria
    comprobar_escritura(p).write_text(
        "# Correcciones del usuario a la clasificación automática de notas (ID de nota -> categoría).\n"
        "# Se aplican en cada importación. Sin textos ni nombres: se puede subir.\n"
        + yaml.safe_dump({"correcciones": dict(sorted(corr.items()))}, allow_unicode=True), encoding="utf-8")
    n = datos["notas"][nid]
    n["clasificacion"] = clasif.clasificar(n, corr)
    _guardar_json(_dir_cache(arbol) / "importacion.json", datos)
    return {"nota": nid, "clasificacion": n["clasificacion"], "guardado_en": str(p)}


# ------------------------------------------------------------------ documentos (paso 3)
def _indice_medios(arbol: str, _calibracion: bool = False) -> dict | None:
    if not _calibracion:
        comprobar_no_oculto(arbol)
    p = _dir_cache(arbol) / "medios.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def medios_indexar(arbol: str) -> dict:
    import medios
    cfg = _cfg(arbol)
    datos = cargar(arbol)
    previo = _indice_medios(arbol)
    indice = medios.indexar(arbol, cfg, datos, previo)
    _guardar_json(_dir_cache(arbol) / "medios.json", indice)
    md = _dir_cache(arbol) / "medios-revision.md"
    comprobar_escritura(md).write_text(medios.informe_md(indice), encoding="utf-8")
    return {"arbol": arbol, "guardado": str(_dir_cache(arbol) / "medios.json"), "revision": str(md),
            "aviso": "Emparejamiento por nombre de archivo: 'automatico' no equivale a haber leído la partida.",
            **indice["resumen"]}


def medios_listar(arbol: str, estado: str | None, persona_id: str | None, texto: str | None, carpeta: str | None,
                  maximo: int) -> dict:
    import medios
    indice = _indice_medios(arbol)
    if not indice:
        raise SourceError(f"No hay índice de documentos de '{arbol}'. Ejecuta: gr.py medios-indexar {arbol}")
    if persona_id:
        datos = cargar(arbol)
        pid = persona_id.upper()
        if pid not in datos["personas"]:
            raise SourceError(f"No existe {pid} en '{arbol}'.")
        return {"persona": pid, "nombre": gramps.nombre(datos["personas"][pid]),
                **medios.destinos_persona(indice, datos, pid)}
    sel = []
    for a in indice["archivos"]:
        if estado and a.get("estado") != estado:
            continue
        if texto and clasif.norm(texto) not in clasif.norm(a["ruta"]):
            continue
        if carpeta and clasif.norm(carpeta) not in clasif.norm(a["carpeta"]):
            continue
        sel.append({k: a[k] for k in ("ruta", "estado", "clase", "acto", "destino", "candidatos", "mas_parecidos",
                                      "motivo", "aviso", "objeto_gramps") if a.get(k)})
    return {"total": len(sel), "mostrados": min(len(sel), maximo), "archivos": sel[:maximo]}


def medios_confirmar(arbol: str, ruta: str, valor: str) -> dict:
    import medios
    indice = _indice_medios(arbol)
    if not indice:
        raise SourceError(f"No hay índice de documentos de '{arbol}'. Ejecuta: gr.py medios-indexar {arbol}")
    rutas = {a["ruta"] for a in indice["archivos"]}
    if ruta not in rutas:
        cand = [r for r in rutas if clasif.norm(ruta) in clasif.norm(r)]
        if len(cand) != 1:
            raise SourceError(f"La ruta '{ruta}' no está en el índice" + (f"; parecidas: {cand[:5]}" if cand else "") + ".")
        ruta = cand[0]
    datos = cargar(arbol)
    if clasif.norm(valor) not in ("no", "ninguno") and valor.upper() not in datos["personas"] and valor.upper() not in datos["familias"]:
        raise SourceError(f"'{valor}' no es un ID de persona ni de familia de '{arbol}' (o 'no' para descartar).")
    p = medios.guardar_confirmacion(arbol, ruta, valor)
    return {"ruta": ruta, "confirmacion": valor, "guardado_en": str(p),
            "siguiente": f"gr.py medios-indexar {arbol} para aplicarla al índice"}


def genhelper(arbol: str, analisis: str) -> dict:
    comprobar_no_oculto(arbol)
    import genhelper as gh
    cfg = _cfg(arbol)
    try:
        datos = cargar(arbol)
    except SourceError:
        datos = None
    return gh.ejecutar(arbol, cfg, analisis, datos)
