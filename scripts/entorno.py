"""Entorno de una familia: padrinos y testigos de sus actos, quién de ellos tiene rango, si eso es normal en el árbol
para el mismo lugar y época, y otras cosas que llaman la atención (cambio de parroquia, hueco entre la boda y el primer hijo).

Sirve para decidir DÓNDE BUSCAR (references/testigos.md §2): no prueba parentescos. Sale de lo que el usuario anotó en
Gramps, sin releer las partidas. Solo personas publicables y actos de hace más de 100 años.
"""
from __future__ import annotations

import collections
import datetime as dt
import math
import re
from pathlib import Path

import yaml

import arbol as A
from common import SourceError, comprobar_escritura, ocultar_rutas, project_dir
from notas import norm

ESTADOS_PISTA = ("pendiente", "explicada", "investigada", "aparcada")
VENTANA = 30          # años a cada lado para comparar con otras familias del mismo lugar
MIN_ACTOS_BASE = 10   # con menos actos ajenos no se compara
# Tratamientos que cuentan solo al principio del nombre («Caballero» o «Marqués» también son apellidos).
_TITULO = re.compile(r"^(don|dn|dona|dna|d|noble|magnifich|magnifico|micer|misser)\b\.?\s")
# Cargos y condiciones, en la nota del testigo. Nobleza y gobierno, alto clero, Inquisición.
_RANGO = re.compile(r"\b(caballer[oa]s?|cavallers?|ciutad[aà](ns)?|ciudadan[oa]s?|generos[oa]?|nobles?|magnifi(ch|c|co|ca)|"
                    r"hidalg[oa]s?|donc?ell? militar|militar|marques(a)?|conde(sa)?|vizconde(sa)?|baron(esa)?|senyora? de|"
                    r"senora? de|virrey|gobernador|governador|alcaide|bayle|baile|batle|justicia|jurad[oa]|jurat|"
                    r"regidor|alcalde|capitan|capita|alferez|procurador patrimonial|"
                    r"canonigo|canonge|chantre|arcediano|dean|sacriste|maestrescuela|obispo|bisbe|prior|abad|"
                    r"inquisici[oó]n?|inquisicio|santo oficio|sant ofici|familiar|protonotari[o]?)\b")
# El cargo es del marido o del padre, o «su…»: sigue diciendo el medio social, así que no se excluye.
# Y lo que no es rango aunque lo parezca: apellidos («mujer de Fulano Abad»).
_NO_RANGO = re.compile(r"nuestra senora|nostra senyora|alcalde de barrio|"
                       r"\b(de|y) \w+ (abad|prior|marques|conde|baron|caballero|cavaller|noble|capitan|alcalde)\b(?! de)")


def _limpio(s: str) -> str:
    return re.sub(r"\s+", " ", norm(s)).strip()


def clave_nombre(s: str) -> str:
    """Nombre sin tratamiento, para reconocer a la misma persona en otro acto."""
    t = re.sub(r"[^\w\s]", " ", _limpio(s))
    while (n := _TITULO.sub("", t + " ").strip()) != t:
        t = n
    return re.sub(r"\s+", " ", t)


def rango(nombre: str, nota: str) -> str | None:
    n, t = _limpio(nombre), _NO_RANGO.sub(" ", _limpio(nota))
    m = _RANGO.search(t)
    if m:
        return nota.strip().split("\n")[0][:80]
    m = _TITULO.match(n + " ")
    return m.group(1).capitalize() if m else None


def _ano(e) -> int | None:
    f = e.get("fecha") or {}
    return f.get("ano") or f.get("ano_min")


def _parroquia(datos, e) -> str | None:
    """Parroquia del acto, según la fuente citada (autor de la fuente o lo que sigue al guion del título)."""
    for c in e.get("citas") or []:
        f = datos["fuentes"].get((datos["citas"].get(c) or {}).get("fuente")) or {}
        if f.get("autor"):
            return f["autor"]
    return None


def _publicable(datos, pid) -> bool:
    return bool(pid) and (datos["personas"].get(pid) or {}).get("privacidad", {}).get("publicable", False)


