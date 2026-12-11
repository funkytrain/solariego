"""Banco de prueba de lectura (validación de la skill): ¿cuánto acierta el agente al leer partidas manuscritas?

La referencia es lo que el usuario ya leyó en esas mismas partidas y pasó a Gramps (fecha, nombres, padres,
padrinos o testigos, extractos de sus notas) y, si las hay, sus transcripciones completas. La lectura la hace un
subagente que ve **solo la imagen**, renombrada para que el nombre del archivo no delate nada.

  gr.py lectura-banco <árbol> [--n 30] [--semilla 1]
      validacion/lectura/<árbol>/banco.yaml        lo que se da al lector: ID, tipo de acto, nombre de pila, imagen
      validacion/lectura/<árbol>/referencias.yaml  lo que dice Gramps (NUNCA se enseña al lector)
      .cache/lectura/<árbol>/<ID>/imagen.<ext>     copia renombrada (PDF -> PNG) para leer y trocear
  gr.py lectura-puntuar <árbol>
      lee validacion/lectura/<árbol>/lecturas/<ID>.yaml y adjudicacion.yaml, compara campo a campo y escribe
      informe.md (fiabilidad por siglo, letra, región y campo; discrepancias para adjudicar)

Discrepancia no es error del lector: el usuario también puede haberse equivocado. Cada una se adjudica mirando la
imagen (lector | gramps | ambos | dudoso) en adjudicacion.yaml; esa adjudicación es juicio del modelo y el usuario
revisa una muestra. Solo personas publicables.
"""
from __future__ import annotations

import collections
import datetime as dt
import random
import re
import shutil
from pathlib import Path

import yaml

import arbol as arbol_mod
import gramps
import medios
import nomenclator as nom
from common import ARBOLES, CACHE, ROOT, SourceError, comprobar_escritura, ocultar_rutas

TIPOS = {"Baptism": "bautismo", "Christening": "bautismo", "Birth": "nacimiento", "Marriage": "matrimonio",
         "Death": "defuncion", "Burial": "entierro"}
CUOTA = {16: 0.14, 17: 0.27, 18: 0.27, 19: 0.22, 20: 0.10}  # reparto del banco por siglo
LEGIBLES = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp", ".pdf"}
MAX_PARTES = 3


def _orden_parte(archivo: str) -> tuple:
    """«MATRIMONIO X Y Z 1581.jpg» < «… 1581 1.jpg» < «… 1581 2.jpg»: el número de parte tras el año."""
    m = re.search(r"\b(1[4-9]\d\d|20[0-3]\d)\s+(\d{1,2})\s*\.[^.]+$", archivo)
    return (int(m.group(2)) if m else 0, archivo)
CAMPOS = ("anio", "mes", "dia", "apellidos", "padre", "madre", "testigos", "extracto", "transcripcion")


def _dir(arbol: str) -> Path:
    d = ROOT / "validacion" / "lectura" / arbol
    comprobar_escritura(d / "lecturas").mkdir(parents=True, exist_ok=True)
    return d


def _yaml(p: Path, por_defecto=None):
    return (yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else None) or (por_defecto or {})


def _escribir(p: Path, cabecera: str, datos) -> None:
    comprobar_escritura(p).write_text(cabecera + ocultar_rutas(yaml.safe_dump(datos, allow_unicode=True, sort_keys=False, width=110)),
                                      encoding="utf-8")


# ================================================================ banco
def _nombre_pila(p: dict) -> str:
    return (p.get("nombres") or [{}])[0].get("nombre", "") if p else ""


def _padres(datos: dict, pid: str) -> dict:
    for fid in (datos["personas"].get(pid) or {}).get("familias_padres", []):
        f = datos["familias"].get(fid) or {}
        return {"padre": gramps.nombre(datos["personas"].get(f.get("padre"))) if f.get("padre") else None,
                "madre": gramps.nombre(datos["personas"].get(f.get("madre"))) if f.get("madre") else None}
    return {"padre": None, "madre": None}


