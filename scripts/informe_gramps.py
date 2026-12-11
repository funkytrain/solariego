"""Vuelta a Gramps: propuestas de cambios por persona e informe de limpieza en .xlsx.

Gramps no se toca nunca: todo se escribe en arboles/<árbol>/propuestas/ y el usuario aplica lo que decida.

  gr.py propuestas <árbol>      -> propuestas/propuestas.md: relaciones y hechos de afirmaciones.yaml comparados
                                   con Gramps, más los `cambios_gramps` de los proyectos de ese árbol.
  gr.py informe-gramps <árbol>  -> propuestas/informe-gramps.xlsx: confianza de las citas, jerarquía de lugares,
                                   fuentes -> repositorios y avisos de limpieza, con una columna "Aplicado".

Los dos conservan lo que el usuario escribió antes ("Tu decisión" en el .md, "Aplicado" en el .xlsx). Lo que Gramps
ya cumple tras una nueva importación deja de proponerse. Solo se listan personas publicables (fallecidas o
presuntamente fallecidas); lo demás se cuenta y no se nombra.
"""
from __future__ import annotations

import collections
import datetime as dt
import re
from pathlib import Path

import yaml

import arbol as arbol_mod
import gramps
import nomenclator as nom
from common import ARBOLES, ROOT, SourceError, comprobar_escritura, ocultar_rutas

CONFIANZA = {0: "Muy baja", 1: "Baja", 2: "Normal", 3: "Alta", 4: "Muy alta"}
NIVEL_CONFIANZA = {"probado": 4, "probable": 3, "posible": 2, "descartado": 0}
RANGO = {"descartado": 0, "posible": 1, "probable": 2, "probado": 3}
BANDERAS_BAJA = {"identificacion_indice": "identificación por índice", "duda": "duda anotada",
                 "arbol_ajeno": "árbol ajeno", "testimonio_oral": "tradición oral", "ia": "comentario de IA"}
HECHO_TIPOS = {"nacimiento": ("Birth",), "bautismo": ("Baptism", "Christening"), "defuncion": ("Death",),
               "entierro": ("Burial",), "matrimonio": ("Marriage",)}
TIPO_LUGAR = {"Country": "País", "Region": "Comunidad autónoma / región", "Province": "Provincia",
              "Municipality": "Municipio", "Locality": "Localidad"}
TIPO_REPO = {"Archive": "Archivo", "Church": "Iglesia", "Web site": "Sitio web"}
SOPORTE = {"Manuscript": "Manuscrito", "Electronic": "Electrónico", "Film": "Película", "Book": "Libro"}
EDITABLES = ("Consultado en", "Soporte consulta", "Aplicado")  # columnas que escribe el usuario y se conservan
APLICADO = ("sí", "no", "más tarde")
TIPO_EVENTO = {"Baptism": "Bautismo", "Christening": "Bautismo", "Birth": "Nacimiento", "Death": "Defunción",
               "Burial": "Entierro", "Marriage": "Matrimonio", "Confirmation": "Confirmación", "Will": "Testamento",
               "Residence": "Residencia", "Occupation": "Oficio"}
ENLACE = {"automatico": "enlace automático del índice de documentos", "confirmado": "enlace confirmado por ti"}
SEP_AUTOR = re.compile(r"\s+-\s*|\s*-\s+")
_MESES = {m: i for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(), 1)}


# ---------------------------------------------------------------- utilidades
def _dir(arbol: str) -> Path:
    arbol_mod._cfg(arbol)  # error claro si el árbol no existe
    d = ARBOLES / arbol / "propuestas"
    comprobar_escritura(d).mkdir(parents=True, exist_ok=True)
    return d


def _pub(datos: dict, pid: str | None) -> bool:
    p = datos["personas"].get(pid) if pid else None
    return bool(p) and p["privacidad"]["publicable"]


def _clave_natural(s) -> list:
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(s or ""))]


def _banderas(datos: dict, nids) -> set[str]:
    res = set()
    for nid in nids or []:
        cl = (datos["notas"].get(nid) or {}).get("clasificacion") or {}
        res |= ({cl.get("principal")} | set(cl.get("etiquetas") or [])) & set(BANDERAS_BAJA)
    return res


def _proyectos(arbol: str) -> list[tuple[str, dict]]:
    from proyecto import arbol_de, cargar_evidencias  # import tardío

    base, res = ROOT / "projects", []
    for p in sorted(base.iterdir()) if base.exists() else []:
        if not ((p / "STATUS.md").exists() and (p / "evidence.yaml").exists()):
            continue
        try:
            if arbol_de(p.name) != arbol:
                continue
        except SourceError:
            continue
        res.append((p.name, cargar_evidencias(p.name)[1]))
    return res


def _personas_cita(datos: dict, idx: dict, cid: str) -> set[str]:
    per = set()
    for sec, oid in idx["cit2"].get(cid, []):
        if sec == "personas":
            per.add(oid)
        elif sec == "eventos":
            per |= set(idx["ev2per"].get(oid, []))
        else:
            f = datos["familias"].get(oid) or {}
            per |= {x for x in (f.get("padre"), f.get("madre")) if x}
    return per


def personas_de_objeto(datos: dict, idx: dict, gid: str) -> set[str]:
    """Personas a las que toca un objeto de Gramps (I, F, E o C): para decidir si es publicable."""
    if gid in datos["personas"]:
        return {gid}
    if gid in datos["familias"]:
        f = datos["familias"][gid]
        return {x for x in (f.get("padre"), f.get("madre")) if x} | {h["id"] for h in f.get("hijos", []) if h.get("id")}
    if gid in datos["eventos"]:
        return set(idx["ev2per"].get(gid, []))
    if gid in datos["citas"]:
        return _personas_cita(datos, idx, gid)
    return set()


def objeto_publicable(arbol: str, gid: str) -> tuple[bool, str]:
    """(publicable, motivo) de un objeto de Gramps del árbol; para `check` (cambios_gramps)."""
    datos = arbol_mod.cargar(arbol)
    if not any(gid in datos[s] for s in ("personas", "familias", "eventos", "citas", "fuentes", "lugares")):
        return False, f"{gid} no existe en Gramps ({arbol})"
    priv = [p for p in personas_de_objeto(datos, arbol_mod.indices(datos), gid) if not _pub(datos, p)]
    return (not priv, f"{gid} toca a persona(s) privada(s): {', '.join(sorted(priv))}" if priv else "")


