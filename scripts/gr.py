"""Línea de órdenes de la skill solariego.

Se ejecuta con el venv del registro y -I:

  C:\\genealogia\\.venv\\Scripts\\python.exe -I <skill>\\scripts\\gr.py <orden> ...

El registro es GENEALOGIA_ROOT si está fijada; si no, la primera carpeta con el marcador .registro-genealogia
desde la carpeta actual hacia arriba; si no, C:\\genealogia.
Salida JSON por stdout. Los errores escriben una línea que empieza por ERROR/PROTEGIDA/BLOCKED/ROBOTS
y salen con código 2.

Órdenes disponibles:
  registro-nuevo  montar un registro vacío (--git, --venv)
  arbol-nuevo     crear un árbol en el registro y su config.local.yaml
  proteccion      listar las rutas de solo lectura, revisar las reglas de Claude Code y probar las capas;
                  --aplicar escribe las reglas y hooks que falten (--usuario: también en los ajustes generales)
  arbol-importar  leer el export de Gramps (privacidad, notas clasificadas, diferencias con la anterior)
  persona         ficha de una persona por ID o nombre
  linea           antepasados con el estado de evidencia de cada filiación
  notas           ver notas por categoría/etiqueta/persona; --corregir NOTA CATEGORIA
  medios-indexar  índice de la carpeta de documentos: tipo de acto, nombres, año -> persona/familia de Gramps
  medios          consultar el índice (por estado, persona, texto, carpeta); --confirmar RUTA ID|no
  genhelper       conector de solo lectura con GenHelper: inconsistencias, extremos, testigos (prueba: guardas)
  auditoria       lista de trabajo de la auditoría de una línea, por prioridad (--proyecto la escribe)
  entorno         padrinos y testigos de una familia: quién tiene rango, si es normal, y cosas que llaman la atención
  nomenclator     lugar -> parroquias, diócesis por fechas (--anio), archivo; --arbol A [--emparejar|--asignar]; --validar
  tanda           validar assisted-requests.yaml, recoger resultados e inbox/ por ID, generar assisted-requests.md
  navegador       modo navegador: sitios con su veredicto, los activados en navegador.yaml del registro y el cupo de hoy
  hoja-visita     juntar visitas.yaml de todos los proyectos en visitas/<archivo>.md (orden por fondo, libro, folio)
  solicitud-rc    borrador de solicitud de certificación literal al Registro Civil (solo fallecidos) en drafts/
  propuestas      cambios para Gramps por persona (afirmaciones.yaml + cambios_gramps) en arboles/<árbol>/propuestas/
  informe-gramps  informe de limpieza .xlsx: confianza de citas, lugares, repositorios, avisos (columna Aplicado)
  lectura-banco   banco de prueba de lectura: partidas fotografiadas + lo que dice Gramps (validacion/lectura/)
  lectura-puntuar comparar las lecturas ciegas con la referencia: fiabilidad por siglo, letra, región y campo
  new, log, inbox, check, afirmar, gedcom, pdf     proyecto, búsquedas, bandeja, comprobaciones, árbol de
                  investigación, GEDCOM 7, PDF
  crop, tiles     recortar o trocear imágenes (o páginas de PDF, --page) para leer la letra
  doc-grep        buscar en el texto de los PDF de la carpeta de documentos
  pares-search, pares-desc, ia-search, ia-files, ia-grep, film-sheet, film-page, page, fetch, wd-find, wd-sparql
                  fuentes abiertas (robots.txt y ritmo controlados; BLOCKED/ROBOTS = pasar a asistido)
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I quita la carpeta del script de sys.path

from common import SourceError, ocultar_rutas, out, revelar_ruta  # noqa: E402
import arbol  # noqa: E402
import asistido  # noqa: E402
import calibracion  # noqa: E402
import auditoria  # noqa: E402
import entorno  # noqa: E402
import film  # noqa: E402
import informe_gramps  # noqa: E402
import lectura  # noqa: E402
import proyecto  # noqa: E402
import registro  # noqa: E402
import nomenclator  # noqa: E402
import sources  # noqa: E402

PREFIJOS = ("PROTEGIDA", "BLOCKED", "ROBOTS", "NETWORK", "FAILED", "UNEXPECTED")


def pagina_film(a) -> dict:
    from pathlib import Path
    src = film.film_page(a.identifier, a.n)
    res = {"cache": str(src), "url": f"https://archive.org/details/{a.identifier}/page/n{a.n}"}
    if a.project:
        res.update(sources.fetch_to_project(f"https://archive.org/download/{a.identifier}/page/n{a.n}.jpg",
                                            a.project, f"{a.identifier}-n{a.n}.jpg"))
        src = Path(res["saved"])
    if a.box:
        box = ",".join(map(str, film.PRESETS[a.box])) if a.box in film.PRESETS else a.box
        res["recorte"] = proyecto.recortar(str(src), box, str(Path(src).with_name(Path(src).stem + "-recorte.jpg")),
                                           a.width)["guardado"]
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="gr.py")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("arbol-nuevo", help="Crear un árbol en el registro y su config.local.yaml")
    s.add_argument("arbol")
    s.add_argument("--export", required=True, help="export de Gramps (.gramps)")
    s.add_argument("--documentos", help="carpeta de documentos e imágenes del árbol (solo lectura)")
    s.add_argument("--excluir", action="append", default=[], help="subcarpeta de documentos que no se lee")
    s.add_argument("--genhelper", help="carpeta de GenHelper (solo lectura)")
    s.add_argument("--proteger", action="append", default=[], help="otra ruta de solo lectura")
    s.add_argument("--descripcion", default="")

    s = sub.add_parser("registro-nuevo", help="Montar un registro vacío (carpetas, CLAUDE.md, .gitignore, marcador)")
    s.add_argument("ruta", help="carpeta nueva o vacía")
    s.add_argument("--git", action="store_true", help="git init")
    s.add_argument("--venv", action="store_true", help="crear .venv e instalar requirements.txt de la skill")

    s = sub.add_parser("proteccion", help="Rutas protegidas, reglas de Claude Code y prueba de las capas")
    s.add_argument("--probar", action="store_true", help="intentar escrituras reales (deben fallar)")
    s.add_argument("--aplicar", action="store_true",
                   help="escribir en los ajustes de Claude Code del registro las reglas y hooks que falten")
    s.add_argument("--usuario", action="store_true", help="con --aplicar: también en ~/.claude/settings.json")

    s = sub.add_parser("arbol-importar", help="Leer el export de Gramps a .cache/<árbol>/ (solo lectura del export)")
    s.add_argument("arbol"); s.add_argument("--forzar", action="store_true", help="aceptar una versión de XML no probada")
    s = sub.add_parser("persona", help="Ficha de una persona: eventos, citas, notas, familia, privacidad")
    s.add_argument("arbol"); s.add_argument("consulta", help="ID de Gramps (I0123) o nombre")
    s = sub.add_parser("linea", help="Antepasados de una persona con el estado de evidencia de cada filiación")
    s.add_argument("arbol"); s.add_argument("id"); s.add_argument("--gen", type=int, default=4)
    s = sub.add_parser("notas", help="Ver notas clasificadas o corregir una clasificación")
    s.add_argument("arbol"); s.add_argument("--categoria"); s.add_argument("--etiqueta"); s.add_argument("--persona")
    s.add_argument("--texto"); s.add_argument("--max", type=int, default=30)
    s.add_argument("--incluir-privados", action="store_true")
    s.add_argument("--corregir", nargs=2, metavar=("NOTA", "CATEGORIA"))
    s.add_argument("--revision", action="store_true", help="escribir .cache/<árbol>/revision-notas.md con ejemplos")

    s = sub.add_parser("medios-indexar", help="Índice de la carpeta de documentos (solo lectura) -> .cache/<árbol>/medios.json")
    s.add_argument("arbol")
    s = sub.add_parser("medios", help="Consultar el índice de documentos o confirmar/descartar una sugerencia")
    s.add_argument("arbol"); s.add_argument("--estado", choices=["automatico", "confirmado", "sugerencia", "sin_emparejar",
                                                                 "rechazado", "sin_patron", "otro"])
    s.add_argument("--persona"); s.add_argument("--texto"); s.add_argument("--carpeta")
    s.add_argument("--max", type=int, default=30)
    s.add_argument("--confirmar", nargs=2, metavar=("RUTA", "ID_O_NO"))
    s = sub.add_parser("doc-grep", help="Buscar un patrón en el texto de los PDF de la carpeta de documentos (solo lee)")
    s.add_argument("arbol"); s.add_argument("patron"); s.add_argument("--texto"); s.add_argument("--carpeta")
    s.add_argument("--contexto", type=int, default=120); s.add_argument("--max", type=int, default=60)
    s = sub.add_parser("genhelper", help="Análisis de GenHelper en un proceso aparte, solo lectura, salida a .cache/")
    s.add_argument("arbol"); s.add_argument("analisis", choices=["inconsistencias", "extremos", "testigos", "prueba"],
                                     help="prueba: comprueba que el puente bloquea escrituras y red")

    s = sub.add_parser("auditoria", help="Lista de trabajo de la auditoría de una línea (fase 2), por prioridad")
    s.add_argument("arbol"); s.add_argument("id"); s.add_argument("--gen", type=int, default=4)
    s.add_argument("--proyecto", help="escribir analysis/auditoria-lista.md en ese proyecto (solo publicables)")

    s = sub.add_parser("entorno", help="Padrinos y testigos de una familia: rango frente a lo normal y cosas que llaman la atención")
    s.add_argument("arbol"); s.add_argument("ref", help="persona (I0123) o familia (F0045)")

    # ---- proyecto
    s = sub.add_parser("new", help="Crear un proyecto desde la plantilla")
    s.add_argument("slug"); s.add_argument("--titulo", "--title", dest="titulo", required=True)
    s.add_argument("--arbol", required=True); s.add_argument("--entrada", choices=["A", "B"], default="A")
    s = sub.add_parser("log", help="Añadir una fila a research-log.md")
    s.add_argument("slug"); s.add_argument("--fuente", required=True); s.add_argument("--consulta", required=True)
    s.add_argument("--resultado", required=True); s.add_argument("--notas", default="")
    s = sub.add_parser("inbox", help="Archivos de inbox/ aún no registrados como fuentes"); s.add_argument("slug")
    s = sub.add_parser("check", help="Comprobaciones mecánicas de evidence.yaml"); s.add_argument("slug")
    s = sub.add_parser("afirmar", help="Volcar las conclusiones del proyecto a arboles/<árbol>/afirmaciones.yaml")
    s.add_argument("slug")
    s = sub.add_parser("gedcom", help="Exportar GEDCOM 7 a report/")
    s.add_argument("slug"); s.add_argument("--nivel-minimo", choices=proyecto.NIVELES, default="probado")
    s = sub.add_parser("pdf", help="Markdown a PDF (A4)"); s.add_argument("md"); s.add_argument("--out")
    s = sub.add_parser("crop", help="Recortar y ampliar una zona (fracciones x0,y0,x1,y1)")
    s.add_argument("image"); s.add_argument("--out", required=True)
    s.add_argument("--box", required=True, help="fracciones 0-1 de ancho y alto: x0,y0,x1,y1 (p. ej. 0,0.4,1,0.6); "
                   "no píxeles")
    s.add_argument("--width", type=int, default=1800)
    s.add_argument("--page", type=int, default=1, help="si image es un PDF, la página")
    s.add_argument("--doc", metavar="ARBOL", help="image es la ruta relativa en el índice de documentos de ARBOL "
                   "(así el comando no nombra la carpeta protegida)")
    s = sub.add_parser("tiles", help="Trocear una imagen en teselas solapadas para leerla")
    s.add_argument("image"); s.add_argument("--rows", type=int, default=3); s.add_argument("--cols", type=int, default=2)
    s.add_argument("--outdir", required=True); s.add_argument("--width", type=int, default=1600)
    s.add_argument("--page", type=int, default=1, help="si image es un PDF, la página")
    s.add_argument("--doc", metavar="ARBOL", help="image es la ruta relativa en el índice de documentos de ARBOL")

    # ---- fuentes abiertas
    s = sub.add_parser("pares-search", help="PARES: buscar en el catálogo"); s.add_argument("q")
    s = sub.add_parser("pares-desc", help="PARES: leer una ficha"); s.add_argument("url")
    s = sub.add_parser("ia-search", help="Internet Archive: buscar (textos)")
    s.add_argument("query"); s.add_argument("--rows", type=int, default=20); s.add_argument("--page", type=int, default=1)
    s.add_argument("--all-media", action="store_true")
    s = sub.add_parser("ia-files", help="Internet Archive: archivos de un elemento"); s.add_argument("identifier")
    s = sub.add_parser("ia-grep", help="Internet Archive: buscar una expresión en el OCR de un elemento")
    s.add_argument("identifier"); s.add_argument("pattern"); s.add_argument("--context", type=int, default=300)
    s.add_argument("--max", type=int, default=20)
    s = sub.add_parser("film-page", help="Una imagen de un volumen escaneado de IA (caché); --project la guarda")
    s.add_argument("identifier"); s.add_argument("n", type=int); s.add_argument("--project")
    s.add_argument("--box", help="zona predefinida (full, cabecera, margen, izquierda, derecha) o x0,y0,x1,y1")
    s.add_argument("--width", type=int, default=1800)
    s = sub.add_parser("film-sheet", help="Hoja de contactos de un volumen escaneado de IA")
    s.add_argument("identifier"); s.add_argument("pages", help="a:b (con --count), a:b:paso o n1,n2,...")
    s.add_argument("--count", type=int); s.add_argument("--box", default="full")
    s.add_argument("--cols", type=int, default=4); s.add_argument("--out", required=True)
    s.add_argument("--tile-width", type=int, default=700)
    s = sub.add_parser("wd-find", help="Wikidata: buscar una entidad"); s.add_argument("name")
    s = sub.add_parser("wd-sparql", help="Wikidata: consulta SPARQL"); s.add_argument("query")
    s = sub.add_parser("tanda", help="Validar la tanda asistida, recoger resultados e inbox/ por ID, generar el .md")
    s.add_argument("slug")
    s.add_argument("--cerrar", nargs=3, action="append", metavar=("ID", "ESTADO", "NOTA"),
                   help="cerrar una petición: estado resuelto|sin_resultado|descartado y una línea (repetible)")
    s = sub.add_parser("navegador", help="Modo navegador: veredicto de cada sitio, los activados y el cupo de hoy")
    s = sub.add_parser("hoja-visita", help="Hojas de visita por archivo (visitas/<archivo>.md) desde los visitas.yaml")
    s.add_argument("archivo", nargs="?", help="clave del archivo (p. ej. ADP); sin ella, todas")
    s = sub.add_parser("solicitud-rc", help="Borrador de solicitud de certificación literal al Registro Civil")
    s.add_argument("slug"); s.add_argument("--persona", required=True, help="P# de evidence.yaml")
    s.add_argument("--tipo", required=True, choices=asistido.TIPOS_RC); s.add_argument("--municipio", required=True)
    s.add_argument("--fecha"); s.add_argument("--conyuge", help="P# (matrimonio)")
    s.add_argument("--tomo"); s.add_argument("--folio"); s.add_argument("--seccion")
    s.add_argument("--oficina", help="si no es 'Registro Civil de <municipio>'")
    s = sub.add_parser("propuestas", help="Cambios para Gramps por persona -> arboles/<árbol>/propuestas/propuestas.md")
    s.add_argument("arbol")
    s = sub.add_parser("informe-gramps", help="Informe de limpieza .xlsx -> arboles/<árbol>/propuestas/informe-gramps.xlsx")
    s.add_argument("arbol")
    s = sub.add_parser("lectura-banco", help="Banco de prueba de lectura (validacion/lectura/<árbol>/)")
    s.add_argument("arbol"); s.add_argument("--n", type=int, default=30); s.add_argument("--semilla", type=int, default=1)
    s = sub.add_parser("lectura-puntuar", help="Puntuar las lecturas ciegas del banco contra la referencia")
    s.add_argument("arbol")
    s = sub.add_parser("calibracion-proponer", help="Calibración ciega: proponer tramos (nombres solo para el usuario)")
    s.add_argument("arbol"); s.add_argument("--generaciones", type=int, default=3); s.add_argument("--n", type=int, default=3)
    s.add_argument("--semilla", type=int, default=1); s.add_argument("--desde", type=int, default=calibracion.ANOS_P[0])
    s.add_argument("--hasta", type=int, default=calibracion.ANOS_P[1]); s.add_argument("--region", default=calibracion.REGION)
    s = sub.add_parser("calibracion-ocultar", help="Calibración ciega: crear <árbol>-cal y bloquear el árbol de origen")
    s.add_argument("arbol"); s.add_argument("--opcion", type=int, required=True)
    s = sub.add_parser("calibracion-revelar", help="Calibración ciega: comparar con Gramps y desbloquear")
    s.add_argument("arbol")
    s = sub.add_parser("nomenclator", help="Lugar -> parroquias, diócesis por fechas y archivo (assets/nomenclator)")
    s.add_argument("lugar", nargs="?"); s.add_argument("--anio", type=int)
    s.add_argument("--arbol", help="lugares de Gramps del árbol y su entrada del nomenclátor")
    s.add_argument("--emparejar", action="store_true", help="con --arbol: añadir coincidencias únicas por nombre")
    s.add_argument("--asignar", nargs=2, metavar=("LUGAR", "ID"), help="con --arbol: fijar a mano (ID 'no' la quita)")
    s.add_argument("--validar", action="store_true", help="comprobar estados, fuentes y archivos del nomenclátor")
    s = sub.add_parser("page", help="Leer una web como texto (robots.txt y ritmo controlados; no se guarda)")
    s.add_argument("url"); s.add_argument("--links", action="store_true"); s.add_argument("--max-chars", type=int, default=20000)
    s.add_argument("--match"); s.add_argument("--post", nargs="*")
    s = sub.add_parser("fetch", help="Descargar una URL a downloads/ de un proyecto, con procedencia")
    s.add_argument("url"); s.add_argument("--project", required=True); s.add_argument("--name")

    a = ap.parse_args(argv)
    try:
        # Argumentos que son rutas de la carpeta de documentos: el alias (alias_carpetas) -> carpeta real. Solo
        # estos: un texto libre (gr.py log, notas) se queda con el alias para que no se escriba el nombre real.
        for k in ("image", "carpeta", "confirmar"):
            v = getattr(a, k, None)
            if isinstance(v, str):
                setattr(a, k, revelar_ruta(v))
            elif isinstance(v, list):
                setattr(a, k, [revelar_ruta(x) if isinstance(x, str) else x for x in v])
        if a.cmd == "arbol-nuevo":
            r = registro.arbol_nuevo(a.arbol, a.export, a.documentos, a.excluir, a.genhelper, a.proteger,
                                     a.descripcion)
        elif a.cmd == "registro-nuevo":
            r = registro.registro_nuevo(a.ruta, a.git, a.venv)
        elif a.cmd == "proteccion":
            if a.usuario and not a.aplicar:
                raise SourceError("--usuario solo vale con --aplicar.")
            if a.aplicar and a.probar:
                raise SourceError("Primero --aplicar, reinicia Claude Code y después --probar.")
            r = registro.proteccion_aplicar(a.usuario) if a.aplicar else registro.proteccion(a.probar)
        elif a.cmd == "arbol-importar":
            r = arbol.importar(a.arbol, a.forzar)
        elif a.cmd == "persona":
            r = arbol.persona(a.arbol, a.consulta)
        elif a.cmd == "linea":
            r = arbol.linea(a.arbol, a.id, a.gen)
        elif a.cmd == "notas":
            r = (arbol.corregir_nota(a.arbol, *a.corregir) if a.corregir else
                 arbol.revision_notas(a.arbol) if a.revision else
                 arbol.listar_notas(a.arbol, a.categoria, a.etiqueta, a.persona, a.texto, a.max, a.incluir_privados))
        elif a.cmd == "medios-indexar":
            r = arbol.medios_indexar(a.arbol)
        elif a.cmd == "medios":
            r = (arbol.medios_confirmar(a.arbol, *a.confirmar) if a.confirmar else
                 arbol.medios_listar(a.arbol, a.estado, a.persona, a.texto, a.carpeta, a.max))
        elif a.cmd == "doc-grep":
            r = proyecto.buscar_en_docs(a.arbol, a.patron, a.texto, a.carpeta, a.contexto, a.max)
        elif a.cmd == "genhelper":
            r = arbol.genhelper(a.arbol, a.analisis)
        elif a.cmd == "auditoria":
            r = auditoria.auditoria(a.arbol, a.id, a.gen, a.proyecto)
        elif a.cmd == "entorno":
            r = entorno.entorno(a.arbol, a.ref)
        elif a.cmd == "new":
            r = proyecto.nuevo(a.slug, a.titulo, a.arbol, a.entrada)
        elif a.cmd == "log":
            r = proyecto.registrar(a.slug, a.fuente, a.consulta, a.resultado, a.notas)
        elif a.cmd == "inbox":
            r = proyecto.bandeja(a.slug)
        elif a.cmd == "check":
            r = proyecto.comprobar(a.slug)
        elif a.cmd == "afirmar":
            r = proyecto.afirmar(a.slug)
        elif a.cmd == "gedcom":
            r = proyecto.gedcom(a.slug, a.nivel_minimo)
        elif a.cmd == "pdf":
            r = proyecto.pdf(a.md, a.out)
        elif a.cmd == "crop":
            img = str(calibracion.ruta_documento(a.doc, a.image)) if a.doc else a.image
            r = proyecto.recortar(img, a.box, a.out, a.width, a.page)
        elif a.cmd == "tiles":
            img = str(calibracion.ruta_documento(a.doc, a.image)) if a.doc else a.image
            r = proyecto.teselas(img, a.rows, a.cols, a.outdir, a.width, pagina=a.page)
        elif a.cmd == "pares-search":
            r = sources.pares_search(a.q)
        elif a.cmd == "pares-desc":
            r = sources.pares_description(a.url)
        elif a.cmd == "ia-search":
            r = sources.ia_search(a.query, a.rows, a.page, not a.all_media)
        elif a.cmd == "ia-files":
            r = sources.ia_files(a.identifier)
        elif a.cmd == "ia-grep":
            r = sources.ia_grep(a.identifier, a.pattern, a.context, a.max)
        elif a.cmd == "film-page":
            r = pagina_film(a)
        elif a.cmd == "film-sheet":
            r = film.film_sheet(a.identifier, a.pages, a.out, a.count, a.box, a.cols, a.tile_width)
        elif a.cmd == "wd-find":
            r = sources.wikidata_find(a.name)
        elif a.cmd == "wd-sparql":
            r = sources.wikidata_sparql(a.query)
        elif a.cmd == "page":
            r = sources.page_text(a.url, a.links, a.max_chars, a.match,
                                  dict(kv.split("=", 1) for kv in a.post) if a.post is not None else None)
        elif a.cmd == "tanda":
            r = asistido.tanda(a.slug, a.cerrar)
        elif a.cmd == "navegador":
            r = asistido.navegador()
        elif a.cmd == "hoja-visita":
            r = asistido.hoja_visita(a.archivo)
        elif a.cmd == "solicitud-rc":
            r = asistido.solicitud_rc(a.slug, a.persona, a.tipo, a.municipio, a.fecha, a.conyuge, a.tomo, a.folio,
                                      a.seccion, a.oficina)
        elif a.cmd == "propuestas":
            r = informe_gramps.propuestas(a.arbol)
        elif a.cmd == "informe-gramps":
            r = informe_gramps.informe(a.arbol)
        elif a.cmd == "lectura-banco":
            r = lectura.banco(a.arbol, a.n, a.semilla)
        elif a.cmd == "lectura-puntuar":
            r = lectura.puntuar(a.arbol)
        elif a.cmd == "calibracion-proponer":
            r = calibracion.proponer(a.arbol, a.generaciones, a.n, a.semilla, a.desde, a.hasta, a.region)
        elif a.cmd == "calibracion-ocultar":
            r = calibracion.ocultar(a.arbol, a.opcion)
        elif a.cmd == "calibracion-revelar":
            r = calibracion.revelar(a.arbol)
        elif a.cmd == "nomenclator":
            if a.validar:
                r = nomenclator.validar()
            elif a.arbol:
                r = nomenclator.arbol(a.arbol, a.emparejar, tuple(a.asignar) if a.asignar else None)
            elif a.lugar:
                r = nomenclator.buscar(a.lugar, a.anio)
            else:
                ap.error("nomenclator: indica un lugar, --arbol o --validar")
        elif a.cmd == "fetch":
            r = sources.fetch_to_project(a.url, a.project, a.name)
        else:
            ap.error(a.cmd)
    except SourceError as e:
        msg = ocultar_rutas(str(e))
        print(msg if msg.split(":")[0] in PREFIJOS else f"ERROR: {msg}", file=sys.stderr)
        return 2
    out(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