def _referencia(datos: dict, idx: dict, eid: str, e: dict) -> tuple[dict, list[str]]:
    """Referencia de Gramps para un evento y las personas que toca (para la privacidad)."""
    tipo = TIPOS[e["tipo"]]
    if tipo == "matrimonio":
        fam = next((f for f in datos["familias"].values() if any(er["evento"] == eid for er in f["eventos"])), {})
        principales = [x for x in (fam.get("padre"), fam.get("madre")) if x]
    else:
        principales = [pid for pid in idx["ev2per"].get(eid, [])
                       if any(er["evento"] == eid and er["rol"] == "Primary" for er in datos["personas"][pid]["eventos"])]
    notas = list(e.get("notas", []))
    for c in e.get("citas", []):
        notas += (datos["citas"].get(c) or {}).get("notas", [])
    extractos = [datos["notas"][n]["texto"].strip() for n in notas
                 if (datos["notas"].get(n) or {}).get("clasificacion", {}).get("principal") == "extracto"]
    f = e.get("fecha") or {}
    ref = {"evento": eid, "tipo": tipo, "fecha": f.get("iso") or f.get("texto"),
           "lugar": arbol_mod._lugar(datos, e.get("lugar")),
           "principales": [{"id": p, "nombre": gramps.nombre(datos["personas"][p]), **_padres(datos, p)}
                           for p in principales],
           "testigos": [t["nombre"] for t in e.get("testigos") or [] if t.get("nombre")],
           "extractos": extractos}
    toca = set(principales)
    for p in principales:
        for fid in datos["personas"][p].get("familias_padres", []):
            fa = datos["familias"].get(fid) or {}
            toca |= {x for x in (fa.get("padre"), fa.get("madre")) if x}
    return ref, sorted(toca)