def _ged_iso(fecha) -> tuple[str | None, int | None]:
    """'3 MAY 1730' -> ('1730-05-03', 1730); 'ABT 1730' -> (None, 1730)."""
    s = str(fecha or "").strip().upper()
    m = re.fullmatch(r"(?:(\d{1,2}) )?(?:([A-Z]{3}) )?(\d{3,4})", s)
    if m and (not m.group(2) or m.group(2) in _MESES):
        d, me, a = m.groups()
        iso = f"{int(a):04d}" + (f"-{_MESES[me]:02d}" if me else "") + (f"-{int(d):02d}" if me and d else "")
        return iso, int(a)
    anos = re.findall(r"\b(\d{3,4})\b", s)
    return None, (int(anos[-1]) if anos else None)


# ---------------------------------------------------------------- lectura de lo que escribió el usuario
def _decisiones_md(p: Path) -> dict[str, str]:
    res = {}
    if not p.exists():
        return res
    for l in p.read_text(encoding="utf-8").splitlines():
        if not l.startswith("|"):
            continue
        celdas = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", l.strip())[1:-1]]
        if len(celdas) >= 2 and re.fullmatch(r"`?[a-z0-9-]+/[A-Za-z0-9/_]+`?", celdas[0]):
            res[celdas[0].strip("`")] = celdas[-1]
    return res


def _aplicado_xlsx(p: Path) -> dict[str, dict[str, dict[str, str]]]:
    """{hoja: {id de la primera columna: {columna editable: valor}}} del informe anterior."""
    if not p.exists():
        return {}
    from openpyxl import load_workbook

    try:
        wb = load_workbook(p, data_only=True)
    except Exception as e:  # noqa: BLE001 - un .xlsx dañado no debe impedir regenerar
        raise SourceError(f"No se puede leer {p} ({e}); si está abierto en Excel, ciérralo.") from None
    res = {}
    for ws in wb.worksheets:
        cab = [c.value for c in ws[1]] if ws.max_row >= 1 else []
        cols = {c: cab.index(c) for c in EDITABLES if c in cab}
        if not cols:
            continue
        hoja = {}
        for r in ws.iter_rows(min_row=2, values_only=True):
            if not r or r[0] is None:
                continue
            vals = {c: str(r[k]) for c, k in cols.items() if k < len(r) and r[k] not in (None, "")}
            if vals:
                hoja[str(r[0])] = vals
        res[ws.title] = hoja
    return res


# ================================================================ propuestas por persona
def _nombre(datos: dict, nuevas: dict, i: str) -> str:
    if i in datos["personas"]:
        return gramps.nombre(datos["personas"][i])
    return (nuevas.get(i) or {}).get("nombre") or i


def _rol(datos: dict, i: str) -> str | None:
    s = (datos["personas"].get(i) or {}).get("sexo")
    return {"M": "padre", "F": "madre"}.get(s)


def _filiacion(datos, nuevas, a) -> dict | None:
    prog, hijo, nivel = a.get("progenitor"), a.get("hijo"), a.get("nivel")
    rol = _rol(datos, prog) or "progenitor"
    ahora, en_gramps, otro = "—", False, None
    if hijo in datos["personas"]:
        padres = []
        for fid in datos["personas"][hijo]["familias_padres"]:
            f = datos["familias"].get(fid) or {}
            padres += [(f.get("padre"), "padre", fid), (f.get("madre"), "madre", fid)]
        en_gramps = any(x == prog for x, _, _ in padres)
        otros = [(x, r, fid) for x, r, fid in padres if x and x != prog and r == rol]
        if otros:
            otro = otros[0]
        ahora = "; ".join(f"{r}: {x} {_nombre(datos, nuevas, x)} ({fid})" for x, r, fid in padres if x) or "sin padres"
    quien = f"{prog} {_nombre(datos, nuevas, prog)}"
    if nivel in ("probado", "probable"):
        if en_gramps:
            cambio, propuesto = "Confirmada", f"añade la cita de la evidencia a la relación ({nivel})"
        elif otro:
            cambio = "Conflicto"
            propuesto = (f"{quien} como {rol}; Gramps tiene a {otro[0]} {_nombre(datos, nuevas, otro[0])}: revísalo con "
                         "el informe del proyecto antes de cambiar nada")
        else:
            cambio = "Añadir relación"
            propuesto = (f"{'crear la persona ' + prog + ' y ' if prog.startswith('N') else ''}{quien} como {rol} "
                         f"de {hijo} {_nombre(datos, nuevas, hijo)}")
    elif nivel == "posible":
        if en_gramps:
            cambio, propuesto = "Solo posible", "está en Gramps pero la evidencia solo la hace posible: nota con el razonamiento"
        else:
            cambio, propuesto = "Nota", f"{quien} como posible {rol} (como nota, nunca como hecho)"
    else:  # descartado
        if not en_gramps:
            return None
        cambio, propuesto = "Revisar", f"la investigación descarta a {quien} como {rol}: quítalo o márcalo"
    return {"persona": hijo, "cambio": f"{cambio}: filiación", "ahora": ahora, "propuesto": propuesto}


def _pareja(datos, nuevas, a) -> dict | None:
    pa = a.get("pareja") or []
    if len(pa) != 2:
        return None
    x, y = pa
    fams = [fid for fid in (datos["personas"].get(x) or {}).get("familias_propias", [])
            if y in {(datos["familias"].get(fid) or {}).get("padre"), (datos["familias"].get(fid) or {}).get("madre")}]
    ahora = f"familia {fams[0]}" if fams else "no son pareja en Gramps"
    quien = f"{x} {_nombre(datos, nuevas, x)} y {y} {_nombre(datos, nuevas, y)}"
    nivel = a.get("nivel")
    if nivel in ("probado", "probable"):
        cambio, propuesto = (("Confirmada", f"añade la cita de la evidencia a la familia ({nivel})") if fams
                             else ("Añadir relación", f"familia de {quien}"))
    elif nivel == "posible":
        cambio, propuesto = ("Solo posible", "nota con el razonamiento") if fams else ("Nota", f"posible pareja: {quien}")
    else:
        if not fams:
            return None
        cambio, propuesto = "Revisar", f"la investigación descarta la pareja {quien}"
    return {"persona": x, "cambio": f"{cambio}: pareja", "ahora": ahora, "propuesto": propuesto}


