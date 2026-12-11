"""Lista de trabajo de la auditoría (fase 2): qué sostiene cada filiación de una línea, por prioridad.

Prioridades (references/auditoria.md):
  1  identificaciones por índice, dudas anotadas, árboles ajenos, tradición oral, comentarios de IA
  2  hay partida o documento del usuario enlazado (o sugerido) que se puede leer y contrastar
  3  solo hay cita en Gramps (libro/folio), sin imagen
  4  la filiación no tiene ninguna cita

Solo entran personas publicables (fallecidas o presuntamente fallecidas). Con --proyecto escribe
analysis/auditoria-lista.md en el proyecto (se sube: solo publicables).
"""
from __future__ import annotations

import collections

import arbol as A
import gramps
from common import SourceError, ocultar_rutas, project_dir

MOTIVOS_P1 = {"identificacion_indice": "identificación por índice", "duda": "duda anotada",
              "arbol_ajeno": "dato de árbol ajeno", "testimonio_oral": "tradición oral", "ia": "comentario de IA",
              "indice": "dato tomado de un índice"}


def _notas_marcadas(datos: dict, ids: list[str]) -> list[dict]:
    r = []
    for nid in ids:
        n = datos["notas"].get(nid) or {}
        et = set((n.get("clasificacion") or {}).get("etiquetas") or [])
        motivos = [MOTIVOS_P1[e] for e in MOTIVOS_P1 if e in et]
        if motivos:
            t = n.get("texto", "")
            r.append({"nota": nid, "motivos": motivos, "texto": t if len(t) <= 500 else t[:500] + "…"})
    return r


def _eventos_clave(datos: dict, p: dict) -> list[dict]:
    """Bautismo/nacimiento, matrimonios y defunción de la persona, con sus citas y notas."""
    evs = gramps.eventos_de(datos, p, gramps.TIPOS_NACIMIENTO | gramps.TIPOS_DEFUNCION)
    for fid in p["familias_propias"]:
        for er in datos["familias"].get(fid, {}).get("eventos", []):
            e = datos["eventos"].get(er["evento"])
            if e and e.get("tipo") in ("Marriage", "Marriage Banns", "Engagement"):
                evs.append(e)
    return evs


def _item(datos: dict, arbol: str, indice, n: int, gen: int, pid: str) -> dict:
    p = datos["personas"][pid]
    fam = datos["familias"].get(p["familias_padres"][0], {}) if p["familias_padres"] else {}
    padres = {k: A._resumen_vital(datos, fam[k]) for k in ("padre", "madre") if fam.get(k)}
    eventos = _eventos_clave(datos, p)
    citas = []
    notas_ids = list(p["notas"]) + list(fam.get("notas", []))
    for e in eventos:
        notas_ids += e.get("notas", [])
        for c in e.get("citas", []):
            citas.append(f"{e['tipo']} {A._fecha(e) or ''}: {A._txt_cita(datos, c)}".replace("  ", " "))
            notas_ids += (datos["citas"].get(c) or {}).get("notas", [])
    marcadas = _notas_marcadas(datos, list(dict.fromkeys(notas_ids)))
    docs = {"enlazados": [], "sugeridos": []}
    if indice:
        import medios
        docs = medios.destinos_persona(indice, datos, pid)
        # una sugerencia cuyo archivo podría ser de una persona privada no se lista (el nombre va en la ruta)
        docs["sugeridos"] = [d for d in docs["sugeridos"]
                             if all(datos["personas"].get(c.split()[0], {}).get("privacidad", {}).get("publicable")
                                    for c in d["candidatos"])]
    prioridad = 1 if marcadas else 2 if (docs["enlazados"] or docs["sugeridos"]) else 3 if citas else 4
    it = {"n": n, "gen": gen, "prioridad": prioridad, "persona": A._resumen_vital(datos, pid),
          "padres_en_gramps": padres or "sin padres en Gramps",
          "hechos_gramps": [{"tipo": e["tipo"], "fecha": A._fecha(e), "lugar": A._lugar(datos, e.get("lugar"))}
                            for e in eventos]}
    if marcadas:
        it["notas_marcadas"] = marcadas
    if docs["enlazados"]:
        it["documentos"] = docs["enlazados"]
    if docs["sugeridos"]:
        it["documentos_sugeridos"] = docs["sugeridos"]
    if citas:
        it["citas"] = citas
    return it