def banco(arbol: str, n: int = 30, semilla: int = 1) -> dict:
    """Elige ~n partidas fotografiadas y enlazadas a un evento, repartidas por siglo, región y tipo de acto."""
    datos = arbol_mod.cargar(arbol)
    idx = arbol_mod.indices(datos)
    indice = arbol_mod._indice_medios(arbol)
    if not indice:
        raise SourceError(f"Sin índice de documentos: gr.py medios-indexar {arbol}")
    raiz = Path(indice["meta"]["raiz"])
    mapa = nom._leer_mapa(arbol)
    _, lugares = nom.cargar()
    region = {l["id"]: l["region"] for l in lugares}
    d = _dir(arbol)
    if (d / "banco.yaml").exists() and any((d / "lecturas").glob("*.yaml")):
        raise SourceError(f"Ya hay un banco con lecturas en {d}: no se rehace (las lecturas quedarían desemparejadas). "
                          "Bórralo a mano si de verdad quieres otro.")

    # Todas las imágenes de cada evento: un documento puede venir en varias partes («… 1581 1.jpg», «… 1581 2.jpg»)
    # y la partida empezar en una y seguir en otra. Se dan todas al lector (hasta MAX_PARTES).
    partes = collections.defaultdict(list)
    for a in indice["archivos"]:
        dst = a.get("destino") or {}
        if a.get("estado") in ("automatico", "confirmado") and dst.get("evento") and a["ext"].lower() in LEGIBLES:
            partes[dst["evento"]].append(a)
    cands = collections.defaultdict(list)  # siglo -> candidatos
    for a in indice["archivos"]:
        dst = a.get("destino") or {}
        if a.get("estado") not in ("automatico", "confirmado") or not dst.get("evento") or a["ext"].lower() not in LEGIBLES:
            continue
        if a is not partes[dst["evento"]][0] or len(partes[dst["evento"]]) > MAX_PARTES:
            continue  # un candidato por evento; los de demasiadas partes (expedientes) no sirven de prueba
        e = datos["eventos"].get(dst["evento"])
        if not e or e.get("tipo") not in TIPOS or not (e.get("fecha") or {}).get("ano"):
            continue
        ref, toca = _referencia(datos, idx, dst["evento"], e)
        if not ref["principales"] or not all(datos["personas"][p]["privacidad"]["publicable"] for p in toca):
            continue
        ano = e["fecha"]["ano"]
        reg = region.get((mapa.get(e.get("lugar")) or {}).get("nomenclator"), "sin región")
        peso = len(ref["testigos"]) + 2 * bool(ref["extractos"]) + sum(bool(p["padre"]) + bool(p["madre"])
                                                                     for p in ref["principales"])
        cands[ano // 100 + 1].append({"archivo": a, "ref": ref, "ano": ano, "region": reg, "peso": peso,
                                      "partes": sorted(partes[dst["evento"]], key=lambda x: _orden_parte(x["archivo"]))})
    rnd = random.Random(semilla)
    elegidos, vistos_eventos = [], set()
    for siglo, cuota in CUOTA.items():
        grupo = [c for c in cands.get(siglo, []) if c["peso"] >= 2] or cands.get(siglo, [])
        k = max(1, round(n * cuota)) if grupo else 0
        por_grupo = collections.defaultdict(list)
        for c in grupo:
            por_grupo[(c["region"], c["ref"]["tipo"])].append(c)
        claves = list(por_grupo)
        rnd.shuffle(claves)
        for lst in por_grupo.values():
            rnd.shuffle(lst)
        tomados = 0
        while tomados < k and any(por_grupo.values()):  # turno entre región y tipo para variar letras y lenguas
            for cl in claves:
                if tomados >= k:
                    break
                while por_grupo[cl]:
                    c = por_grupo[cl].pop()
                    if c["ref"]["evento"] not in vistos_eventos:
                        vistos_eventos.add(c["ref"]["evento"])
                        elegidos.append(c)
                        tomados += 1
                        break
    elegidos.sort(key=lambda c: c["ano"])

    items, refs = [], {}
    cache = CACHE / "lectura" / arbol
    for i, c in enumerate(elegidos, 1):
        bid = f"B{i:02d}"
        dest_dir = comprobar_escritura(cache / bid)
        dest_dir.mkdir(parents=True, exist_ok=True)
        for viejo in dest_dir.glob("imagen*"):  # de un banco anterior (solo en .cache)
            comprobar_escritura(viejo).unlink()
        imagenes = []
        for j, a in enumerate(c["partes"], 1):
            origen = raiz / a["ruta"]
            sufijo = f"-{j}" if len(c["partes"]) > 1 else ""
            if a["ext"].lower() == ".pdf":
                import pymupdf as fitz

                with fitz.open(origen) as doc:
                    pix = doc[0].get_pixmap(dpi=200)
                    img = comprobar_escritura(dest_dir / f"imagen{sufijo}.png")
                    pix.save(str(img))
            else:
                img = comprobar_escritura(dest_dir / f"imagen{sufijo}{a['ext'].lower()}")
                shutil.copyfile(origen, img)
            imagenes.append(str(img.relative_to(ROOT)).replace("\\", "/"))
        pila = [_nombre_pila(datos["personas"][p["id"]]) for p in c["ref"]["principales"]]
        acto = (c["archivo"].get("acto") or {}).get("tipo")
        item = {"id": bid, "tipo": c["ref"]["tipo"], "buscar": " y ".join(x for x in pila if x), "imagenes": imagenes}
        if c["ref"]["tipo"] == "nacimiento" and acto == "bautismo":
            # Gramps guarda el nacimiento, pero la imagen es la partida de bautismo: se pide la fecha que se puntúa
            item.update(tipo="bautismo", fecha_buscada="nacimiento (la que dé la partida de bautismo)")
        items.append(item)
        refs[bid] = {**c["ref"], "siglo": c["ano"] // 100 + 1, "region": c["region"],
                     "documentos": [a["ruta"] for a in c["partes"]]}
    _escribir(d / "banco.yaml",
              "# Banco de prueba de lectura: lo ÚNICO que se da al lector (subagente). Ver references/validacion.md.\n"
              "# buscar = nombre de pila de quien protagoniza la partida, para saber cuál leer en la página.\n",
              {"arbol": arbol, "creado": dt.date.today().isoformat(), "semilla": semilla, "partidas": items})
    _escribir(d / "referencias.yaml",
              "# Referencia (lo que el usuario pasó a Gramps de cada partida). NO enseñar al lector.\n", refs)
    por_siglo = collections.Counter(r["siglo"] for r in refs.values())
    return {"arbol": arbol, "partidas": len(items), "por_siglo": dict(sorted(por_siglo.items())),
            "por_region": dict(collections.Counter(r["region"] for r in refs.values())),
            "por_tipo": dict(collections.Counter(r["tipo"] for r in refs.values())),
            "candidatos_por_siglo": {s: len(v) for s, v in sorted(cands.items())},
            "banco": str((d / "banco.yaml").relative_to(ROOT)),
            "siguiente": "Una lectura ciega por partida (subagente de la misma fuerza, solo la imagen y "
                         "references/validacion.md §2) en lecturas/<ID>.yaml; después gr.py lectura-puntuar."}