def _hecho(datos, nuevas, a) -> dict | None:
    i, hecho, nivel = a.get("persona"), a.get("hecho"), a.get("nivel")
    tipos = HECHO_TIPOS.get(hecho, ())
    evs = []
    if i in datos["personas"]:
        p = datos["personas"][i]
        evs = gramps.eventos_de(datos, p, set(tipos))
        if hecho == "matrimonio":
            for fid in p["familias_propias"]:
                for er in (datos["familias"].get(fid) or {}).get("eventos", []):
                    e = datos["eventos"].get(er["evento"])
                    if e and e["tipo"] in tipos:
                        evs.append(e)
    iso, ano = _ged_iso(a.get("fecha"))
    prop = " ".join(str(x) for x in (a.get("fecha"), a.get("lugar") and f"en {a['lugar']}") if x) or "—"
    if not evs:
        ahora = "sin evento"
        coincide = False
    else:
        e = evs[0]
        f = e.get("fecha") or {}
        lugar = arbol_mod._lugar(datos, e.get("lugar"))
        ahora = f"{e['id']}: {f.get('texto') or 'sin fecha'}" + (f", {lugar}" if lugar else "")
        coincide = bool((iso and f.get("iso") == iso) or (not iso and ano and f.get("ano") == ano))
        if coincide and lugar and a.get("lugar") and nom._norm(lugar) not in nom._norm(a["lugar"]):
            ahora += " (el lugar difiere: compruébalo)"
    if nivel in ("probado", "probable"):
        cambio = "Confirmado" if coincide else ("Añadir evento" if not evs else "Corregir")
        propuesto = f"{prop}; añade la cita de la evidencia ({nivel})"
    elif nivel == "posible":
        cambio, propuesto = "Nota", f"{prop} (posible: como nota, no como dato)"
    else:
        if not coincide:
            return None
        cambio, propuesto = "Revisar", f"la investigación descarta {prop}"
    return {"persona": i, "cambio": f"{cambio}: {hecho}", "ahora": ahora, "propuesto": propuesto}