def auditoria(arbol: str, pid: str, generaciones: int, proyecto: str | None = None) -> dict:
    datos = A.cargar(arbol)
    pid = pid.upper()
    if pid not in datos["personas"]:
        raise SourceError(f"No existe {pid} en '{arbol}'. Busca el ID con gr.py persona {arbol} \"nombre\".")
    indice = A._indice_medios(arbol)
    items, privadas, cola = [], 0, [(1, pid)]
    while cola:
        n, i = cola.pop(0)
        gen = n.bit_length()
        if gen > generaciones + 1:
            continue
        p = datos["personas"][i]
        if p["familias_padres"]:
            f = datos["familias"].get(p["familias_padres"][0], {})
            for k, m in (("padre", 2 * n), ("madre", 2 * n + 1)):
                if f.get(k):
                    cola.append((m, f[k]))
        if not p["privacidad"]["publicable"]:
            privadas += 1
            continue
        items.append(_item(datos, arbol, indice, n, gen, i))
    items.sort(key=lambda x: (x["prioridad"], x["gen"], x["n"]))
    resumen = collections.Counter(x["prioridad"] for x in items)
    r = {"arbol": arbol, "raiz": pid, "generaciones": generaciones,
         "leyenda": {1: "identificación por índice, duda, árbol ajeno, tradición oral o IA: hipótesis a verificar",
                     2: "hay documento del usuario (enlazado o sugerido): leerlo y contrastar con Gramps",
                     3: "solo cita en Gramps, sin imagen: candidata a tanda asistida u hoja de visita",
                     4: "filiación sin ninguna cita"},
         "resumen": {f"prioridad_{k}": v for k, v in sorted(resumen.items())},
         "omitidas_privadas": privadas,
         **({} if indice else {"aviso": f"sin índice de documentos: gr.py medios-indexar {arbol}"}),
         "items": items}
    import entorno  # import tardío: usa arbol.py

    r["llama_la_atencion"] = [{"familia": x["familia"], **y} for x in entorno.de_linea(datos, [i["persona"]["id"] for i in items])
                              for y in x["llama_la_atencion"]]
    if proyecto:
        r["escrito"] = _escribir_lista(proyecto, r)
    return r


def _escribir_lista(slug: str, r: dict) -> str:
    dest = project_dir(slug) / "analysis" / "auditoria-lista.md"
    L = [f"# Lista de auditoría — raíz {r['raiz']}, {r['generaciones']} generaciones (árbol {r['arbol']})", "",
         "Generada por `gr.py auditoria`. Solo personas publicables. Rellena **Resultado** con: verificado, "
         "conflicto (→ analysis/auditoria.md), duda, sin material. Ver references/auditoria.md.", "",
         "| Prioridad | Significado |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in r["leyenda"].items()]
    L += ["", "| # | Prio. | Gen. | Persona | Padres en Gramps | Material | Resultado |", "|---|---|---|---|---|---|---|"]
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    for it in r["items"]:
        per = it["persona"]
        padres = it["padres_en_gramps"]
        if isinstance(padres, dict):  # un progenitor privado (p. ej. sin fechas) no se nombra en lo que se sube
            padres = "; ".join(f"{v['id']} (privado)" if v.get("privacidad") else f"{v['id']} {v.get('nombre', '')}"
                               for v in padres.values())
        mat = []
        mat += [f"nota {x['nota']} ({', '.join(x['motivos'])})" for x in it.get("notas_marcadas", [])]
        mat += [f"doc: {d['ruta']}" for d in it.get("documentos", [])]
        mat += [f"sugerido: {d['ruta']}" for d in it.get("documentos_sugeridos", [])]
        mat += [f"cita: {c}" for c in it.get("citas", [])]
        L.append(f"| {it['n']} | {it['prioridad']} | {it['gen']} | {esc(per['id'] + ' ' + per.get('nombre', ''))} "
                 f"| {esc(padres)} | {esc('<br>'.join(mat) or '—')} | |")
    L += ["", "## Cosas que llaman la atención", "", "Salen de lo anotado en Gramps (`gr.py entorno <árbol> <familia>` da el detalle). "
          "Pásalas a `pistas:` de evidence.yaml y añade las que veas al leer las partidas (auditoria.md §6).", ""]
    L += [f"- **{x['familia']}** ({x['tipo']}): {esc(x['que'])}" for x in r.get("llama_la_atencion") or []] or ["- Ninguna automática."]
    dest.write_text(ocultar_rutas("\n".join(L) + "\n"), encoding="utf-8")
    return str(dest)