# ================================================================ puntuación
TRATAMIENTOS = {medios.clave(w) for w in (
    "don dona dn reverent rvdo rdo mossen mosen mos fray fra sor licenciado ldo dr doctor vicario cura presbitero "
    "uxor viuda vecino vecina natural soltero soltera").split()}
# Resultados que cuentan como acierto: «compatible» = la partida da menos nombres que Gramps (un apellido, un solo
# nombre de pila) sin contradecirlo; es lo normal antes del XIX y no es un error de lectura.
ACIERTOS = ("coincide", "compatible")
VEREDICTOS = ("lector", "gramps", "ambos", "formato", "dudoso", "localizacion", "no_consta")
FUERA = ("dudoso", "localizacion", "no_consta")  # no miden la lectura: imagen insuficiente, partida ausente u otra, dato que la partida no da


def _k(texto) -> list[str]:
    return [t for t in medios.claves(re.sub(r"[\[\]?()«»\"]", " ", str(texto or ""))) if t not in TRATAMIENTOS]


def _nombre_cmp(ref: str | None, leido: str | None) -> str | None:
    if not ref:
        return None
    if not leido:
        return "no_leido"
    # Solo el nombre: sin aclaraciones del lector entre paréntesis ni lo que sigue a la coma («, natural de…»).
    leido = re.sub(r"\([^)]*\)", " ", str(leido)).split(",")[0]
    r, l = _k(ref), _k(leido)
    if not r:
        return None
    if not l:
        return "no_leido"
    comunes = sum(1 for t in r if t in l)
    if comunes == len(r):
        return "coincide"
    if all(t in r for t in l):
        return "compatible"
    return "parcial" if comunes else "difiere"


def _mejor(ref: str, candidatos: list[str]) -> tuple[str | None, str]:
    """Compara un nombre con cada candidato leído y devuelve el mejor resultado y el candidato."""
    orden = {"coincide": 0, "compatible": 1, "parcial": 2, "difiere": 3, "no_leido": 4}
    mejor, cual = None, ""
    for c in candidatos or [""]:
        r = _nombre_cmp(ref, c)
        if r and (mejor is None or orden[r] < orden[mejor]):
            mejor, cual = r, c
    return mejor, cual


def _fecha_ref(f) -> tuple[int | None, int | None, int | None]:
    m = re.match(r"^(\d{3,4})(?:-(\d{2}))?(?:-(\d{2}))?", str(f or ""))
    return tuple(int(x) if x else None for x in m.groups()) if m else (None, None, None)


def _contiene(ref: str, texto: str) -> str | None:
    r = [t for t in _k(ref) if len(t) > 3]
    if not r:
        return None
    l = set(_k(texto))
    p = sum(1 for t in r if t in l) / len(r)
    return "coincide" if p >= 0.8 else ("parcial" if p >= 0.4 else "difiere")