def propuestas(arbol: str) -> dict:
    """Junta lo concluido (afirmaciones.yaml) y los cambios_gramps de los proyectos; escribe propuestas.md."""
    datos = arbol_mod.cargar(arbol)
    idx = arbol_mod.indices(datos)
    d = _dir(arbol)
    md = d / "propuestas.md"
    decisiones = _decisiones_md(md)
    p_af = ARBOLES / arbol / "afirmaciones.yaml"
    af = (yaml.safe_load(p_af.read_text(encoding="utf-8")) if p_af.exists() else None) or {}
    nuevas = af.get("nuevas") or {}

    filas, omitidas = [], 0
    for a in af.get("afirmaciones") or []:
        fn = {"filiacion": _filiacion, "pareja": _pareja, "hecho": _hecho}.get(a.get("tipo"))
        r = fn(datos, nuevas, a) if fn else None
        if not r:
            continue
        r.update({"id": a["id"], "nivel": a.get("nivel"), "evidencia": "; ".join(a.get("fuentes") or [])})
        filas.append(r)
    for slug, ev in _proyectos(arbol):
        for gid, cg in (ev.get("cambios_gramps") or {}).items():
            if not isinstance(cg, dict):
                continue
            obj = cg.get("gramps")
            per = (ev["personas"].get(cg.get("persona")) or {}).get("gramps") or cg.get("persona")
            if obj:
                toca = sorted(personas_de_objeto(datos, idx, obj), key=_clave_natural)
                per = toca[0] if toca else obj
            fuentes = sorted({(ev["afirmaciones"].get(c) or {}).get("fuente") for c in cg.get("afirmaciones") or []} - {None})
            evid = "; ".join(f"{s}: {str((ev['fuentes'].get(s) or {}).get('cita', ''))[:160]}" for s in fuentes)
            filas.append({"id": f"{slug}/{gid}", "persona": per, "objeto": obj,
                          "cambio": f"Cambio: {cg.get('campo')}" + (f" ({obj})" if obj else ""),
                          "ahora": str(cg.get("ahora") or "—"), "propuesto": str(cg.get("propuesto")),
                          "nivel": cg.get("nivel") or "", "evidencia": "; ".join(x for x in (evid, cg.get("motivo")) if x)})
    import lectura  # aquí y no arriba: lectura importa medios, que no hace falta para el resto del informe

    filas += lectura.para_gramps(arbol)  # posibles errores del árbol hallados en el banco de prueba de lectura
    import calibracion

    filas += calibracion.para_gramps(arbol)  # lo adjudicado con el usuario al cerrar una calibración ciega

    def publicable(f) -> bool:
        for gid in (f.get("persona"), f.get("objeto")):
            if not gid or gid.startswith("N"):  # N####: personas nuevas, ya pasaron `check`
                continue
            toca = personas_de_objeto(datos, idx, gid)
            if not toca and gid not in datos["personas"]:
                if not any(gid in datos[s] for s in ("fuentes", "lugares")):
                    return False  # ID desconocido: no se lista
            if not all(_pub(datos, p) for p in toca):
                return False
        return True
    visibles = []
    for f in filas:
        if publicable(f):
            visibles.append(f)
        else:
            omitidas += 1

    cerrar = re.compile(r"^\s*(hecho|aplicad|no\b|rechaz)", re.I)
    for f in visibles:
        f["decision"] = decisiones.get(f["id"], "")
        f["cerrada"] = bool(cerrar.match(f["decision"]))

    def bloque(fs) -> list[str]:
        out = []
        por_persona = collections.defaultdict(list)
        for f in fs:
            por_persona[f.get("persona") or "?"].append(f)
        for per in sorted(por_persona, key=_clave_natural):
            nombre = _nombre(datos, nuevas, per) if per != "?" else ""
            out += [f"### {per} {nombre}".rstrip(), "",
                    "| ID | Cambio | Ahora en Gramps | Propuesto | Nivel | Evidencia | Tu decisión |",
                    "|---|---|---|---|---|---|---|"]
            for f in sorted(por_persona[per], key=lambda f: _clave_natural(f["id"])):
                celdas = [f"`{f['id']}`", f["cambio"], f["ahora"], f["propuesto"], f.get("nivel") or "",
                          f.get("evidencia") or "", f["decision"]]
                out.append("| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in celdas) + " |")
            out.append("")
        return out

    abiertas = [f for f in visibles if not f["cerrada"]]
    cerradas = [f for f in visibles if f["cerrada"]]
    out = [f"# Propuestas para Gramps — árbol {arbol}", "",
           f"Generado el {dt.date.today().isoformat()} con `gr.py propuestas {arbol}` (importación del "
           f"{datos['meta'].get('importado', '?')}). **Nada de esto se ha cambiado en Gramps**: lo aplicas tú si estás "
           "de acuerdo.", "",
           "- Escribe en **Tu decisión** «hecho» cuando lo hayas aplicado, «no» si decides no aplicarlo, o un "
           "comentario. Se conserva al regenerar; «hecho» y «no» pasan la fila a *Cerradas*.",
           "- **Confirmada / Confirmado**: Gramps ya lo tiene; solo falta añadir la cita (con libro y folio) de la "
           "evidencia. **Conflicto** y **Revisar**: léelo con el informe del proyecto antes de tocar nada.",
           "- Las personas `N####` aún no están en Gramps: cuando las crees, dime su ID para enlazarlas.",
           "- La limpieza general (confianza de las citas, lugares, repositorios) está en `informe-gramps.xlsx`.", ""]
    if omitidas:
        out += [f"_{omitidas} propuesta(s) de personas no publicables no se listan aquí._", ""]
    out += [f"## Pendientes ({len(abiertas)})", ""] + (bloque(abiertas) or ["Ninguna.", ""])
    if cerradas:
        out += [f"## Cerradas ({len(cerradas)})", ""] + bloque(cerradas)
    comprobar_escritura(md).write_text(ocultar_rutas("\n".join(out) + "\n"), encoding="utf-8")
    tipos = collections.Counter(f["cambio"].split(":")[0] for f in abiertas)
    return {"arbol": arbol, "archivo": str(md.relative_to(ROOT)), "pendientes": len(abiertas), "cerradas": len(cerradas),
            "por_tipo": dict(tipos), "personas_nuevas": len(nuevas), "omitidas_no_publicables": omitidas,
            "siguiente": "Resume al usuario en español las pendientes (sobre todo Conflicto y Revisar); él decide y aplica."}


# ================================================================ informe de limpieza (.xlsx)
def _niveles_por_cita(arbol: str) -> dict[str, list[tuple[str, str]]]:
    """Cita de Gramps -> [(nivel, referencia)] de las conclusiones que usan la fuente que le corresponde."""
    res = collections.defaultdict(list)
    for slug, ev in _proyectos(arbol):
        S, C, R, P = ev["fuentes"], ev["afirmaciones"], ev["relaciones"], ev["personas"]
        por_fuente = collections.defaultdict(set)
        for cid, c in C.items():
            por_fuente[c.get("fuente")].add(cid)
        for sid, s in S.items():
            gcs = s.get("gramps_cita")
            if not gcs:
                continue
            cids = por_fuente[sid]
            usos = [(r.get("nivel"), f"{slug}/{rid}") for rid, r in R.items() if cids & set(r.get("afirmaciones") or [])]
            usos += [((p.get(h) or {}).get("nivel"), f"{slug}/{pid}/{h}") for pid, p in P.items() for h in HECHO_TIPOS
                     if (p.get(h) or {}).get("nivel") and cids & set((p.get(h) or {}).get("afirmaciones") or [])]
            for gc in [gcs] if isinstance(gcs, str) else gcs:
                res[gc] += [u for u in usos if u[0] in RANGO]
    return res


def _confianzas(arbol: str, datos: dict, idx: dict) -> tuple[list[dict], int]:
    indice = arbol_mod._indice_medios(arbol) or {}
    img: dict[str, str] = {}
    for a in indice.get("archivos", []):
        dst = a.get("destino") or {}
        if a.get("estado") in ("automatico", "confirmado") and dst.get("evento"):
            if img.get(dst["evento"]) != "confirmado":
                img[dst["evento"]] = a["estado"]
    por_cita = _niveles_por_cita(arbol)
    filas, omitidas = [], 0
    for cid, c in datos["citas"].items():
        eventos = [oid for sec, oid in idx["cit2"].get(cid, []) if sec == "eventos"]
        flags = _banderas(datos, c.get("notas"))
        for eid in eventos:
            flags |= _banderas(datos, datos["eventos"][eid].get("notas"))
        foto = next((img[e] for e in eventos if e in img), None)
        niveles = por_cita.get(cid)
        txt_flags = ", ".join(BANDERAS_BAJA[f] for f in sorted(flags))
        if niveles:
            validos = [n for n in niveles if n[0] != "descartado"]
            if validos:
                mejor = max(validos, key=lambda n: RANGO[n[0]])
                prop, motivo = NIVEL_CONFIANZA[mejor[0]], f"La investigación concluye «{mejor[0]}» con esta fuente ({mejor[1]})"
            else:
                prop = 0
                motivo = f"La investigación descarta lo que sostiene esta cita ({niveles[0][1]}): ver propuestas.md"
        elif foto and flags:
            prop, motivo = 2, (f"Partida fotografiada en tu carpeta, pero con nota de {txt_flags}: resuélvela antes de "
                               "subir la confianza")
        elif foto:
            prop, motivo = 3, f"Partida fotografiada en tu carpeta y enlazada a este evento ({ENLACE[foto]})"
        elif flags:
            prop, motivo = 1, (f"Nota de {txt_flags} en este evento o esta cita, y sin imagen de la partida en tu "
                               "carpeta")
        else:
            continue
        if prop == c.get("confianza"):
            continue
        personas = _personas_cita(datos, idx, cid)
        if not all(_pub(datos, p) for p in personas):
            omitidas += 1
            continue
        f = datos["fuentes"].get(c.get("fuente")) or {}
        usada = []
        for sec, oid in idx["cit2"].get(cid, [])[:3]:
            if sec == "eventos":
                e = datos["eventos"][oid]
                quien = ", ".join(f"{p} {gramps.nombre(datos['personas'][p])}" for p in idx["ev2per"].get(oid, [])[:2])
                usada.append(f"{TIPO_EVENTO.get(e['tipo'], e['tipo'])} {(e.get('fecha') or {}).get('texto') or ''} — {quien}")
            elif sec == "personas":
                usada.append(f"{oid} {gramps.nombre(datos['personas'][oid])}")
            else:
                usada.append(f"familia {oid}")
        filas.append({"Cita": cid, "Confianza ahora": f"{c.get('confianza')} {CONFIANZA.get(c.get('confianza'), '')}",
                      "Propuesta": f"{prop} {CONFIANZA[prop]}", "Motivo": motivo,
                      "Fuente": f"{f.get('id', '')} {f.get('titulo') or ''} — {f.get('autor') or ''}",
                      "Página": c.get("pagina") or "", "Fecha": (c.get("fecha") or {}).get("texto") or "",
                      "Usada en": "; ".join(usada),
                      "_orden": (_clave_natural(f.get("autor")), _clave_natural(f.get("titulo")), _clave_natural(c.get("pagina")))})
    filas.sort(key=lambda f: f.pop("_orden"))
    return filas, omitidas


def _lugares(arbol: str, datos: dict) -> tuple[list[dict], list[dict], list[dict]]:
    base, lugares = nom.cargar()
    por_id = {l["id"]: l for l in lugares}
    mapa = nom._leer_mapa(arbol)
    usos = collections.Counter(e.get("lugar") for e in datos["eventos"].values() if e.get("lugar"))
    gramps_de = {}  # (tipo, nombre normalizado) -> ID de Gramps que ya lo representa
    for lid, m in mapa.items():
        l = por_id.get(m.get("nomenclator"))
        if l:
            t = "Province" if str(l.get("tipo", "")).startswith("provincia") else "Municipality"
            gramps_de.setdefault((t, nom._norm(l["nombre"])), lid)
    for lid, lg in datos["lugares"].items():  # lugares que el usuario ya ha creado con su tipo
        if lg.get("tipo") in TIPO_LUGAR:
            gramps_de[(lg["tipo"], nom._norm(lg["nombre"]))] = lid
    prov_pais = {nom._norm(re.sub(r"\s*\(.*\)$", "", str(l.get("provincia") or ""))): l.get("pais") or "España"
                 for l in lugares if l.get("provincia")}
    com = yaml.safe_load((nom.DIR / "_comunidades.yaml").read_text(encoding="utf-8")) or {}
    comunidad = {nom._norm(k): v for k, v in (com.get("provincias") or {}).items()}
    for a, k in (com.get("alias") or {}).items():
        comunidad[nom._norm(a)] = (com.get("provincias") or {}).get(k)
    region_ext = {}  # provincia extranjera -> región, del paréntesis del nomenclátor
    for l in lugares:
        m = re.fullmatch(r"\s*(.+?)\s*\((.+)\)\s*", str(l.get("provincia") or ""))
        if m and l.get("pais"):
            region_ext[nom._norm(m.group(1))] = (m.group(2), l["pais"])
    regiones_pais = {nom._norm(v): "España" for v in comunidad.values() if v}
    regiones_pais.update({nom._norm(r): pa for r, pa in region_ext.values()})
    sin_region: set[str] = set()
    crear: dict[tuple, dict] = {}

    def existente(tipo, nombre) -> str | None:
        lid = gramps_de.get((tipo, nom._norm(nombre)))
        return f"{lid} {datos['lugares'][lid]['nombre']}" if lid else None

    def pais_de(pais) -> str:
        return existente("Country", pais) or nuevo("Country", pais, None)

    def nuevo(tipo, nombre, dentro) -> str:
        k = (tipo, nom._norm(nombre), nom._norm(dentro or ""))
        if k not in crear:
            crear[k] = {"ID": f"{TIPO_LUGAR[tipo]}: {nombre}" + (f" ({re.sub(r'^P\d+ ', '', dentro).split(' (')[0]})"
                                                                 if dentro else ""),
                        "Nombre": nombre, "Tipo": f"{TIPO_LUGAR[tipo]} ({tipo})",
                        "Dentro de": dentro or "—", "Usado por": 0, "_nivel": list(TIPO_LUGAR).index(tipo)}
        crear[k]["Usado por"] += 1
        return f"{nombre} ({TIPO_LUGAR[tipo].lower()}, crear)"

    def region_de(prov, pais) -> str:
        r = comunidad.get(nom._norm(prov)) if pais == "España" else (region_ext.get(nom._norm(prov)) or (None,))[0]
        if not r:
            sin_region.add(f"{prov} ({pais})")
            return pais_de(pais)
        return existente("Region", r) or nuevo("Region", r, pais_de(pais))

    def provincia(nombre, pais) -> str:
        return existente("Province", nombre) or nuevo("Province", nombre, region_de(nombre, pais))

    filas, sin = [], []
    for lid, lg in sorted(datos["lugares"].items(), key=lambda x: (-usos[x[0]], x[0])):
        m = mapa.get(lid)
        l = por_id.get(m.get("nomenclator")) if m else None
        actual_dentro = ", ".join(f"{x} {(datos['lugares'].get(x) or {}).get('nombre', '')}" for x in lg.get("dentro_de") or [])
        if not l and lg.get("tipo") in ("Country", "Region", "Province"):  # niveles de la jerarquía que ya creaste
            n = nom._norm(lg["nombre"])
            dentro = None
            if lg["tipo"] == "Province" and n in prov_pais:
                dentro = region_de(lg["nombre"], prov_pais[n])
            elif lg["tipo"] == "Region" and n in regiones_pais:
                dentro = pais_de(regiones_pais[n])
            if dentro and not lg.get("dentro_de"):
                filas.append({"Lugar": lid, "Nombre en Gramps": lg["nombre"], "Eventos": usos[lid], "Nomenclátor": "",
                              "Tipo ahora": lg["tipo"], "Tipo propuesto": f"{TIPO_LUGAR[lg['tipo']]} ({lg['tipo']})",
                              "Dentro de ahora": "—", "Dentro de (propuesto)": dentro})
            continue
        if not l:
            sin.append({"Tipo": "Lugar sin nomenclátor", "ID": lid,
                        "Detalle": f"{lg['nombre']} ({usos[lid]} eventos)",
                        "Qué hacer": f"Dime qué lugar es; lo asigno con gr.py nomenclator --arbol {arbol} --asignar {lid} <id>"})
            continue
        pais = l.get("pais") or "España"
        prov = re.sub(r"\s*\(.*\)$", "", str(l.get("provincia") or "")).strip()
        tl = str(l.get("tipo") or "")
        if tl.startswith("provincia"):
            tipo = "Province"
            dentro = region_de(prov or l["nombre"], pais)
        elif tl.startswith("pedanía de "):
            tipo = "Locality"
            muni = tl[len("pedanía de "):].strip()
            dentro = existente("Municipality", muni) or nuevo("Municipality", muni, provincia(prov, pais))
        else:
            tipo = "Municipality"
            dentro = provincia(prov, pais) if prov else pais_de(pais)
        ya_tipo = lg.get("tipo") == tipo
        ya_dentro = bool(lg.get("dentro_de")) and any(
            dentro.startswith(x) or nom._norm((datos["lugares"].get(x) or {}).get("nombre", "")) == nom._norm(dentro.split(" (")[0])
            for x in lg["dentro_de"])
        if ya_tipo and ya_dentro:
            continue
        filas.append({"Lugar": lid, "Nombre en Gramps": lg["nombre"], "Eventos": usos[lid], "Nomenclátor": l["id"],
                      "Tipo ahora": lg.get("tipo") or "", "Tipo propuesto": f"{TIPO_LUGAR[tipo]} ({tipo})",
                      "Dentro de ahora": actual_dentro or "—", "Dentro de (propuesto)": dentro})
    lista_crear = sorted(crear.values(), key=lambda c: (c.pop("_nivel"), _clave_natural(c["Nombre"])))
    for s in sorted(sin_region):
        sin.append({"Tipo": "Provincia sin comunidad o región", "ID": s, "Detalle": s,
                    "Qué hacer": "Añádela en assets/nomenclator/_comunidades.yaml (o la región en el nomenclátor)"})
    return filas, lista_crear, sin


def _repositorios(datos: dict, previo: dict) -> tuple[list[dict], list[dict], list[dict]]:
    """Custodia (primer archivo del nomenclátor) y lugar de consulta (vía habitual del archivo, o lo que el usuario
    escribió en «Consultado en» del informe anterior) de cada fuente parroquial."""
    base, lugares = nom.cargar()
    archivos = base.get("archivos", {})
    repos_gramps = {nom._norm(r.get("nombre") or ""): rid for rid, r in datos["repositorios"].items()}
    filas, avisos, crear = [], [], {}
    for sid, f in sorted(datos["fuentes"].items()):
        autor = f.get("autor") or ""
        trozos = SEP_AUTOR.split(autor, maxsplit=1)
        lugar_txt, parroquia = (trozos + [""])[:2]
        if len(trozos) < 2 or not lugar_txt.strip():
            avisos.append({"Tipo": "Fuente no parroquial", "ID": sid,
                           "Detalle": f"{f.get('titulo') or ''} — {autor or '(sin autor)'}",
                           "Qué hacer": "Sin propuesta automática: enlázala tú al archivo que la custodia (notarial, "
                                        "judicial, AHN, AGI…)"})
            continue
        cand = [l for l in lugares if nom._norm(lugar_txt) in nom._claves(l)]
        if len(cand) != 1:
            avisos.append({"Tipo": "Lugar de la fuente sin nomenclátor" if not cand else "Lugar de la fuente ambiguo",
                           "ID": sid, "Detalle": f"{f.get('titulo') or ''} — {autor}",
                           "Qué hacer": "Dime de qué lugar es para proponer el archivo"})
            continue
        l = cand[0]
        arch = l.get("archivo") or []
        arch = [arch] if isinstance(arch, str) else list(arch)
        if not arch:
            continue

        def repo(clave):
            if clave == "PARROQUIA":
                return f"Archivo parroquial de {parroquia.strip()} ({l['nombre']})", "Church", None, "sin_verificar", \
                    archivos.get("PARROQUIA", {}).get("nota")
            a = archivos.get(clave, {})
            return a.get("nombre", clave), "Archive", a.get("contacto"), a.get("estado"), a.get("nota")
        nombre, tipo, contacto, estado, nota = repo(arch[0])
        cons = next((archivos[x]["consulta"] for x in arch if (archivos.get(x) or {}).get("consulta")), None) or {}
        tuyo = previo.get(sid, {})
        consultado = tuyo.get("Consultado en", cons.get("repositorio") or "")
        sop_cons = tuyo.get("Soporte consulta") or (
            f"{SOPORTE[cons['soporte']]} ({cons['soporte']})" if cons.get("soporte") and consultado == cons.get("repositorio")
            else "")
        enlazados = {r for r in f.get("repositorios") or []}
        faltan = [n for n in dict.fromkeys([nombre, consultado]) if n and repos_gramps.get(nom._norm(n)) not in enlazados]
        if not faltan:
            continue
        for n in faltan:
            k = nom._norm(n)
            if k in repos_gramps:
                continue
            if n == nombre:
                c = crear.setdefault(k, {"Nombre": n, "Tipo": f"{TIPO_REPO[tipo]} ({tipo})",
                                         "Contacto (público)": contacto or "", "Estado del dato": estado or "", "Fuentes": 0})
            else:
                conocido = next((a for a in archivos.values() if nom._norm(a.get("nombre", "")) == k), None)
                tr = "Web site" if k == "familysearch" else ("Archive" if conocido else None)
                c = crear.setdefault(k, {"Nombre": n, "Tipo": f"{TIPO_REPO[tr]} ({tr})" if tr else "(elige el tipo)",
                                         "Contacto (público)": (conocido or {}).get("contacto") or "",
                                         "Estado del dato": (conocido or {}).get("estado") or "", "Fuentes": 0})
            c["Fuentes"] += 1
        con_id = lambda n: n + (f" ({repos_gramps[nom._norm(n)]})" if nom._norm(n) in repos_gramps else "")
        otros = [repo(x)[0] for x in arch[1:]]
        filas.append({"Fuente": sid, "Libro": f.get("titulo") or "", "Parroquia": autor,
                      "Custodia (repositorio)": con_id(nombre), "Soporte": f"{SOPORTE['Manuscript']} (Manuscript)",
                      "Signatura": f.get("titulo") or "", "Consultado en": consultado, "Soporte consulta": sop_cons,
                      "También en": "; ".join(otros), "Estado del dato": estado or "",
                      "Nota del archivo": "; ".join(x for x in (nota, cons.get("nota") and
                                                              f"Consulta: {cons['nota']} ({cons.get('estado')})") if x)})
    return filas, list(crear.values()), avisos


def _avisos_fuentes(datos: dict, idx: dict) -> list[dict]:
    av = []
    usadas = collections.Counter(c.get("fuente") for c in datos["citas"].values())
    vistos = collections.defaultdict(list)
    for sid, f in sorted(datos["fuentes"].items()):
        vistos[(nom._norm(f.get("titulo") or ""), nom._norm(f.get("autor") or ""))].append(sid)
        if not usadas[sid]:
            av.append({"Tipo": "Fuente sin citas", "ID": sid, "Detalle": f"{f.get('titulo') or ''} — {f.get('autor') or ''}",
                       "Qué hacer": "Bórrala o fúndela si sobra"})
        t = (f.get("titulo") or "").strip()
        parroquial = len(SEP_AUTOR.split(f.get("autor") or "", maxsplit=1)) == 2
        if t and parroquial and not re.fullmatch(r"[A-ZÑ]{1,6} \d{3,4}-\d{3,4}", t):
            av.append({"Tipo": "Título con otro formato", "ID": sid, "Detalle": f"{t} — {f.get('autor') or ''}",
                       "Qué hacer": "Comprueba que es un solo libro; si son varios, una fuente por libro"})
    for (t, a), sids in vistos.items():
        if len(sids) > 1:
            f = datos["fuentes"][sids[0]]
            av.append({"Tipo": "Fuente duplicada", "ID": ", ".join(sids),
                       "Detalle": f"{f.get('titulo') or ''} — {f.get('autor') or ''}",
                       "Qué hacer": "Fusiónalas en Gramps (mismo libro y parroquia)"})
    sin_folio = collections.defaultdict(list)
    for cid, c in datos["citas"].items():
        if not (c.get("pagina") or "").strip() and all(_pub(datos, p) for p in _personas_cita(datos, idx, cid)):
            sin_folio[c.get("fuente")].append(cid)
    for sid, cids in sorted(sin_folio.items(), key=lambda x: -len(x[1])):
        f = datos["fuentes"].get(sid) or {}
        av.append({"Tipo": "Citas sin folio", "ID": sid,
                   "Detalle": f"{len(cids)} en {f.get('titulo') or ''} — {f.get('autor') or ''}: "
                              + ", ".join(sorted(cids)[:20]) + (" …" if len(cids) > 20 else ""),
                   "Qué hacer": "Añade libro y folio cuando tengas la partida delante"})
    return av


def _escribir_xlsx(ruta: Path, hojas: list[tuple[str, list[str], list[dict], dict]], previo: dict) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    wb.remove(wb.active)
    cab_font, cab_fill = Font(bold=True), PatternFill("solid", fgColor="DDDDDD")
    tu_fill = PatternFill("solid", fgColor="FFF2CC")  # columnas que escribe el usuario
    for titulo, columnas, filas, anchos in hojas:
        ws = wb.create_sheet(titulo)
        if titulo == "Léeme":
            for i, linea in enumerate(columnas, 1):
                c = ws.cell(row=i, column=1, value=linea)
                c.alignment = Alignment(wrap_text=True, vertical="top")
                if i == 1:
                    c.font = Font(bold=True, size=14)
                elif linea and linea.endswith(":"):
                    c.font = Font(bold=True)
            ws.column_dimensions["A"].width = 120
            continue
        cols = columnas + ["Aplicado"]
        ws.append(cols)
        for c in ws[1]:
            c.font, c.fill = cab_font, (tu_fill if c.value in EDITABLES else cab_fill)
        prev = previo.get(titulo, {})
        for f in filas:
            ws.append([f.get(k, "") for k in columnas] + [prev.get(str(f.get(columnas[0], "")), {}).get("Aplicado", "")])
        for i, col in enumerate(cols, 1):
            ws.column_dimensions[get_column_letter(i)].width = anchos.get(col, 14)
            if anchos.get(col, 14) >= 40:
                for c in ws[get_column_letter(i)][1:]:
                    c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "B2"
        if filas:
            ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(filas) + 1}"
            dv = DataValidation(type="list", formula1='"' + ",".join(APLICADO) + '"', allow_blank=True,
                                showErrorMessage=False)
            ws.add_data_validation(dv)
            letra = get_column_letter(len(cols))
            dv.add(f"{letra}2:{letra}{len(filas) + 1}")
    tmp = comprobar_escritura(ruta.with_name(ruta.stem + ".tmp.xlsx"))
    wb.save(tmp)
    try:
        tmp.replace(comprobar_escritura(ruta))
    except PermissionError:
        tmp.unlink(missing_ok=True)
        raise SourceError(f"No se puede escribir {ruta}: ciérralo en Excel y vuelve a ejecutar la orden.") from None