def actos_de_familia(datos: dict, fid: str) -> list[dict]:
    """Boda de la pareja y actos de sus hijos (bautismo, o lo que lleve testigos), sin repetir evento."""
    f, vistos, actos = datos["familias"][fid], set(), []
    tope = dt.date.today().year - 100

    def anade(eid, quien):
        e = datos["eventos"].get(eid)
        if not e or eid in vistos or not _ano(e) or _ano(e) > tope:
            return
        vistos.add(eid)
        if e.get("tipo") not in ("Marriage", "Baptism", "Christening") and not e.get("testigos"):
            return
        ts = []
        for t in e.get("testigos") or []:
            nota = "; ".join((datos["notas"].get(n) or {}).get("texto", "") for n in t["notas"])
            ts.append({"nombre": t["nombre"] or "", "nota": nota, "rango": rango(t["nombre"] or "", nota)})
        actos.append({"evento": eid, "familia": fid, "tipo": e["tipo"], "de": quien, "ano": _ano(e),
                      "fecha": A._fecha(e), "lugar": A._lugar(datos, e.get("lugar")),
                      "parroquia": _parroquia(datos, e), "testigos": ts})

    for er in f.get("eventos", []):
        e = datos["eventos"].get(er["evento"]) or {}
        if e.get("tipo") == "Marriage":
            anade(er["evento"], "boda")
    for h in f.get("hijos", []):
        if _publicable(datos, h["id"]):
            for er in datos["personas"][h["id"]]["eventos"]:
                if er["rol"] == "Primary":
                    anade(er["evento"], h["id"])
    return sorted(actos, key=lambda a: str(a["fecha"]))


def todos_los_actos(datos: dict) -> dict[str, list[dict]]:
    return {fid: ac for fid, f in datos["familias"].items()
            if all(_publicable(datos, f[k]) for k in ("padre", "madre") if f.get(k))
            and (ac := actos_de_familia(datos, fid))}


def _contagiar_rango(actos: dict[str, list[dict]]) -> None:
    """Quien lleva rango en un acto lo lleva en otro del mismo lugar, a menos de 25 años, donde no se anotó."""
    con = collections.defaultdict(list)
    for ac in actos.values():
        for a in ac:
            for t in a["testigos"]:
                if t["rango"]:
                    con[(clave_nombre(t["nombre"]), a["lugar"])].append((a["ano"], t["rango"]))
    for ac in actos.values():
        for a in ac:
            for t in a["testigos"]:
                k = clave_nombre(t["nombre"])
                if not t["rango"] and " " in k:
                    for ano, r in con.get((k, a["lugar"]), []):
                        if abs(ano - a["ano"]) <= 25:
                            t["rango"] = f"{r} (en otro acto de {ano})"
                            break


def _p_cola(k: int, n: int, K: int, N: int) -> float:
    """Probabilidad de ver k o más actos con rango entre n, si K de N lo tienen (hipergeométrica)."""
    return sum(math.comb(K, i) * math.comb(N - K, n - i) for i in range(k, min(n, K) + 1)) / math.comb(N, n)


