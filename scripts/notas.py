"""Clasificación de las notas de Gramps.

Cada nota recibe varias etiquetas y una principal. Las etiquetas dicen qué uso puede tener la nota en
el análisis; ninguna clasificación automática es una conclusión: el usuario puede corregirla con
`gr.py notas <árbol> --corregir N0001 <categoria>` (se guarda en arboles/<árbol>/notas-correcciones.yaml).

Categorías (en orden de prioridad para la principal):
  ia                     comentario o interpretación de una IA: NUNCA es evidencia
  rol_testigo            nota del papel de un testigo/padrino (su mujer, presbítero, doncella…);
                         subcategoría con el esquema de GenHelper: relación, profesión, rango_social,
                         estado_civil, origen, otro
  identificacion_indice  identificación hecha por descarte en un índice ("el único indexado…"):
                         HIPÓTESIS, primer objetivo de la auditoría
  extracto               transcripción o resumen de un documento visto (partida, certificado, padrón)
  arbol_ajeno            datos tomados de árboles de otros (Geneanet, MyHeritage, árbol de FamilySearch)
  testimonio_oral        información familiar oral
  indice                 datos tomados de un índice o transcripción ajena (FamilySearch, RRV, Antzinako…)
  razonamiento           inferencia o decisión del usuario (deduzco, debió, doy por bueno, calculado…)
  duda                   duda abierta o tarea pendiente (¿?, investigar, falta confirmar, no encontrado…)
  documento              menciona un documento como fuente (acta, partida, certificado, padrón, testamento…)
  referencia_externa     enlace web u otra referencia externa
  otro                   biografía, descripción u otra cosa
"""
from __future__ import annotations

import re
import unicodedata

CATEGORIAS = ["ia", "rol_testigo", "identificacion_indice", "extracto", "arbol_ajeno", "testimonio_oral",
              "indice", "razonamiento", "duda", "documento", "referencia_externa", "otro"]
INDICE_MENCION = re.compile(r"index|indiz")
INDICE_DECISION = re.compile("|".join((
    r"doy (por|como)", r"\b(la|lo) doy\b", r"he dado", r"dad[oa] (como|por)", r"\btomo\b", r"entiendo que",
    r"considero", r"seguramente", r"podria ser", r"pudiera ser", r"puede ser", r"\bel unico\b", r"\bla unica\b",
    r"\blos unicos\b", r"\bsol[oa] (hay|aparece|he|conozco|encuentro|lo|la)\b", r"\bcuadra", r"\bcoincid",
    r"\bsera (ella|el)\b", r"misma persona", r"mismo que", r"misma que")))
CON_URL = {"indice", "arbol_ajeno", "referencia_externa"}  # categorías que miran también los enlaces
SUBCATEGORIAS_TESTIGO = ["relación", "profesión", "rango_social", "estado_civil", "origen", "otro"]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _re(*pats: str):
    return re.compile("|".join(pats))