def informe(arbol: str) -> dict:
    """Informe de limpieza para Gramps en propuestas/informe-gramps.xlsx."""
    datos = arbol_mod.cargar(arbol)
    idx = arbol_mod.indices(datos)
    d = _dir(arbol)
    ruta = d / "informe-gramps.xlsx"
    previo = _aplicado_xlsx(ruta)

    conf, conf_omit = _confianzas(arbol, datos, idx)
    lug, lug_crear, lug_sin = _lugares(arbol, datos)
    rep, rep_crear, rep_av = _repositorios(datos, previo.get("Fuentes-repositorios", {}))
    avisos = lug_sin + rep_av + _avisos_fuentes(datos, idx)
    for a in avisos:
        a["Aviso"] = f"{a['Tipo']}: {a['ID']}"

    meta = datos["meta"]
    leeme = [
        f"Informe de limpieza para Gramps — árbol {arbol}",
        f"Generado el {dt.date.today().isoformat()} con gr.py informe-gramps {arbol}, sobre el export del "
        f"{meta.get('export_creado', '?')} (importado el {meta.get('importado', '?')}).",
        "",
        "Qué es:",
        "Cambios de orden general que propongo para tu árbol. Nada se ha cambiado en Gramps: aplicas tú lo que quieras, "
        "en el orden de las hojas. En la columna «Aplicado» puedes poner sí, no, más tarde o un comentario; se conserva "
        "cuando regenero el informe. Cuando exportes de nuevo, lo que Gramps ya cumpla desaparece del informe.",
        "",
        "Hojas, en el orden en que conviene aplicarlas:",
        f"1. Repositorios a crear ({len(rep_crear)}): archivos que guardan los libros y sitios donde se consultan.",
        f"2. Fuentes-repositorios ({len(rep)}): cada libro con dos repositorios: el que lo custodia (soporte "
        "manuscrito, signatura) y donde lo consultaste (soporte de la consulta).",
        f"3. Lugares a crear ({len(lug_crear)}): países, comunidades autónomas o regiones, provincias y municipios que "
        "faltan, de arriba abajo.",
        f"4. Lugares ({len(lug)}): tipo y «dentro de» de cada lugar de tu árbol.",
        f"5. Confianza de citas ({len(conf)}): cambios de la confianza de las citas, con el motivo.",
        f"6. Avisos ({len(avisos)}): fuentes duplicadas o sin citas, títulos con varios libros, citas sin folio, "
        "lugares sin emparejar.",
        "",
        "Reglas de la confianza (0 Muy baja – 4 Muy alta):",
        "• Si un proyecto ha concluido algo con la fuente de esa cita: probado → 4, probable → 3, posible → 2; "
        "si solo la usa para descartar → 0 (y la propuesta está en propuestas.md).",
        "• Si tienes la partida fotografiada en tu carpeta y enlazada a ese evento → 3 (Alta); si además hay una nota de "
        "identificación por índice, duda, árbol ajeno, tradición oral o comentario de IA → se queda en 2 hasta confirmarla.",
        "• Si solo hay una de esas notas, sin imagen → 1 (Baja).",
        "• En los demás casos no propongo nada (se queda como esté).",
        "",
        "Lugares: jerarquía administrativa actual País > Comunidad autónoma (región, fuera de España) > Provincia > "
        "Municipio (> Localidad para las pedanías). Para la comunidad uso el tipo «Región» de Gramps; puedes escribir "
        "«Comunidad autónoma» como tipo propio si lo prefieres. Las diócesis no se ponen como lugares: están en el "
        "nomenclátor. Los nombres de los tipos en la interfaz en español de Gramps pueden diferir algo (entre "
        "paréntesis, el nombre interno).",
        "Repositorios: la custodia es el primer archivo que da el nomenclátor para ese lugar («También en», los demás). "
        "«Consultado en» lo relleno con la vía habitual de ese archivo (FamilySearch, copia digital del archivo) cuando la "
        "conozco: corrígelo o complétalo en la celda (columnas amarillas) y lo conservo al regenerar; si escribes un "
        "sitio nuevo, aparece en «Repositorios a crear». Revisa el «Estado del dato»: sin_verificar quiere decir que no "
        "está comprobado.",
    ]
    if conf_omit:
        leeme += ["", f"Privacidad: {conf_omit} cambios de confianza de citas de personas no publicables no se listan."]
    hojas = [
        ("Léeme", leeme, [], {}),
        ("Repositorios a crear", ["Nombre", "Tipo", "Contacto (público)", "Estado del dato", "Fuentes"], rep_crear,
         {"Nombre": 45, "Tipo": 18, "Contacto (público)": 60, "Estado del dato": 14}),
        ("Fuentes-repositorios", ["Fuente", "Libro", "Parroquia", "Custodia (repositorio)", "Soporte", "Signatura",
                                  "Consultado en", "Soporte consulta", "También en", "Estado del dato",
                                  "Nota del archivo"], rep,
         {"Libro": 22, "Parroquia": 40, "Custodia (repositorio)": 45, "Soporte": 22, "Consultado en": 34,
          "Soporte consulta": 22, "También en": 40, "Nota del archivo": 60}),
        ("Lugares a crear", ["ID", "Nombre", "Tipo", "Dentro de", "Usado por"], lug_crear,
         {"Nombre": 28, "Tipo": 26, "Dentro de": 40}),
        ("Lugares", ["Lugar", "Nombre en Gramps", "Eventos", "Nomenclátor", "Tipo ahora", "Tipo propuesto",
                     "Dentro de ahora", "Dentro de (propuesto)"], lug,
         {"Nombre en Gramps": 26, "Nomenclátor": 20, "Tipo propuesto": 26, "Dentro de ahora": 26,
          "Dentro de (propuesto)": 40}),
        ("Confianza de citas", ["Cita", "Confianza ahora", "Propuesta", "Motivo", "Fuente", "Página", "Fecha",
                                "Usada en"], conf,
         {"Confianza ahora": 16, "Propuesta": 14, "Motivo": 50, "Fuente": 40, "Usada en": 50}),
        ("Avisos", ["Aviso", "Tipo", "ID", "Detalle", "Qué hacer"], avisos,
         {"Aviso": 30, "Tipo": 28, "ID": 18, "Detalle": 70, "Qué hacer": 50}),
    ]
    resueltas = {}
    for titulo, cols, filas, _ in hojas[1:]:
        antes = set(previo.get(titulo, {}))
        ahora = {str(f.get(cols[0])) for f in filas}
        if antes - ahora:
            resueltas[titulo] = len(antes - ahora)
    _escribir_xlsx(ruta, hojas, previo)
    return {"arbol": arbol, "archivo": str(ruta.relative_to(ROOT)),
            "filas": {t: len(f) for t, _, f, _ in hojas[1:]},
            "confianza_propuesta": dict(collections.Counter(f["Propuesta"] for f in conf)),
            "confianza_omitidas_no_publicables": conf_omit,
            "ya_no_propuestas_desde_el_anterior": resueltas,
            "siguiente": "Enseña al usuario el resumen por hoja; él aplica en Gramps y marca «Aplicado»."}