def analizar(datos: dict, fid: str, actos: dict[str, list[dict]] | None = None) -> dict:
    if fid not in datos["familias"]:
        raise SourceError(f"No existe la familia {fid}.")
    if actos is None:
        actos = todos_los_actos(datos)
        _contagiar_rango(actos)
    f = datos["familias"][fid]
    mios = actos.get(fid, [])
    r = {"familia": fid, "pareja": [A._resumen_vital(datos, f[k]) for k in ("padre", "madre") if f.get(k)],
         "actos": len(mios)}
    con_t = [a for a in mios if a["testigos"]]
    llama = []
    if con_t:
        lugar = collections.Counter(a["lugar"] for a in con_t).most_common(1)[0][0]
        anos = sorted(a["ano"] for a in con_t)
        medio = anos[len(anos) // 2]
        base = [a for g, ac in actos.items() if g != fid for a in ac
                if a["testigos"] and a["lugar"] == lugar and abs(a["ano"] - medio) <= VENTANA]
        noble = lambda a: any(t["rango"] for t in a["testigos"])
        n, k, N, K = len(con_t), sum(map(noble, con_t)), len(base), sum(map(noble, base))
        notables = {clave_nombre(t["nombre"]) for a in con_t for t in a["testigos"] if t["rango"]}
        r["rango"] = {"actos_con_testigos": n, "con_persona_de_rango": k, "personas_distintas": len(notables), "comparacion":
                      f"{K} de {N} actos de otras familias en {lugar}, {medio - VENTANA}-{medio + VENTANA}"}
        if N >= MIN_ACTOS_BASE and k >= 2 and len(notables) == 1:
            r["rango"]["aviso"] = f"es siempre la misma persona ({next(iter(notables))}): mira quién era, pero no es un patrón"
        elif N >= MIN_ACTOS_BASE and k >= 2:
            p = _p_cola(k, n, k + K, n + N)
            r["rango"]["probabilidad_por_azar"] = round(p, 4)
            if p <= 0.05 and k / n >= 2 * K / N:
                r["rango"]["fuera_de_lo_normal"] = True
                llama.append({"tipo": "rango", "que": f"{k} de {n} actos con padrinos o testigos de rango; en otras familias, "
                              f"{K} de {N}. ¿De qué condición era la familia, y qué papeles deja? (registros-espana.md §6.1)"})
        elif k:
            r["rango"]["aviso"] = ("pocos actos ajenos para comparar" if N < MIN_ACTOS_BASE else
                                   "un solo acto: míralo, pero no cuenta como patrón")
        r["testigos"] = [{"fecha": a["fecha"], "acto": a["tipo"], "de": a["de"],
                          "quienes": [t["nombre"] + (f" [{t['nota'].strip()}]" if t["nota"].strip() else "")
                                      + (f" ⇒ rango: {t['rango']}" if t["rango"] else "") for t in a["testigos"]]}
                         for a in con_t]
        # las mismas personas en otras familias del lugar
        otras = collections.defaultdict(set)
        for g, ac in actos.items():
            if g != fid:
                for a in ac:
                    if a["lugar"] == lugar and abs(a["ano"] - medio) <= VENTANA:
                        for t in a["testigos"]:
                            otras[clave_nombre(t["nombre"])].add(g)
        mis = {clave_nombre(t["nombre"]): t["nombre"] for a in con_t for t in a["testigos"]}
        r["tambien_en_otras_familias"] = {v: sorted(otras[k]) for k, v in mis.items() if " " in k and k in otras}
        ape = collections.Counter(p for k in mis if " " in k for p in {k.split()[-1]})
        r["apellidos_repetidos"] = [p for p, c in ape.items() if c > 1]
    # cambio de parroquia y hueco tras la boda (entre hijos, no: el árbol no suele tenerlos todos)
    parr = list(dict.fromkeys(a["parroquia"] for a in mios if a["parroquia"]))
    if len(parr) > 1:
        llama.append({"tipo": "parroquia", "que": "actos en parroquias distintas: " + "; ".join(parr)})
    hijos = [a["ano"] for a in mios if a["tipo"] != "Marriage"]
    boda = [a["ano"] for a in mios if a["tipo"] == "Marriage"]
    if hijos:
        if boda and min(hijos) - boda[0] >= 4:
            llama.append({"tipo": "hueco", "que": f"primer hijo conocido {min(hijos) - boda[0]} años después de la boda ({boda[0]})"})
    r["llama_la_atencion"] = llama
    return r


def familias_de(datos: dict, ref: str) -> list[str]:
    ref = ref.upper()
    if ref in datos["familias"]:
        fams = [ref]
    elif ref in datos["personas"]:
        p = datos["personas"][ref]
        fams = [*p["familias_padres"], *p["familias_propias"]]
    else:
        raise SourceError(f"No existe {ref} (persona o familia).")
    return [g for g in fams if all(_publicable(datos, datos["familias"][g][k])
                                   for k in ("padre", "madre") if datos["familias"][g].get(k))]


def entorno(arbol: str, ref: str) -> dict:
    datos = A.cargar(arbol)
    actos = todos_los_actos(datos)
    _contagiar_rango(actos)
    fams = familias_de(datos, ref)
    if not fams:
        raise SourceError(f"{ref}: ninguna familia publicable (personas privadas o sin familia).")
    return {"arbol": arbol, "consulta": ref, "familias": [analizar(datos, g, actos) for g in fams],
            "nota": "Anotaciones del usuario en Gramps, sin releer las partidas. Dice dónde buscar; no prueba parentescos.",
            "siguiente": "Cada cosa de llama_la_atencion, a `pistas:` de evidence.yaml (auditoria.md §6)."}


def de_linea(datos: dict, pids: list[str]) -> list[dict]:
    """Familias en que las personas dadas son padre o madre, con algo que llame la atención."""
    actos = todos_los_actos(datos)
    _contagiar_rango(actos)
    fams = dict.fromkeys(g for p in pids if p in datos["personas"] for g in datos["personas"][p]["familias_propias"])
    return [x for g in fams if g in actos and (x := analizar(datos, g, actos))["llama_la_atencion"]]


# ---------------------------------------------------------------- check
def fase(proj: Path) -> int | None:
    p = proj / "STATUS.md"
    m = re.search(r"\*\*Fase:\*\*\s*(\d)", p.read_text(encoding="utf-8")) if p.exists() else None
    return int(m.group(1)) if m else None


def validar(slug: str, ev: dict, arbol: str | None) -> tuple[list, list]:
    """Para gr.py check: la lista `pistas:`, lo que el entorno ve y ella no recoge, y la revisión de la estrategia."""
    errores, avisos = [], []
    proj = project_dir(slug)
    nf = fase(proj) or 1
    pistas = ev.get("pistas")
    if nf >= 3 and pistas is None:
        avisos.append("sin lista `pistas:` en evidence.yaml (cosas que llaman la atención; `pistas: {}` si no hay ninguna): "
                      "auditoria.md §6")
    pistas = pistas or {}
    if not isinstance(pistas, dict):
        return ["pistas: debe ser un diccionario (L1: {que, estado, nota})"], avisos
    for k, x in pistas.items():
        if not isinstance(x, dict) or not x.get("que"):
            errores.append(f"pistas.{k}: falta `que`")
        elif x.get("estado") not in ESTADOS_PISTA:
            errores.append(f"pistas.{k}: estado debe ser {'|'.join(ESTADOS_PISTA)}")
        elif x["estado"] == "pendiente" and nf >= 5:
            avisos.append(f"pistas.{k}: pendiente en fase {nf} («{x['que'][:70]}»): explícala, investígala o apárcala")
        elif x["estado"] != "pendiente" and not x.get("nota"):
            avisos.append(f"pistas.{k}: '{x['estado']}' sin `nota` que diga por qué")
    if nf >= 2 and arbol:
        try:
            datos = A.cargar(arbol)
            ids = [p["gramps"] for p in ev["personas"].values() if p.get("gramps")]
            cubiertas = {x.get("familia") for x in pistas.values() if isinstance(x, dict) and x.get("tipo") == "rango"}
            for x in de_linea(datos, ids):
                if x["familia"] not in cubiertas and any(y["tipo"] == "rango" for y in x["llama_la_atencion"]):
                    g = x["rango"]
                    avisos.append(f"{x['familia']}: {g['con_persona_de_rango']} de {g['actos_con_testigos']} actos con padrinos o "
                                  f"testigos de rango ({g['comparacion']}) y ninguna pista lo recoge: gr.py entorno {arbol} "
                                  f"{x['familia']}; añádela con `tipo: rango, familia: {x['familia']}`")
        except SourceError as e:
            avisos.append(f"entorno: {e}")
    if nf >= 7 and not (proj / "analysis" / "estrategia.md").exists():
        avisos.append("sin analysis/estrategia.md: revisión de la estrategia antes del informe (verification.md §2)")
    return errores, avisos