PATRONES = {
    "ia": _re(r"\bia\b", r"\bi\.a\.", r"chatgpt", r"\bgpt\b", r"claude", r"gemini", r"copilot",
              r"inteligencia artificial", r"\bai\b", r"segun la ia", r"interpretacion de la ia"),
    # identificacion_indice: ver INDICE_MENCION + INDICE_DECISION en clasificar() (se exigen ambas).
    "identificacion_indice": _re(r"el unico que cuadra", r"la unica que cuadra", r"el unico [^.|]{0,40}que (puede )?cuadra"),
    "extracto": _re(
        r"^\s*[\"“«]", r"^\s*\.\.\.", r"\.\.\.\s*[\"”»]?\s*$", r"\bforen\b", r"\bcom?pares\b", r"\bcomares\b",
        r"\bnaixque\b", r"\btestimonis\b", r"\bbautice\b", r"\bbateg", r"\bpusele\b", r"\bpuse por nombre",
        r"\bnacio\b[^.|]{0,40}\b(a las|a la una|entre|horas?)\b", r"\bfallecio ayer\b", r"\bhij[oa] legitim[oa]\b",
        r"\bhij[oa] (legitim[oa] )?de [a-z ]{2,40} y de\b", r"\bmis? feligres", r"\bsub conditione\b",
        r"\bde una parte\b", r"\bbautizad[oa] de necesidad\b", r"\bparvul[oa]\b", r"\bmancebo\b[^.|]{0,20}\bhij[oa]\b",
        r"\b(segun|en) (su )?(cert|certificado|acta|partida)[^:]{0,60}:", r"\bcalle [^|]{0,60}cuartel\b",
        r"\bedad:? ?\d+\b[^|]{0,40}\bestado\b", r"\bsegun padron\b"),
    "arbol_ajeno": _re(r"geneanet", r"myheritage", r"familysearch\.org/tree", r"ancestry",
                       r"arbol genealogico (llamado|de)", r"\barbol de\b", r"wikitree", r"geni\.com"),
    "testimonio_oral": _re(r"\bmi (abuel[oa]|madre|padre|tia|tio|bisabuel[oa]|prim[oa])\b",
                           r"segun palabras de", r"dato obtenido de", r"segun me (dijo|conto|contaron)",
                           r"tradicion familiar", r"lo que siempre ha dicho"),
    "indice": _re(r"index", r"familysearch", r"raices reino", r"\brrv\b", r"indexacionmurcia", r"\bgenae\b", r"antzinako",
                  r"transcripciones", r"\bindice\b"),
    "razonamiento": _re(r"deduzco", r"\bdeduc", r"por lo que", r"\bdebio\b", r"\bdeben?\b", r"doy (por|como)",
                        r"he dado", r"\bdado\b[^.|]{0,20}por bueno", r"concluyo", r"\bentiendo\b", r"asumiendo",
                        r"supongo", r"he supuesto", r"calculad", r"\baprox", r"ya que", r"lo pongo",
                        r"considero", r"por tanto", r"\bcuadra", r"coincide", r"refuerza", r"sospecho"),
    "duda": _re(r"¿", r"\?", r"investigar", r"no confirmad", r"falta (confirmar|confirmacion)", r"a falta de",
                r"pendiente", r"comprobar", r"corroborar", r"verificar", r"revisar", r"corregir cuando",
                r"no (estoy|esta) (totalmente |del todo |100% )?segur", r"no (me )?queda (del todo )?claro",
                r"\bposible\b", r"posiblemente", r"probablemente", r"sospech", r"de momento",
                r"no encontrad", r"no aparece", r"no logro", r"no entiendo", r"\bdud", r"puede que",
                r"podria ser", r"quiza"),
    "documento": _re(r"\bacta\b", r"partida", r"certificad", r"\bcert\.", r"padron", r"testamento",
                     r"lapida", r"esquela", r"contrato", r"registro civil", r"\br\.c\.", r"\blibro\b",
                     r"bautismo", r"matrimonio", r"defuncion", r"censo", r"expediente", r"protocolo",
                     r"escritura", r"catastro", r"cartilla", r"cedula", r"\bdni\b", r"postal", r"\bfoto",
                     r"aparece como difunt", r"en el nacimiento de", r"noticia", r"hemeroteca", r"tumba"),
    "referencia_externa": _re(r"https?://", r"www\.", r"\bpares\b", r"\bcdmh\b", r"hemeroteca", r"fuente:"),
}

# --- Subcategorías de las notas de testigo: esquema y vocabulario de GenHelper
# (modules/testigos/analysis.py, classify_note), adaptados aquí sin dependencias.
_REL_FRASES = {
    'consortes', 'coniuges', 'conjuges', 'conyuges', 'conjugues', 'consorte', 'conyuge',
    'esposa del padrino', 'esposo del padrino', 'mujer del padrino', 'muller del padri', 'esposa de la madrina',
    'su muger', 'su mujer', 'sa muller', 'su esposa', 'su marido', 'su madre', 'su padre', 'su abuelo',
    'su abuela', 'su tio', 'su tia', 'su hija', 'su hijo', 'su hermana', 'su hermano', 'su prima', 'su primo',
    'su sobrina', 'su sobrino', 'su nieto', 'su nieta', 'su yerno', 'su nuera', 'su padrino', 'su madrina',
    'el abuelo', 'la abuela', 'abuelo materno', 'abuelo paterno', 'abuela materna', 'abuela paterna',
    'su medio hermano', 'su medio hermana', 'padre del contrayente', 'madre del contrayente',
    'el padre de la novia', 'la madre del novio', 'hermano', 'hermana', 'primo', 'prima', 'cunado', 'cunada',
    'yerno', 'nuera', 'abuelo', 'abuela', 'abuelos', 'germans', 'filla', 'filio', 'neboda', 'sogre', 'nora',
}
_RANGO = {'don', 'dona', 'senor', 'senora', 'noble', 'hidalgo', 'hidalgos', 'marques', 'marquesa', 'conde',
          'condesa', 'baron', 'baronesa', 'cavaller', 'caballero', 'ciudadano', 'ciutada', 'ciutadans',
          'senyor', 'senyora'}