def _comparar(ref: dict, lec: dict) -> dict[str, list[tuple[str, str, str]]]:
    """{campo: [(resultado, referencia, leído, ID de Gramps de la persona o None)]}."""
    res = collections.defaultdict(list)
    a, m, d = _fecha_ref(ref.get("fecha"))
    fl = lec.get("fecha") or {}
    for campo, rv, lv in (("anio", a, fl.get("anio")), ("mes", m, fl.get("mes")), ("dia", d, fl.get("dia"))):
        if rv is None:
            continue
        try:
            lv_i = int(lv) if lv not in (None, "") else None
        except (TypeError, ValueError):
            lv_i = None
        res[campo].append(("no_leido" if lv_i is None else ("coincide" if lv_i == rv else "difiere"), str(rv), str(lv), None))
    principales_l = lec.get("principales") or []
    padres_l = lec.get("padres") or []
    principales_r = ref.get("principales") or []
    # Emparejar por nombre, no por posición: Gramps y la partida pueden dar a los contrayentes en otro orden.
    orden = list(range(len(principales_r)))
    if len(principales_r) == 2 and len(principales_l) == 2:
        def comun(a, b):
            return len(set(_k(a)) & set(_k(b)))
        n0, n1 = (str(x["nombre"]) for x in principales_r)
        if comun(n0, principales_l[1]) + comun(n1, principales_l[0]) > comun(n0, principales_l[0]) + comun(n1, principales_l[1]):
            orden = [1, 0]
    for i, p in zip(orden, principales_r):
        pl = principales_l[i] if i < len(principales_l) else ""
        apellidos = " ".join(str(p["nombre"]).split()[1:])
        if apellidos:
            # Nombre completo contra nombre completo (para reconocer «compatible»), pero exigiendo que el lector
            # dé al menos un apellido de los de Gramps: solo el nombre de pila no es haber leído los apellidos.
            r = _nombre_cmp(p["nombre"], pl)
            ka, kl = _k(apellidos), _k(pl)
            if r in ACIERTOS and not any(t in kl for t in ka):
                r = "no_leido" if all(t in _k(p["nombre"]) for t in kl) else "difiere"
            res["apellidos"].append((r, str(p["nombre"]), str(pl), p.get("id")))
        pad = padres_l[i] if i < len(padres_l) and isinstance(padres_l[i], dict) else {}
        for rol in ("padre", "madre"):
            r = _nombre_cmp(p.get(rol), pad.get(rol))
            if r:
                res[rol].append((r, str(p.get(rol)), str(pad.get(rol)), p.get("id")))
    testigos_l = [str(t) for t in lec.get("testigos") or []]
    for t in ref.get("testigos") or []:
        r, cual = _mejor(t, testigos_l)
        if r == "difiere":  # ningún nombre en común: el lector no lo da (o lo lee muy distinto)
            r, cual = "no_leido", " ; ".join(testigos_l)[:120]
        if r:
            res["testigos"].append((r, t, cual, None))
    texto = " ".join(str(lec.get(k) or "") for k in ("transcripcion", "notas_marginales"))
    for ex in ref.get("extractos") or []:
        r = _contiene(ex, texto)
        if r:
            res["extracto"].append((r, ex[:120], "", None))
    if ref.get("transcripcion_usuario"):
        r = _contiene(ref["transcripcion_usuario"], texto)
        if r:
            res["transcripcion"].append((r, "(transcripción del usuario)", "", None))
    return res


