"""Lectura de exports de Gramps (XML, comprimido o no) y estimación de privacidad.

El export se lee en solo lectura. El resultado es un diccionario JSON con claves por ID de Gramps
(I…, F…, E…, C…, S…, P…, N…, O…); las referencias internas (handles) se traducen a IDs.
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from common import SourceError

# Versiones del esquema XML de Gramps que el importador conoce. Otra versión -> aviso, no se adivina.
XML_SOPORTADAS = {"1.7.1", "1.7.2"}

TIPOS_NACIMIENTO = {"Birth", "Baptism", "Christening"}
TIPOS_DEFUNCION = {"Death", "Burial", "Cremation"}
EDAD_MIN_PADRE = 12
EDAD_MAX_MADRE = 55
EDAD_MAX_PADRE = 80
ANOS_PRIVACIDAD = 100


# ------------------------------------------------------------------ fechas
_FECHA = re.compile(r"^(-?\d{1,4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?$")


def _fecha_simple(val: str | None) -> dict | None:
    if not val:
        return None
    m = _FECHA.match(val.strip())
    if not m:
        return {"texto": val}
    a, me, d = (int(x) if x else 0 for x in m.groups())
    iso = f"{a:04d}" + (f"-{me:02d}" if me else "") + (f"-{d:02d}" if me and d else "")
    return {"iso": iso, "ano": a or None}


def leer_fecha(el, N: str) -> dict | None:
    """Fecha de un evento/cita: dateval, daterange, datespan o datestr de Gramps."""
    if el is None:
        return None
    dv = el.find(N + "dateval")
    if dv is not None:
        f = _fecha_simple(dv.get("val")) or {}
        tipo, cal = dv.get("type"), dv.get("quality")
        a = f.get("ano")
        f.update({"calificador": tipo, "calidad": cal})
        if a:
            f["ano_min"], f["ano_max"] = {
                "before": (None, a), "after": (a, None), "about": (a - 5, a + 5),
            }.get(tipo, (a, a))
            if cal in ("estimated", "calculated") and tipo is None:
                f["ano_min"], f["ano_max"] = a - 5, a + 5
        f["texto"] = ({"before": "antes de ", "after": "después de ", "about": "hacia "}.get(tipo, "")
                      + (f.get("iso") or dv.get("val") or "") + (f" ({cal})" if cal else ""))
        return f
    for tag, palabra in (("daterange", "entre"), ("datespan", "de")):
        r = el.find(N + tag)
        if r is not None:
            a, b = _fecha_simple(r.get("start")) or {}, _fecha_simple(r.get("stop")) or {}
            return {"texto": f"{palabra} {a.get('iso', '?')} {'y' if tag == 'daterange' else 'a'} {b.get('iso', '?')}",
                    "iso": a.get("iso"), "ano": a.get("ano"), "ano_min": a.get("ano"), "ano_max": b.get("ano"),
                    "calidad": r.get("quality")}
    ds = el.find(N + "datestr")
    if ds is not None and (ds.get("val") or "").strip():
        return {"texto": ds.get("val").strip()}
    return None


# ------------------------------------------------------------------ lectura
def leer_bytes(ruta: str) -> bytes:
    raw = Path(ruta).read_bytes()
    return gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw


def leer_export(ruta: str, forzar: bool = False) -> dict:
    raw = leer_bytes(ruta)
    root = ET.fromstring(raw)
    ns = root.tag.split("}")[0][1:] if root.tag.startswith("{") else ""
    version = ns.rstrip("/").rsplit("/", 1)[-1] if ns else "?"
    if version not in XML_SOPORTADAS and not forzar:
        raise SourceError(f"El export usa Gramps XML {version}; el importador conoce {sorted(XML_SOPORTADAS)}. "
                          "No se adivina el formato: revisa el cambio y amplía XML_SOPORTADAS, o usa --forzar.")
    N = "{" + ns + "}" if ns else ""
    cab = root.find(N + "header")
    creado = cab.find(N + "created") if cab is not None else None

    h2id: dict[str, str] = {}
    for el in root.iter():
        if el.get("handle") and el.get("id"):
            h2id[el.get("handle")] = el.get("id")

    def ref(el, tag):
        return [h2id.get(x.get("hlink"), x.get("hlink")) for x in el.findall(N + tag)]

    def uno(el, tag):
        r = ref(el, tag)
        return r[0] if r else None

    def atributos(el):
        return [{"tipo": a.get("type"), "valor": a.get("value"), "notas": ref(a, "noteref"),
                 "citas": ref(a, "citationref")} for a in el.findall(N + "attribute")]

    datos = {"personas": {}, "familias": {}, "eventos": {}, "citas": {}, "fuentes": {}, "lugares": {},
             "notas": {}, "medios": {}, "repositorios": {}}
    dueños_nota: dict[str, list] = {}

    def apunta_notas(el, dueño: dict):
        for nid in ref(el, "noteref"):
            dueños_nota.setdefault(nid, []).append(dueño)

    for p in root.iter(N + "person"):
        pid = p.get("id")
        nombres = []
        for n in p.findall(N + "name"):
            apellidos = [s.text or "" for s in n.findall(N + "surname")]
            nombres.append({"tipo": n.get("type"), "nombre": n.findtext(N + "first") or "",
                            "apellidos": " ".join(a for a in apellidos if a).strip(),
                            "apodo": n.findtext(N + "nick"), "titulo": n.findtext(N + "title"),
                            "sufijo": n.findtext(N + "suffix"), "citas": ref(n, "citationref")})
        datos["personas"][pid] = {
            "id": pid, "sexo": p.findtext(N + "gender"), "nombres": nombres,
            "eventos": [{"evento": h2id.get(e.get("hlink")), "rol": e.get("role") or "Primary"}
                        for e in p.findall(N + "eventref")],
            "familias_padres": ref(p, "childof"), "familias_propias": ref(p, "parentin"),
            "notas": ref(p, "noteref"), "citas": ref(p, "citationref"), "medios": ref(p, "objref"),
            "atributos": atributos(p), "privado_gramps": p.get("priv") == "1",
        }
        apunta_notas(p, {"tipo": "persona", "id": pid})
        for a in p.findall(N + "attribute"):
            apunta_notas(a, {"tipo": "atributo_persona", "id": pid, "atributo": a.get("type"), "valor": a.get("value")})
        for o in p.findall(N + "objref"):
            apunta_notas(o, {"tipo": "medio_persona", "id": pid})

    for f in root.iter(N + "family"):
        fid = f.get("id")
        rel = f.find(N + "rel")
        datos["familias"][fid] = {
            "id": fid, "relacion": rel.get("type") if rel is not None else None,
            "padre": uno(f, "father"), "madre": uno(f, "mother"),
            "hijos": [{"id": h2id.get(c.get("hlink")), "rel_padre": c.get("frel") or "Birth",
                       "rel_madre": c.get("mrel") or "Birth"} for c in f.findall(N + "childref")],
            "eventos": [{"evento": h2id.get(e.get("hlink")), "rol": e.get("role") or "Family"}
                        for e in f.findall(N + "eventref")],
            "notas": ref(f, "noteref"), "citas": ref(f, "citationref"), "medios": ref(f, "objref"),
            "atributos": atributos(f),
        }
        apunta_notas(f, {"tipo": "familia", "id": fid})

    for e in root.iter(N + "event"):
        eid = e.get("id")
        attrs = atributos(e)
        datos["eventos"][eid] = {
            "id": eid, "tipo": e.findtext(N + "type"), "fecha": leer_fecha(e, N), "lugar": uno(e, "place"),
            "descripcion": e.findtext(N + "description"),
            "testigos": [{"nombre": a["valor"], "notas": a["notas"]} for a in attrs if (a["tipo"] or "").lower() == "witness"],
            "atributos": [a for a in attrs if (a["tipo"] or "").lower() != "witness"],
            "notas": ref(e, "noteref"), "citas": ref(e, "citationref"), "medios": ref(e, "objref"),
        }
        apunta_notas(e, {"tipo": "evento", "id": eid})
        for a in e.findall(N + "attribute"):
            apunta_notas(a, {"tipo": "testigo" if (a.get("type") or "").lower() == "witness" else "atributo_evento",
                             "id": eid, "atributo": a.get("type"), "valor": a.get("value")})

    for c in root.iter(N + "citation"):
        cid = c.get("id")
        datos["citas"][cid] = {"id": cid, "pagina": c.findtext(N + "page"), "fecha": leer_fecha(c, N),
                               "confianza": int(c.findtext(N + "confidence") or 2), "fuente": uno(c, "sourceref"),
                               "notas": ref(c, "noteref"), "medios": ref(c, "objref")}
        apunta_notas(c, {"tipo": "cita", "id": cid})

    for s in root.iter(N + "source"):
        sid = s.get("id")
        datos["fuentes"][sid] = {"id": sid, "titulo": s.findtext(N + "stitle"), "autor": s.findtext(N + "sauthor"),
                                 "publicacion": s.findtext(N + "spubinfo"), "abreviatura": s.findtext(N + "sabbrev"),
                                 "notas": ref(s, "noteref"), "medios": ref(s, "objref"),
                                 "repositorios": [h2id.get(r.get("hlink")) for r in s.findall(N + "reporef")]}
        apunta_notas(s, {"tipo": "fuente", "id": sid})

    for pl in root.iter(N + "placeobj"):
        lid = pl.get("id")
        co = pl.find(N + "coord")
        datos["lugares"][lid] = {
            "id": lid, "tipo": pl.get("type"), "nombre": (pl.find(N + "pname").get("value") if pl.find(N + "pname") is not None
                                                         else pl.findtext(N + "ptitle")),
            "otros_nombres": [x.get("value") for x in pl.findall(N + "pname")][1:],
            "dentro_de": [h2id.get(r.get("hlink")) for r in pl.findall(N + "placeref")],
            "coord": {"lat": co.get("lat"), "long": co.get("long")} if co is not None else None,
            "notas": ref(pl, "noteref"),
        }
        apunta_notas(pl, {"tipo": "lugar", "id": lid})

    for o in root.iter(N + "object"):
        oid = o.get("id")
        fi = o.find(N + "file")
        datos["medios"][oid] = {"id": oid, "ruta": fi.get("src") if fi is not None else None,
                                "mime": fi.get("mime") if fi is not None else None,
                                "descripcion": fi.get("description") if fi is not None else None,
                                "notas": ref(o, "noteref")}

    for r in root.iter(N + "repository"):
        datos["repositorios"][r.get("id")] = {"id": r.get("id"), "nombre": r.findtext(N + "rname"),
                                              "tipo": r.findtext(N + "type")}

    for n in root.iter(N + "note"):
        nid = n.get("id")
        datos["notas"][nid] = {"id": nid, "tipo": n.get("type"), "texto": n.findtext(N + "text") or "",
                               "dueños": dueños_nota.get(nid, [])}

    datos["meta"] = {
        "export": str(ruta), "sha256": hashlib.sha256(raw).hexdigest(),
        "xml_version": version, "gramps_version": creado.get("version") if creado is not None else None,
        "export_creado": creado.get("date") if creado is not None else None,
        "mediapath": cab.findtext(N + "mediapath") if cab is not None else None,
        "recuentos_xml": {t: sum(1 for _ in root.iter(N + t)) for t in
                          ("person", "family", "event", "citation", "source", "placeobj", "note", "object", "repository")},
    }
    return datos


# ------------------------------------------------------------------ utilidades sobre los datos
def nombre(p: dict) -> str:
    if not p:
        return "?"
    n = p["nombres"][0] if p.get("nombres") else {}
    return f"{n.get('nombre', '')} {n.get('apellidos', '')}".strip() or "(sin nombre)"


def eventos_de(datos: dict, p: dict, tipos: set[str] | None = None, roles=("Primary",)) -> list[dict]:
    res = []
    for er in p.get("eventos", []):
        e = datos["eventos"].get(er["evento"])
        if e and er["rol"] in roles and (tipos is None or e["tipo"] in tipos):
            res.append(e)
    return res


def evento_con_contenido(e: dict) -> bool:
    return bool((e.get("fecha") and (e["fecha"].get("ano") or e["fecha"].get("texto")))
                or e.get("lugar") or e.get("citas") or e.get("descripcion") or e.get("notas"))


# ------------------------------------------------------------------ privacidad
def estimar_privacidad(datos: dict, hoy: dt.date | None = None) -> dict:
    """Estado de privacidad de cada persona (política propia: nacidos hace < 100 años sin defunción).

    Cotas del año de nacimiento: directas (nacimiento/bautismo, defunción, matrimonio) y propagadas por
    las relaciones padre-hijo (12–55 años la madre, 12–80 el padre) hasta estabilizarse.
    """
    hoy = hoy or dt.date.today()
    corte = hoy.year - ANOS_PRIVACIDAD  # nacido antes de este año -> más de 100 años
    P = datos["personas"]
    lo: dict[str, int | None] = {i: None for i in P}
    hi: dict[str, int | None] = {i: None for i in P}
    motivo: dict[str, str] = {}

    def baja(i, v, por):
        if v is not None and (hi[i] is None or v < hi[i]):
            hi[i] = v
            motivo[i] = por
            return True
        return False

    def sube(i, v):
        if v is not None and (lo[i] is None or v > lo[i]):
            lo[i] = v
            return True
        return False

    defuncion = {}
    for i, p in P.items():
        for e in eventos_de(datos, p, TIPOS_NACIMIENTO):
            f = e.get("fecha") or {}
            baja(i, f.get("ano_max"), f"{e['tipo']} {f.get('texto')}")
            sube(i, f.get("ano_min"))
        defs = [e for e in eventos_de(datos, p, TIPOS_DEFUNCION) if evento_con_contenido(e)]
        defuncion[i] = bool(defs)
        for e in defs:
            f = e.get("fecha") or {}
            baja(i, f.get("ano_max"), f"{e['tipo']} {f.get('texto')}")
        for fid in p.get("familias_propias", []):
            fam = datos["familias"].get(fid) or {}
            for er in fam.get("eventos", []):
                e = datos["eventos"].get(er["evento"]) or {}
                f = e.get("fecha") or {}
                if e.get("tipo") == "Marriage" and f.get("ano_max"):
                    baja(i, f["ano_max"] - EDAD_MIN_PADRE, f"matrimonio {f.get('texto')}")
    for _ in range(60):
        cambio = False
        for fam in datos["familias"].values():
            for h in fam["hijos"]:
                c = h["id"]
                if c not in P:
                    continue
                for padre, edad_max in ((fam.get("padre"), EDAD_MAX_PADRE), (fam.get("madre"), EDAD_MAX_MADRE)):
                    if padre not in P:
                        continue
                    if hi[c] is not None:
                        cambio |= baja(padre, hi[c] - EDAD_MIN_PADRE, f"hijo {c} nacido ≤ {hi[c]}")
                    if hi[padre] is not None:
                        cambio |= baja(c, hi[padre] + edad_max, f"progenitor {padre} nacido ≤ {hi[padre]}")
                    if lo[padre] is not None:
                        cambio |= sube(c, lo[padre] + EDAD_MIN_PADRE)
                    if lo[c] is not None:
                        cambio |= sube(padre, lo[c] - edad_max)
        if not cambio:
            break
    res = {}
    for i in P:
        if defuncion[i]:
            estado = "fallecido"
        elif hi[i] is not None and hi[i] < corte:
            estado = "presunto_fallecido"
        elif hi[i] is None and lo[i] is None:
            estado = "indeterminado"
        else:
            estado = "privado"
        res[i] = {"estado": estado, "nacimiento_min": lo[i], "nacimiento_max": hi[i], "motivo": motivo.get(i),
                  "publicable": estado in ("fallecido", "presunto_fallecido")}
    return {"corte": corte, "fecha": hoy.isoformat(), "personas": res}