_PROFESION = {'presbitero', 'presbiter', 'prevere', 'mossen', 'mosse', 'mosen', 'canonge', 'canonigo', 'capellan',
              'capella', 'cura', 'vicario', 'arcediano', 'chantre', 'sacerdote', 'beneficiado', 'clerigo',
              'ermitano', 'beata', 'fray', 'sor', 'reverendo', 'sacristan', 'sacrista', 'notario', 'notari',
              'escribano', 'secretario', 'procurador', 'jurado', 'jurat', 'regidor', 'alcalde', 'teniente',
              'portero', 'doctor', 'licenciado', 'medico', 'cirujano', 'siruja', 'maestro', 'catedratico',
              'artesano', 'mercader', 'boticario', 'oficial', 'labrador', 'jornalero', 'pastor', 'criado',
              'estudiante', 'mancebo', 'ferrer', 'argenter', 'sastre', 'carpintero', 'albanil', 'peixcador',
              'espaser', 'espardenyer', 'pintor', 'capitan', 'soldado'}
_ESTADO = {'viuda', 'viudo', 'doncella', 'donsella', 'soltero', 'soltera', 'casado', 'casada', 'menor', 'mayor', 'major'}


def subcategoria_testigo(texto: str) -> str:
    t = norm(texto)
    limpio = re.sub(r"[^\w\s]", " ", t)
    tokens = set(limpio.split())
    if any(re.search(rf"\b{re.escape(f)}\b", limpio) for f in _REL_FRASES):
        return "relación"
    if re.search(r"\b(muller|mujer|muger|esposa|esposo|marido|viuda|viudo|filla|filio|sogre|nora)\s+de\b", t):
        return "relación"
    if tokens & _RANGO:
        return "rango_social"
    if tokens & _PROFESION:
        return "profesión"
    if tokens & _ESTADO:
        return "estado_civil"
    if re.search(r"\b(natural|vecin[oa]s?|vezin[oa]s?|oriund[oa]|habitante|residente)\b", t) or re.match(r"^de\s+[a-z]", t):
        return "origen"
    return "otro"


def clasificar(nota: dict, correcciones: dict | None = None) -> dict:
    """Etiquetas, categoría principal y subcategoría (testigos) de una nota importada."""
    texto = nota.get("texto") or ""
    t = norm(texto)
    sin_url = re.sub(r"https?://\S+|www\.\S+", " ", t)
    etiquetas = []
    es_testigo = any(d.get("tipo") == "testigo" for d in nota.get("dueños", []))
    if PATRONES["ia"].search(sin_url):
        etiquetas.append("ia")
    if es_testigo:
        etiquetas.append("rol_testigo")
    for cat in CATEGORIAS[2:-1]:
        objetivo = t if cat in CON_URL else sin_url
        if cat == "identificacion_indice" and not es_testigo and INDICE_MENCION.search(sin_url) \
                and INDICE_DECISION.search(sin_url):
            etiquetas.append(cat)
        elif cat not in etiquetas and PATRONES[cat].search(objetivo):
            etiquetas.append(cat)
    # Un extracto, una identificación o un árbol ajeno ya implican documento/índice: no duplicar ruido.
    if "identificacion_indice" in etiquetas and "indice" not in etiquetas:
        etiquetas.append("indice")
    if not etiquetas:
        etiquetas = ["otro"]
    principal = next(c for c in CATEGORIAS if c in etiquetas)
    res = {"etiquetas": etiquetas, "principal": principal, "corregida": False}
    if es_testigo:
        res["subcategoria"] = subcategoria_testigo(texto)
    corr = (correcciones or {}).get(nota.get("id"))
    if corr in SUBCATEGORIAS_TESTIGO:
        res["subcategoria"] = corr
        res["corregida"] = True
    elif corr:
        res["principal"] = corr
        if corr not in res["etiquetas"]:
            res["etiquetas"].insert(0, corr)
        res["corregida"] = True
    return res