def puntuar(arbol: str) -> dict:
    d = _dir(arbol)
    refs = _yaml(d / "referencias.yaml")
    if not refs:
        raise SourceError(f"No hay banco: gr.py lectura-banco {arbol}")
    adj = _yaml(d / "adjudicacion.yaml")
    filas, faltan, discrep = [], [], []
    for bid, ref in refs.items():
        p = d / "lecturas" / f"{bid}.yaml"
        if not p.exists():
            faltan.append(bid)
            continue
        lec = _yaml(p)
        for campo, lst in _comparar(ref, lec).items():
            for j, (r, rv, lv, _quien) in enumerate(lst):
                clave = f"{bid}/{campo}" + (f"/{j + 1}" if len(lst) > 1 else "")
                veredicto = (adj.get(clave) or {}).get("veredicto") if r not in ACIERTOS else None
                if veredicto and veredicto not in VEREDICTOS:
                    raise SourceError(f"adjudicacion.yaml, {clave}: veredicto «{veredicto}» desconocido "
                                      f"({', '.join(VEREDICTOS)})")
                filas.append({"id": bid, "campo": campo, "resultado": r, "veredicto": veredicto,
                              "siglo": ref.get("siglo"), "region": ref.get("region"), "tipo": ref.get("tipo"),
                              "letra": lec.get("letra") or "?", "legibilidad": lec.get("legibilidad") or "?"})
                if r not in ACIERTOS:
                    discrep.append({"clave": clave, "resultado": r, "gramps": rv, "lector": lv, "veredicto": veredicto,
                                    "nota": (adj.get(clave) or {}).get("nota", "")})

    def acierto(fs) -> str:
        """Aciertos del lector: coincide o compatible, o discrepancia adjudicada `gramps` o `formato` (el lector
        tenía razón). Fuera del cálculo: `dudoso` y `localizacion` (no miden la lectura)."""
        fs = [f for f in fs if f["veredicto"] not in FUERA]
        if not fs:
            return "—"
        ok = sum(1 for f in fs if f["resultado"] in ACIERTOS or f["veredicto"] in ("gramps", "formato"))
        pend = sum(1 for f in fs if f["resultado"] not in ACIERTOS and not f["veredicto"])
        return f"{100 * ok / len(fs):.0f} % ({ok}/{len(fs)}" + (f", {pend} sin adjudicar" if pend else "") + ")"

    def estricto(fs) -> str:
        fs = [f for f in fs if f["veredicto"] not in ("localizacion", "no_consta")]
        if not fs:
            return "—"
        ok = sum(1 for f in fs if f["resultado"] in ACIERTOS or f["veredicto"] in ("gramps", "formato"))
        return f"{100 * ok / len(fs):.0f} % ({ok}/{len(fs)})"

    por_veredicto = {}
    for f in filas:
        if f["veredicto"]:
            n, ids = por_veredicto.get(f["veredicto"], (0, set()))
            por_veredicto[f["veredicto"]] = (n + 1, ids | {f["id"]})

    def tabla(clave, titulo) -> list[str]:
        grupos = collections.defaultdict(list)
        for f in filas:
            grupos[f[clave]].append(f)
        out = [f"### Por {titulo}", "", f"| {titulo.capitalize()} | Partidas | Campos | Acierto del lector | Año correcto |",
               "|---|---|---|---|---|"]
        for g in sorted(grupos, key=lambda x: str(x)):
            fs = grupos[g]
            out.append(f"| {g} | {len({f['id'] for f in fs})} | {len(fs)} | {acierto(fs)} | "
                       f"{acierto([f for f in fs if f['campo'] == 'anio'])} |")
        return out + [""]

    out = [f"# Banco de prueba de lectura — árbol {arbol}", "",
           f"Generado el {dt.date.today().isoformat()} con `gr.py lectura-puntuar {arbol}`. "
           f"{len(refs) - len(faltan)} de {len(refs)} partidas leídas" + (f" (faltan: {', '.join(faltan)})" if faltan else "")
           + ".", "",
           "**Cómo leerlo.** La referencia es lo que pasaste a Gramps. «Acierto del lector» cuenta los campos que "
           "coinciden, los compatibles (la partida da menos nombres que Gramps sin contradecirlo: un solo apellido, "
           "un solo nombre de pila) y las discrepancias en las que, mirando la imagen, tenía razón el lector "
           "(veredicto `gramps`: el error estaba en Gramps; `formato`: lo mismo escrito de otra manera). Quedan fuera "
           "las adjudicadas `dudoso`, `localizacion` y `no_consta`. Las adjudicaciones son **juicio del modelo**: revisa una "
           "muestra.", "",
           f"**Total:** {acierto(filas)}; año: {acierto([f for f in filas if f['campo'] == 'anio'])}. "
           f"Compatibles: {sum(1 for f in filas if f['resultado'] == 'compatible')}; fuera del cálculo: "
           f"{sum(1 for f in filas if f['veredicto'] in FUERA)}.", "",
           f"**Estricto** (las `dudoso` cuentan como fallo del lector): {estricto(filas)}.", "",
           "**Veredictos:** " + ", ".join(f"{v} {n} (partidas: {', '.join(sorted(ids))})" for v, (n, ids) in
                                          sorted(por_veredicto.items(), key=lambda x: -x[1][0])) + ".", ""]
    out += tabla("siglo", "siglo") + tabla("letra", "letra") + tabla("region", "región") + tabla("campo", "campo") \
        + tabla("legibilidad", "legibilidad")
    out += ["## Discrepancias", "",
            "Veredicto en `adjudicacion.yaml`: `lector` (se equivocó el lector), `gramps` (el error está en Gramps: "
            "propuesta para Gramps), `ambos`, `formato` (misma cosa escrita de otra manera: latín, abreviatura, "
            "nombre compuesto, fecha de nacimiento frente a la de bautismo), `dudoso` (la imagen no permite decidir) "
            "`localizacion` (la partida no está en la imagen o el lector leyó otra de la página) o `no_consta` "
            "(la partida no da ese dato: Gramps lo tiene de otra fuente).", "",
            "| Clave | Resultado | Gramps | Lector | Veredicto | Nota |", "|---|---|---|---|---|---|"]
    for x in discrep:
        out.append("| " + " | ".join(str(v or "").replace("|", "/").replace("\n", " ")[:140] for v in
                                     (x["clave"], x["resultado"], x["gramps"], x["lector"], x["veredicto"], x["nota"]))
                   + " |")
    comprobar_escritura(d / "informe.md").write_text(ocultar_rutas("\n".join(out) + "\n"), encoding="utf-8")
    sin_adj = sum(1 for x in discrep if not x["veredicto"])
    errores_gramps = [x["clave"] for x in discrep if x["veredicto"] in ("gramps", "ambos")]
    return {"arbol": arbol, "leidas": len(refs) - len(faltan), "faltan": faltan, "campos": len(filas),
            "acierto": acierto(filas), "discrepancias": len(discrep), "sin_adjudicar": sin_adj,
            "posibles_errores_en_gramps": errores_gramps, "informe": str((d / "informe.md").relative_to(ROOT)),
            "siguiente": ("Adjudica cada discrepancia mirando la imagen (adjudicacion.yaml) y vuelve a puntuar."
                          if sin_adj else "Resume el informe al usuario y propone los ajustes de paleografia.md.")}


