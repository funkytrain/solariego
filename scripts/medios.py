"""Índice de la carpeta de documentos de un árbol: qué partida es cada archivo y a quién de Gramps toca.

La carpeta de documentos es de SOLO LECTURA: aquí solo se recorre (os.walk, stat). El índice vive en
.cache/<árbol>/medios.json (no se sube: los nombres de archivo incluyen personas vivas).

Convención de nombres que se reconoce (la del usuario y la de GenHelper):
    TIPO NOMBRES APELLIDOS AÑO [parte].ext
    MATRIMONIO NOMBRES APELLIDOS Y NOMBRES APELLIDOS AÑO [parte].ext
con prefijos opcionales POSIBLE (duda del propio usuario), INDICE (captura de un índice, no la partida),
PARTIDA, CERTIFICADO, EXPEDIENTE MATRIMONIAL. La fecha puede ser dd-mm-aaaa.

Estados de cada archivo:
  automatico     un solo candidato cumple nombre, apellidos y año del acto (±1) — sigue siendo un
                 emparejamiento de nombre de archivo, no una lectura del documento
  confirmado     el usuario lo ha confirmado (medios-confirmaciones.local.yaml)
  sugerencia     hay candidatos, pero el año no se puede contrastar, hay homónimos, el propio archivo dice
                 POSIBLE o la coincidencia es parcial: NUNCA se da por enlazado
  sin_emparejar  sigue la convención, pero nadie del árbol encaja (a menudo: aún no está en Gramps)
  sin_patron     imagen o PDF que no sigue la convención (fotos, catastro, expedientes por folio…)
  otro           transcripciones, notas, hojas de cálculo, etc. (las transcripciones se intentan emparejar)
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
from pathlib import Path

import yaml
from rapidfuzz import fuzz, process
from rapidfuzz.distance import Levenshtein

import gramps
from common import ARBOLES, SourceError, comprobar_escritura
from notas import norm

IMAGENES = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".heic", ".gif", ".bmp", ".webp"}
DOCUMENTOS = IMAGENES | {".pdf"}
PARTICULAS = {"de", "del", "la", "las", "los", "y", "i", "e", "d", "da", "dels", "en", "na"}

# Palabra(s) inicial(es) -> tipo de acto. Se prueban en orden (las compuestas primero).
TIPOS = [
    (("expediente", "matrimonial"), "expediente_matrimonial"),
    (("expediente", "de", "matrimonio"), "expediente_matrimonial"),
    (("certificado", "de", "nacimiento"), "nacimiento"), (("certificado", "nacimiento"), "nacimiento"),
    (("certificado", "de", "defuncion"), "defuncion"), (("certificado", "defuncion"), "defuncion"),
    (("certificado", "de", "matrimonio"), "matrimonio"), (("certificado", "matrimonio"), "matrimonio"),
    (("partida", "de", "bautismo"), "bautismo"), (("partida", "bautismo"), "bautismo"),
    (("partida", "de", "defuncion"), "defuncion"), (("partida", "defuncion"), "defuncion"),
    (("partida", "de", "matrimonio"), "matrimonio"), (("partida", "matrimonio"), "matrimonio"),
    (("bautismo",), "bautismo"), (("bautismos",), "bautismo"), (("bautizo",), "bautismo"),
    (("bauutismo",), "bautismo"), (("nacimiento",), "nacimiento"),
    (("defuncion",), "defuncion"), (("entierro",), "defuncion"), (("obito",), "defuncion"),
    (("matrimonio",), "matrimonio"), (("matrimonios",), "matrimonio"), (("desposorio",), "matrimonio"),
    (("velacion",), "velacion"), (("velaciones",), "velacion"),
    (("confirmacion",), "confirmacion"), (("confirmaciones",), "confirmacion"),
    (("testamento",), "testamento"),
]
DE_FAMILIA = {"matrimonio", "velacion", "expediente_matrimonial"}
# Tipos de evento de Gramps que fechan cada acto (por orden de preferencia).
EVENTOS = {
    "bautismo": ["Baptism", "Christening", "Birth"], "nacimiento": ["Birth", "Baptism", "Christening"],
    "defuncion": ["Death", "Burial"], "confirmacion": ["Confirmation"], "testamento": ["Will", "Death", "Burial"],
    "matrimonio": ["Marriage"], "velacion": ["Marriage"], "expediente_matrimonial": ["Marriage"],
}

# Equivalencias de nombres de pila (castellano, valenciano, grafías antiguas) -> forma común.
_EQUIV_GRUPOS = [
    "jose joseph josep jusep jusepe josef joseh joseph", "josefa josepha jusepa josepa jusepha josefha",
    "juan joan johan joannes ioannes", "juana joana johana", "pedro pere pere petrus", "francisco francesc francesch frances franses",
    "francisca francesca", "vicente vicent visent vizent bicent vicens", "vicenta vicenta visenta vizenta",
    "isabel isabet ysabel elisabet ysabet", "jeronima hieronima geronima jeronyma", "jeronimo hieronimo geronimo",
    "ana anna agna anna", "lorenzo llorens llorenc lloren", "lorenza llorenca", "marcos march marc",
    "antonio antoni anthonio", "antonia anthonia", "tomas thomas", "tomasa thomasa", "miguel miquel michael",
    "jaime jaume", "andres andreu", "esteban esteve estevan estephan", "bartolome bartholome bertomeu bartomeu",
    "mateo mateu matheo", "joaquin joachin juachin joachim", "joaquina juachina joachina", "nicolas nicolau",
    "pascual pasqual", "bernardo bernat", "luis lluis", "catalina caterina cathalina chatalina",
    "margarita margalida", "magdalena madalena", "pablo pau", "jorge jordi", "rafael rafel", "gines genis",
    "cristobal christoval cristoval", "felipe phelipe", "teresa theresa", "inés ines agnes", "ignacio ygnacio",
    "maria marya", "ursula ursola", "gaspar gaspar", "melchor melchior", "baltasar baltazar", "domingo domenech",
    "dionisio dionis", "salvador salbador", "sebastian sebastia", "agustin agosti", "juliana juliana",
    "alejandro alessandro alexandro alexandre alexander alexandrus", "martin marti",
    "cristobal christoval cristoval cristofol christofol",
    # formas latinas e italianas (partidas en latín; inmigrantes)
    "juan giovanni ioannis joannis", "jose giuseppe josephus iosephus", "antonio antonius", "pablo paulus paolo",
    "lorenzo laurentius lorenzo", "magdalena maddalena", "francisco franciscus francesco", "pedro pietro",
    "bautista baptista battista bauptista baptiste", "bernardino bernardinus", "margarita margherita",
]
EQUIV = {}
for _g in _EQUIV_GRUPOS:
    _ws = _g.split()
    for _w in _ws:
        EQUIV[norm(_w)] = norm(_ws[0])


def clave(tok: str) -> str:
    """Clave fonética aproximada de una palabra (grafías antiguas, seseo, b/v, x/j, y/i…)."""
    # La ç antes de normalizar: norm() quita diacríticos y la dejaría en «c» (Gonçalez -> gonkales).
    t = re.sub(r"[^a-zñç]", "", norm(str(tok).replace("ç", "z").replace("Ç", "Z")))
    t = EQUIV.get(t, EQUIV.get(re.sub(r"(.)\1+", r"\1", t), t))  # Joanna, Isabell
    t = t.replace("ç", "s").replace("ñ", "n").replace("ph", "f").replace("th", "t")
    t = re.sub(r"^x|(?<=[aeiou])x(?=[aeiou])", "j", t)
    t = re.sub(r"ch(?=[^aeiou]|$)", "k", t)  # Christoval, Michael
    t = t.replace("ch", "#").replace("h", "").replace("#", "ch")
    t = t.replace("y", "i").replace("v", "b").replace("z", "s").replace("qu", "k")
    t = re.sub(r"c(?=[ei])", "s", t)
    t = re.sub(r"g(?=[ei])", "j", t)
    t = re.sub(r"c(?=[aou]|$|[^aeioush])", "k", t)
    t = re.sub(r"(.)\1+", r"\1", t)
    return t


def claves(texto: str) -> list[str]:
    return [c for c in (clave(w) for w in re.split(r"[\s\-_,.;]+", texto or "")) if c and c not in PARTICULAS]


# ------------------------------------------------------------------ nombres de archivo
_ANO = re.compile(r"^(1[4-9]\d\d|20[0-3]\d)$")
_FECHA = re.compile(r"^(\d{1,2})-(\d{1,2})-(1[4-9]\d\d|20[0-3]\d)$")


def parsear(stem: str) -> dict | None:
    """'BAUTISMO ANA MARIA FICTICIA INVENTADA 1730 1' -> tipo, nombres, año, parte, banderas."""
    obs = re.findall(r"\(([^)]*)\)", stem)
    limpio = re.sub(r"\([^)]*\)", " ", stem)
    palabras = [w for w in re.split(r"\s+", limpio.strip()) if w]
    n = [norm(w).strip(",.") for w in palabras]
    banderas = []
    i = 0
    while i < len(n) and n[i] in ("posible", "posibles", "indice", "index"):
        banderas.append("posible" if n[i].startswith("posible") else "indice")
        i += 1
    tipo = None
    for pref, t in TIPOS:
        if tuple(n[i:i + len(pref)]) == pref:
            tipo, i = t, i + len(pref)
            break
    if tipo is None:
        return None
    # año (último token con forma de año o fecha) y parte (número pequeño detrás)
    ano = fecha = parte = None
    j = len(n) - 1
    if j > i and re.fullmatch(r"\d{1,2}", n[j]) and (_ANO.match(n[j - 1]) or _FECHA.match(n[j - 1])):
        parte, j = int(n[j]), j - 1
    m = _FECHA.match(n[j]) if j >= i else None
    if m:
        ano, fecha = int(m.group(3)), f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    elif j >= i and _ANO.match(n[j]):
        ano = int(n[j])
    else:
        j += 1  # sin año
    nombres = " ".join(palabras[i:j]).strip(" ,-")
    if not nombres:
        return None
    r = {"tipo": tipo, "nombres": nombres, "ano": ano}
    if fecha:
        r["fecha"] = fecha
    if parte:
        r["parte"] = parte
    if banderas:
        r["banderas"] = banderas
    if obs:
        r["observacion"] = "; ".join(obs)
    return r


def parsear_transcripcion(stem: str) -> dict | None:
    """'TRANSCRIPCION ACTA NACIMIENTO ANA FICTICIA INVENTADA' o 'NOMBRE, TRANSCRIPCIÓN ACTA…'."""
    s = norm(stem)
    if "transcrip" not in s:
        return None
    s = re.sub(r"transcripcion(es)?|transcrito|transcrita|\bacta\b|\bcertificado\b|\bliteral\b|\bpartida\b|"
               r"\bde\b|\bdel\b|\btestamento\b|\bdote\b", " ", s)
    tipo = None
    for pal, t in (("nacimiento", "nacimiento"), ("bautismo", "bautismo"), ("defuncion", "defuncion"),
                   ("matrimonio", "matrimonio")):
        if pal in s:
            tipo = t
            s = s.replace(pal, " ")
    nombres = re.sub(r"[\s,.\-]+", " ", s).strip()
    if len(nombres.split()) < 2:
        return None
    return {"tipo": tipo or "transcripcion", "nombres": nombres, "ano": None, "transcripcion": True}


# ------------------------------------------------------------------ índice de personas
class Arbol:
    """Índices sobre la importación de Gramps para emparejar nombres de archivo."""

    def __init__(self, datos: dict):
        self.d = datos
        self.per = {}
        self.por_apellido = collections.defaultdict(set)
        for pid, p in datos["personas"].items():
            formas = []
            for nm in p["nombres"]:
                dado, ap = claves(nm["nombre"]), claves(nm["apellidos"])
                if dado or ap:
                    formas.append((dado, ap))
                for a in ap:
                    self.por_apellido[a].add(pid)
            self.per[pid] = formas
        self.claves_apellido = list(self.por_apellido)
        self.parejas = collections.defaultdict(list)  # (padre, madre) -> familias
        for fid, f in datos["familias"].items():
            self.parejas[(f.get("padre"), f.get("madre"))].append(fid)

    # años de los eventos del tipo pedido
    def anos(self, pid: str, tipos: list[str]) -> list[tuple[str, int | None, str]]:
        p = self.d["personas"][pid]
        res = []
        for t in tipos:
            for e in gramps.eventos_de(self.d, p, {t}):
                res.append((e["id"], (e.get("fecha") or {}).get("ano"), t))
        return res

    def anos_familia(self, fid: str) -> list[tuple[str, int | None]]:
        f = self.d["familias"][fid]
        res = []
        for er in f.get("eventos", []):
            e = self.d["eventos"].get(er["evento"]) or {}
            if e.get("tipo") == "Marriage":
                res.append((e["id"], (e.get("fecha") or {}).get("ano")))
        return res

    def nacimiento(self, pid: str) -> int | None:
        for _, a, _ in self.anos(pid, ["Baptism", "Birth", "Christening"]):
            if a:
                return a
        return None

    def candidatos(self, toks: list[str]) -> set[str]:
        res = set()
        for t in toks:
            if len(t) < 3:
                continue
            if t in self.por_apellido:
                res |= self.por_apellido[t]
            else:
                for k, punt, _ in process.extract(t, self.claves_apellido, scorer=fuzz.ratio, limit=3,
                                                  score_cutoff=86):
                    res |= self.por_apellido[k]
                # una letra de diferencia, como en _parecida (Vidar/Vidal da ratio 80 y en una calibración se
                # perdía así una boda)
                if len(t) >= 5:
                    for k, _, _ in process.extract(t, self.claves_apellido, scorer=Levenshtein.distance, limit=5,
                                                   score_cutoff=1):
                        if len(k) >= 5:
                            res |= self.por_apellido[k]
        return res


def _genero(a: str, b: str) -> bool:
    """Rafael/Rafaela, Antonio/Antonia, Ginés/Ginesa: mismo nombre en masculino y femenino."""
    return (a[:-1] == b[:-1] and {a[-1], b[-1]} == {"a", "o"}) or a + "a" == b or b + "a" == a


def _parecida(a: str, b: str, de_pila: bool) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) < 5 or (de_pila and _genero(a, b)):
        return False
    return Levenshtein.distance(a, b) <= 1 or (min(len(a), len(b)) >= 7 and fuzz.ratio(a, b) >= 84)


def _mejor(tok: str, toks: list[str], de_pila: bool = False) -> tuple[bool, int]:
    """¿Aparece `tok` entre `toks`? Igual, o con una letra de diferencia (dos si la palabra es larga);
    en nombres de pila nunca se cruzan masculino y femenino."""
    idx = next((i for i, t in enumerate(toks) if t == tok), -1)
    if idx < 0:
        idx = next((i for i, t in enumerate(toks) if _parecida(tok, t, de_pila)), -1)
    return idx >= 0, idx


def puntuar_nombre(toks: list[str], dado: list[str], ap: list[str]) -> dict:
    """Cuánto encaja la persona (nombre de pila `dado`, apellidos `ap`) con las palabras del archivo."""
    usados = set()
    ap_ok, primer_ap = 0, False
    for k, a in enumerate(ap):
        # cada palabra del archivo cuenta una sola vez («Perez Perez» necesita dos «Perez» en el archivo)
        libres = [t if j not in usados else "\0" for j, t in enumerate(toks)]
        ok, i = _mejor(a, libres)
        if ok:
            ap_ok += 1
            usados.add(i)
            primer_ap = primer_ap or k == 0
    resto = [t for i, t in enumerate(toks) if i not in usados]
    dado_ok, primero = 0, False
    for k, g in enumerate(dado):
        ok, _ = _mejor(g, resto, de_pila=True)
        if ok:
            dado_ok += 1
            primero = primero or k == 0
    s_ap = ap_ok / len(ap) if ap else 0.0
    s_dado = dado_ok / len(dado) if dado else 0.0
    # palabras del archivo que no se explican (otro nombre de pila u otro apellido)
    sobran = max(0, len(toks) - ap_ok - dado_ok)
    return {"apellidos": round(s_ap, 2), "nombre": round(s_dado, 2), "primer_nombre": primero, "primer_apellido": primer_ap,
            "dado_n": dado_ok,
            "ap_n": ap_ok, "ap_total": len(ap), "sobran": sobran,
            "puntos": round(0.5 * s_ap + 0.4 * s_dado + (0.1 if primero else 0.0), 3)}


def _ano_puntos(ano_archivo, anos_gramps) -> tuple[float, int | None, str | None]:
    """Mejor coincidencia de año: (puntos, diferencia, id del evento)."""
    if ano_archivo is None:
        return 0.3, None, (anos_gramps[0][0] if anos_gramps else None)
    best = (0.0, None, None)
    for item in anos_gramps:
        eid, a = item[0], item[1]
        if a is None:
            cand = (0.3, None, eid)
        else:
            dif = abs(a - ano_archivo)
            cand = ((1.0 if dif == 0 else 0.8 if dif == 1 else 0.4 if dif <= 3 else 0.0), dif, eid)
        if cand[0] > best[0] or (best[2] is None and cand[2]):
            best = cand
    return best


def emparejar_persona(arb: Arbol, info: dict) -> dict:
    toks = claves(info["nombres"])
    tipos = EVENTOS.get(info["tipo"], [])
    cands = []
    for pid in arb.candidatos(toks):
        mejor = None
        for dado, ap in arb.per[pid]:
            s = puntuar_nombre(toks, dado, ap)
            if mejor is None or s["puntos"] > mejor["puntos"]:
                mejor = s
        if not mejor or mejor["ap_n"] == 0:
            continue
        pts_ano, dif, eid = _ano_puntos(info.get("ano"), arb.anos(pid, tipos) if tipos else [])
        contrastado = dif is not None and dif <= 1
        if info.get("ano") and not tipos:
            nac = arb.nacimiento(pid)
            pts_ano = 0.3 if nac and nac <= info["ano"] <= nac + 100 else 0.0
        total = round(0.75 * mejor["puntos"] + 0.25 * pts_ano, 3)
        estricto = (contrastado and mejor["apellidos"] == 1.0 and mejor["ap_total"] >= 1 and mejor["primer_nombre"]
                    and mejor["nombre"] >= 0.5)
        cands.append({"id": pid, "nombre": gramps.nombre(arb.d["personas"][pid]), "evento": eid, "total": total,
                      "dif_ano": dif, "estricto": estricto, "p_apellidos": mejor["apellidos"],
                      "p_nombre": mejor["nombre"], "sobran": mejor["sobran"]})
    return _decidir(cands, info)


def emparejar_familia(arb: Arbol, info: dict) -> dict:
    palabras = info["nombres"].split()
    if palabras and norm(palabras[0]) == "entre":
        palabras = palabras[1:]
    cortes = [i for i, w in enumerate(palabras) if norm(w) in ("y", "e", "i", "con") and 0 < i < len(palabras) - 1]
    cands = {}
    sueltos = {}
    for c in cortes:
        h, m = claves(" ".join(palabras[:c])), claves(" ".join(palabras[c + 1:]))
        if not h or not m:
            continue
        def lado(toks):
            res = {}
            for pid in arb.candidatos(toks):
                best = max((puntuar_nombre(toks, dado, ap) for dado, ap in arb.per[pid]), key=lambda s: s["puntos"],
                           default=None)
                # en los matrimonios se nombra a cada cónyuge con uno de sus nombres (María Antonia -> Antonia)
                if best and best["primer_apellido"] and best["dado_n"]:
                    res[pid] = best
            return res
        hs, ms = lado(h), lado(m)
        for nombre_lado, xs in (("primero", hs), ("segundo", ms)):
            for pid, sc in xs.items():
                if pid not in sueltos or sueltos[pid]["total"] < sc["puntos"]:
                    sueltos[pid] = {"id": pid, "nombre": gramps.nombre(arb.d["personas"][pid]), "lado": nombre_lado,
                                    "total": sc["puntos"], "familias": arb.d["personas"][pid]["familias_propias"]}
        for (padre, madre), fids in arb.parejas.items():
            for a, b in ((padre, madre), (madre, padre)):  # el archivo puede nombrar antes a la mujer
                if a in hs and b in ms:
                    for fid in fids:
                        pts_ano, dif, eid = _ano_puntos(info.get("ano"), arb.anos_familia(fid))
                        # en un matrimonio basta un nombre de pila por cónyuge: no se penaliza no citar los demás
                        def pts(x):
                            return 0.6 * x["primer_apellido"] + 0.2 * x["apellidos"] + 0.2 * (x["dado_n"] > 0)
                        nombre_pts = (pts(hs[a]) + pts(ms[b])) / 2
                        total = round(0.75 * nombre_pts + 0.25 * pts_ano, 3)
                        h_, m_ = hs[a], ms[b]
                        basico = h_["primer_apellido"] and m_["primer_apellido"]  # primer nombre ya exigido
                        completo = (basico and h_["apellidos"] == 1.0 and m_["apellidos"] >= 0.5
                                    and h_["nombre"] >= 0.5 and m_["nombre"] >= 0.5)
                        f = arb.d["familias"][fid]
                        cand = {"id": fid, "nombre": " y ".join(gramps.nombre(arb.d["personas"].get(x))
                                                                 for x in (f.get("padre"), f.get("madre")) if x),
                                "evento": eid, "total": total, "dif_ano": dif,
                                "personas": [x for x in (f.get("padre"), f.get("madre")) if x],
                                # nombre y primer apellido de los dos + año del matrimonio (±1); sin año
                                # que contrastar, hacen falta los nombres completos
                                "estricto": basico and dif is not None and dif <= 1 or completo and dif is None,
                                "p_apellidos": round((h_["apellidos"] + m_["apellidos"]) / 2, 2),
                                "p_nombre": round((h_["nombre"] + m_["nombre"]) / 2, 2),
                                "sin_ano_en_gramps": dif is None}
                        if fid not in cands or cands[fid]["total"] < total:
                            cands[fid] = cand
    r = _decidir(list(cands.values()), info)
    if not cands and sueltos:
        # ninguna familia de Gramps une a los dos: se dice qué cónyuge sí aparece (¿falta la familia en Gramps?)
        r["conyuges_en_gramps"] = sorted(sueltos.values(), key=lambda x: -x["total"])[:4]
        if {x["lado"] for x in sueltos.values()} == {"primero", "segundo"}:
            r["aviso"] = "los dos cónyuges tienen candidatos en Gramps, pero ninguna familia los une"
    return r


def clave_nombre(x: dict) -> tuple:
    """Para desempatar homónimos: más nombres de pila casados y menos palabras del archivo sin explicar."""
    return (x["p_nombre"], -(x.get("sobran") or 0))


def _decidir(cands: list[dict], info: dict) -> dict:
    cands.sort(key=lambda c: (-c["estricto"], -c["total"]))
    estrictos = [c for c in cands if c["estricto"]]
    top = [{k: v for k, v in c.items() if k not in ("estricto", "sin_ano_en_gramps")} for c in cands[:3] if c["total"] >= 0.45]
    dudoso = "posible" in info.get("banderas", []) or info.get("transcripcion")
    aviso_homonimo = None
    if len(estrictos) > 1:
        # Un candidato domina si casa más nombres de pila (o explica más palabras del archivo) y no está más
        # lejos en el año (hermanos "Juan Pedro" 1701 y "Juan José" 1702; "Pedro José Soler" frente a
        # "José Solera"). Con los mismos nombres no se elige: puede ser un duplicado en Gramps.
        estrictos.sort(key=lambda x: (clave_nombre(x), -(x.get("dif_ano") or 0)), reverse=True)
        a = estrictos[0]
        domina = all(clave_nombre(a) > clave_nombre(x) and (a.get("dif_ano") or 0) <= (x.get("dif_ano") or 0)
                     for x in estrictos[1:])
        if domina:
            aviso_homonimo = "otro candidato con nombre parecido: " + ", ".join(f"{x['id']} {x['nombre']}" for x in estrictos[1:3])
            estrictos = [a]
    if len(estrictos) == 1 and not dudoso:
        c = estrictos[0]
        r = {"estado": "automatico", "destino": {k: c[k] for k in ("id", "nombre", "evento") if c.get(k)}}
        if c.get("personas"):
            r["destino"]["personas"] = c["personas"]
        if c.get("sin_ano_en_gramps"):
            r["aviso"] = "año no contrastado (falta en Gramps o en el nombre del archivo); pareja única por nombres"
        if aviso_homonimo:
            r["aviso"] = (r.get("aviso", "") + "; " if r.get("aviso") else "") + aviso_homonimo
        return r
    if top and top[0]["total"] >= 0.55:
        motivo = ("el propio archivo dice POSIBLE" if "posible" in info.get("banderas", []) else
                  "transcripción: sin año para contrastar" if info.get("transcripcion") else
                  ("dos o más personas de Gramps encajan igual (¿duplicado en Gramps?)"
                   if clave_nombre(estrictos[0]) == clave_nombre(estrictos[1]) and estrictos[0].get("dif_ano") == estrictos[1].get("dif_ano")
                   else "varios candidatos cumplen") if len(estrictos) > 1 else
                  "año no contrastado o coincidencia parcial")
        return {"estado": "sugerencia", "motivo": motivo, "candidatos": top}
    return {"estado": "sin_emparejar", **({"mas_parecidos": top} if top else {})}


# ------------------------------------------------------------------ recorrido
def _clase(rel: str) -> str:
    raiz = rel.split(os.sep)[0].lower()
    n = norm(rel)
    if "to do" in n or "por anadir" in n or "corroborar" in n or "por revisar" in n or "dudas" in n:
        return "pendiente"
    if raiz.startswith("certificados"):
        return "certificados"
    return "documentos"


def recorrer(raiz: str, excluir: list[str]) -> list[dict]:
    excl = {norm(e) for e in excluir}
    res = []
    for dp, dn, fn in os.walk(raiz):
        rel = os.path.relpath(dp, raiz)
        rel = "" if rel == "." else rel
        if rel and norm(rel.split(os.sep)[0]) in excl:
            dn[:] = []
            continue
        dn.sort()
        for f in sorted(fn):
            if f.lower() in ("desktop.ini", "thumbs.db") or f.startswith("~$"):
                continue
            st = os.stat(os.path.join(dp, f))
            res.append({"ruta": os.path.join(rel, f) if rel else f, "carpeta": rel, "archivo": f,
                        "ext": os.path.splitext(f)[1].lower(), "bytes": st.st_size,
                        "modificado": dt.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")})
    return res


def _confirmaciones_path(arbol: str) -> Path:
    return ARBOLES / arbol / "medios-confirmaciones.local.yaml"


def confirmaciones(arbol: str) -> dict:
    p = _confirmaciones_path(arbol)
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("confirmaciones", {}) if p.exists() else {}


def indexar(arbol: str, cfg: dict, datos: dict, previo: dict | None) -> dict:
    raiz = cfg.get("documentos")
    if not raiz:
        raise SourceError(f"El árbol '{arbol}' no tiene carpeta de documentos en su config.local.yaml.")
    if not os.path.isdir(raiz):
        raise SourceError(f"No existe la carpeta de documentos {raiz}.")
    arb = Arbol(datos)
    conf = confirmaciones(arbol)
    en_gramps = collections.defaultdict(list)
    for m in datos["medios"].values():
        if m.get("ruta"):
            en_gramps[norm(os.path.basename(m["ruta"].replace("\\", "/")))].append(m["id"])
    archivos = recorrer(raiz, cfg.get("documentos_excluir") or [])
    for a in archivos:
        stem = os.path.splitext(a["archivo"])[0]
        a["clase"] = _clase(a["ruta"])
        info = parsear(stem) if a["ext"] in DOCUMENTOS else (
            parsear_transcripcion(stem) if a["ext"] in (".txt", ".docx") else None)
        if info is None:
            a["estado"] = "sin_patron" if a["ext"] in DOCUMENTOS else "otro"
            a["genero"] = ("transcripcion" if "transcrip" in norm(stem) else
                           {".txt": "nota", ".docx": "nota", ".xlsx": "hoja", ".csv": "hoja"}.get(a["ext"], "otro")
                           if a["ext"] not in DOCUMENTOS else "documento")
        else:
            a.update({"acto": info})
            res = (emparejar_familia if info["tipo"] in DE_FAMILIA else emparejar_persona)(arb, info)
            a.update(res)
            if a["ext"] not in DOCUMENTOS:
                a["genero"] = "transcripcion"
        c = conf.get(a["ruta"])
        if c is not None:
            if c in ("no", "ninguno", None, ""):
                a["estado_automatico"] = a.get("estado")
                a["estado"] = "rechazado"
                a.pop("destino", None)
            else:
                cid = str(c).upper()
                objeto = datos["personas"].get(cid) or datos["familias"].get(cid)
                if objeto:
                    a["estado_automatico"] = a.get("estado")
                    a["estado"] = "confirmado"
                    if cid.startswith("F"):
                        a["destino"] = {"id": cid, "personas": [x for x in (objeto.get("padre"), objeto.get("madre")) if x]}
                    else:
                        a["destino"] = {"id": cid, "nombre": gramps.nombre(objeto)}
        if norm(a["archivo"]) in en_gramps:
            a["objeto_gramps"] = en_gramps[norm(a["archivo"])]
    indice = {"meta": {"arbol": arbol, "raiz": raiz, "excluidas": cfg.get("documentos_excluir") or [],
                       "indexado": dt.datetime.now().isoformat(timespec="seconds"),
                       "importacion": datos["meta"].get("importado")},
              "archivos": archivos}
    indice["resumen"] = resumen(indice, previo)
    return indice


def destinos_persona(indice: dict, datos: dict, pid: str) -> dict:
    """Documentos enlazados (automático/confirmado) y sugeridos para una persona y sus familias."""
    fams = set(datos["personas"][pid]["familias_propias"])
    enl, sug = [], []
    for a in indice["archivos"]:
        d = a.get("destino") or {}
        if a.get("estado") in ("automatico", "confirmado") and (d.get("id") == pid or d.get("id") in fams):
            enl.append({"ruta": a["ruta"], "acto": (a.get("acto") or {}).get("tipo"), "ano": (a.get("acto") or {}).get("ano"),
                        "estado": a["estado"], **({"evento": d["evento"]} if d.get("evento") else {}),
                        **({"aviso": a["aviso"]} if a.get("aviso") else {})})
        elif a.get("estado") == "sugerencia" and any(c["id"] == pid or c["id"] in fams for c in a.get("candidatos", [])):
            sug.append({"ruta": a["ruta"], "motivo": a.get("motivo"),
                        "candidatos": [f"{c['id']} {c['nombre']} ({c['total']})" for c in a["candidatos"]]})
    return {"enlazados": enl, "sugeridos": sug}


def resumen(indice: dict, previo: dict | None) -> dict:
    A = indice["archivos"]
    est = collections.Counter(a["estado"] for a in A)
    actos = [a for a in A if "acto" in a and a["ext"] in DOCUMENTOS]
    est_actos = collections.Counter(a["estado"] for a in actos)
    enlazados = est_actos["automatico"] + est_actos["confirmado"]
    por_clase = collections.defaultdict(collections.Counter)
    for a in actos:
        por_clase[a["clase"]][a["estado"]] += 1
    tipos = collections.Counter(a["acto"]["tipo"] for a in actos)
    sin_patron = collections.Counter(a["carpeta"] for a in A if a["estado"] == "sin_patron")
    sin_emp = collections.Counter(a["carpeta"] for a in actos if a["estado"] == "sin_emparejar")
    personas = {a["destino"]["id"] for a in actos if a["estado"] in ("automatico", "confirmado")}
    r = {
        "archivos": len(A), "por_estado": dict(est.most_common()),
        "partidas_reconocidas": len(actos), "por_tipo_de_acto": dict(tipos.most_common()),
        "partidas_por_estado": dict(est_actos.most_common()),
        "porcentaje_enlazadas": round(100 * enlazados / len(actos), 1) if actos else None,
        "porcentaje_enlazadas_o_sugeridas": round(100 * (enlazados + est_actos["sugerencia"]) / len(actos), 1) if actos else None,
        "por_clase_de_carpeta": {k: dict(v) for k, v in por_clase.items()},
        "personas_o_familias_con_documento": len(personas),
        "carpetas_sin_patron": dict(sin_patron.most_common(15)),
        "carpetas_con_mas_sin_emparejar": dict(sin_emp.most_common(10)),
        "con_objeto_en_gramps": sum(1 for a in A if a.get("objeto_gramps")),
    }
    if previo:
        antes = {a["ruta"]: a for a in previo.get("archivos", [])}
        ahora = {a["ruta"]: a for a in A}
        cambios = [r_ for r_ in set(antes) & set(ahora) if antes[r_].get("estado") != ahora[r_].get("estado")]
        r["diferencias_con_el_indice_anterior"] = {
            "nuevos": len(set(ahora) - set(antes)), "desaparecidos": len(set(antes) - set(ahora)),
            "cambian_de_estado": len(cambios), "indice_anterior": previo.get("meta", {}).get("indexado")}
    return r


def informe_md(indice: dict, maximo: int = 400) -> str:
    """Documento local de revisión: sugerencias y sin emparejar, por carpeta."""
    A = indice["archivos"]
    L = [f"# Índice de documentos — árbol '{indice['meta']['arbol']}'", "",
         f"Indexado {indice['meta']['indexado']}. Documento LOCAL (.cache): contiene nombres de personas vivas.", "",
         "Para confirmar una sugerencia: `gr.py medios <árbol> --confirmar \"<ruta>\" I0123` (o F0012 para un "
         "matrimonio); para descartarla: `--confirmar \"<ruta>\" no`. Se guarda en "
         "`arboles/<árbol>/medios-confirmaciones.local.yaml` (no se sube).", ""]
    for estado, titulo in (("sugerencia", "Sugerencias (no enlazadas)"), ("sin_emparejar", "Partidas sin emparejar")):
        xs = [a for a in A if a["estado"] == estado and "acto" in a]
        L += [f"## {titulo} ({len(xs)})", ""]
        por = collections.defaultdict(list)
        for a in xs:
            por[a["carpeta"]].append(a)
        n = 0
        for carpeta in sorted(por):
            L.append(f"### {carpeta or '(raíz)'} ({len(por[carpeta])})")
            for a in por[carpeta]:
                n += 1
                if n > maximo:
                    break
                c = "; ".join(f"{x['id']} {x['nombre']} ({x['total']}, Δaño {x.get('dif_ano')})"
                              for x in (a.get("candidatos") or a.get("mas_parecidos") or []))
                L.append(f"- `{a['archivo']}`" + (f" — {a.get('motivo')}" if a.get("motivo") else "") + (f": {c}" if c else ""))
            L.append("")
    return "\n".join(L)


def guardar_confirmacion(arbol: str, ruta: str, valor: str) -> Path:
    p = _confirmaciones_path(arbol)
    conf = confirmaciones(arbol)
    conf[ruta] = "no" if norm(valor) in ("no", "ninguno") else valor.upper()
    comprobar_escritura(p).write_text(
        "# Confirmaciones del usuario sobre el índice de documentos (ruta relativa -> ID de Gramps o 'no').\n"
        "# NO se sube: las rutas contienen nombres de personas, también vivas.\n"
        + yaml.safe_dump({"confirmaciones": dict(sorted(conf.items()))}, allow_unicode=True), encoding="utf-8")
    return p