CAMPO_LEGIBLE = {"anio": "año", "mes": "mes", "dia": "día", "apellidos": "nombre y apellidos", "padre": "padre",
                 "madre": "madre", "testigos": "padrino o testigo", "extracto": "extracto de la nota"}
DEL_ACTO = {"bautismo": "del bautismo", "nacimiento": "del nacimiento", "matrimonio": "del matrimonio",
            "defuncion": "de la defunción", "entierro": "del entierro"}


def para_gramps(arbol: str) -> list[dict]:
    """Filas «Revisar» para propuestas.md: discrepancias del banco de lectura adjudicadas `gramps` o `ambos`, y las
    `dudoso` con `revisar_gramps: true`. Son juicio del modelo sobre la imagen: el usuario decide."""
    d = _dir(arbol)
    refs, adj = _yaml(d / "referencias.yaml"), _yaml(d / "adjudicacion.yaml")
    if not refs or not adj:
        return []
    filas = []
    for bid, ref in refs.items():
        p = d / "lecturas" / f"{bid}.yaml"
        if not p.exists():
            continue
        for campo, lst in _comparar(ref, _yaml(p)).items():
            for j, (r, rv, _lv, quien) in enumerate(lst):
                clave = f"{bid}/{campo}" + (f"/{j + 1}" if len(lst) > 1 else "")
                a = adj.get(clave) or {}
                if r in ACIERTOS or not (a.get("veredicto") in ("gramps", "ambos") or a.get("revisar_gramps")):
                    continue
                fecha = campo in ("anio", "mes", "dia")
                persona = quien or (ref.get("principales") or [{}])[0].get("id")
                docs = ref.get("documentos") or [ref.get("documento")]
                filas.append({
                    "id": f"lectura/{clave}", "persona": persona, "objeto": ref.get("evento") if fecha else None,
                    "cambio": f"Revisar: {CAMPO_LEGIBLE.get(campo, campo)} {DEL_ACTO.get(ref.get('tipo'), 'del acto')}"
                              + (f" ({ref.get('evento')})" if fecha else ""),
                    "ahora": rv, "propuesto": a.get("nota") or "",
                    "nivel": "dudoso" if a.get("veredicto") == "dudoso" else "",
                    "evidencia": f"banco de lectura {bid} (juicio del modelo sobre la imagen): "
                                 + "; ".join(x for x in docs if x)})
    return filas
