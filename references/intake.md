# Fase 1 — Importación y elección

Objetivo: el árbol importado y al día, el material del usuario indexado, una lista de preguntas candidatas y
**una pregunta elegida por el usuario**, anclada en un proyecto. Termina cuando el usuario elige.

## 1. El árbol

1. ¿Existe ya en el registro? `arboles/<árbol>/config.local.yaml`. Si no (árbol nuevo, o árbol de un tercero:
   entrada B), créalo con el usuario:
   `gr.py arbol-nuevo <árbol> --export <archivo .gramps> [--documentos <carpeta>] [--excluir <subcarpeta>]`
   y comprueba la protección: `gr.py proteccion --probar`. Un GEDCOM no se importa: que el usuario lo abra en Gramps y lo
   exporte como Gramps XML. Las rutas del export y de los documentos son de
   **solo lectura**: nunca se escribe, mueve ni borra nada en ellas.
   **Alias de carpetas.** Mira los nombres de las carpetas de documentos (los de primer nivel, sobre todo): si alguno
   lleva el nombre de una persona viva («ARBOL DE FULANO DE TAL»), declara en `config.local.yaml`
   `alias_carpetas: {"ARBOL DE FULANO DE TAL": "[carpeta del dueño]"}` (o `alias_carpetas: {}` si ninguno lo lleva;
   `check` lo recuerda mientras falte). Desde entonces `gr.py` enseña y escribe en el registro solo el alias, y las
   órdenes que reciben una ruta (`crop`/`tiles --doc`, `medios --carpeta`, `--confirmar`) lo aceptan. Copia las rutas
   tal como las da `gr.py`; `check` da error si el nombre real aparece en un archivo del proyecto, y avisa si aparece
   el nombre completo de una persona privada de Gramps.
2. **Importar** (siempre al empezar una sesión de trabajo si el usuario ha tocado Gramps):
   `gr.py arbol-importar <árbol>`. Lee el informe de diferencias con la importación anterior: personas o
   relaciones nuevas o cambiadas pueden afectar a proyectos abiertos (revisa su `STATUS.md`).
3. **Índice de documentos** si hay carpeta de documentos: `gr.py medios-indexar <árbol>`. Las sugerencias y
   los no emparejados no son enlaces: un archivo solo cuenta como de una persona si está en estado
   `automatico` o `confirmado` (`gr.py medios <árbol> --confirmar RUTA ID|no` guarda lo que decida el usuario).
4. Un registro puede tener varios árboles: **nunca se mezclan**. Si una persona aparece en dos árboles, se
   anota en `arboles/<árbol>/coincidencias.md` de ambos; no se fusiona nada.

## 2. Qué sabemos y qué falta

Antes de proponer preguntas, mira el árbol con las herramientas:

* `gr.py linea <árbol> <ID> --gen N`: antepasados con el estado de la filiación (con cita de bautismo, solo
  otras citas, sin cita) y banderas de notas (identificación por índice, duda, IA, árbol ajeno…).
* `gr.py notas <árbol> --categoria duda|identificacion_indice|razonamiento`: lo que el propio usuario dejó
  dudoso o decidió con un índice. Son **hipótesis**, y los primeros objetivos de auditoría.
* `gr.py medios <árbol> --estado sin_emparejar` y la clase `pendiente` del índice (carpetas tipo "por
  corroborar", "dudas", "por añadir"): material que el usuario aún no ha encajado.
* Si hay GenHelper: `gr.py genhelper <árbol> extremos` (antepasados sin padres, con una viabilidad
  orientativa) e `inconsistencias` (edades imposibles, fechas cruzadas). Sus resultados son pistas.

## 3. Privacidad

* Solo se investiga a personas **fallecidas o presuntamente fallecidas** (campo `privacidad` de la ficha:
  nacidos hace menos de 100 años sin defunción, o sin ninguna fecha, son privados). Es la política de la
  skill, no una norma legal.
* La persona raíz de una línea puede ser el propio usuario o un pariente vivo: se usa solo para recorrer el
  árbol; nada de ella sale del registro ni entra en una consulta externa ni en un archivo que se suba.
* Entrada B (árbol de un tercero): el usuario confirma que el dueño del árbol está de acuerdo con la
  investigación; sus parientes vivos tienen la misma protección que los del usuario.

## 4. Proponer preguntas

Cada pregunta debe poder responderse con documentos y estar anclada en tiempo, lugar e ID de Gramps:

* "¿Quiénes eran los padres de Juan Ficticio (I0123), casado en X en 1755?"
* "¿Es correcta la identificación por índice de María Inventada (I0456) como hija de I0457?"
* "¿De dónde procedía Pedro Ficticio (I0789), que aparece en X desde 1740 sin bautismo conocido?"

Propón 3–6 candidatas, ordenadas, con una línea cada una sobre por qué (dónde está el hueco, qué material
hay ya, qué parte sería autónoma y cuál dependería de tandas o visitas). Señala las que se apoyan en una
identificación por índice o en una duda anotada: suele convenir auditarlas antes de investigar más arriba.
El usuario elige.

## 5. Crear el proyecto

Con el sí del usuario: `gr.py new <slug> --arbol <árbol> --titulo "..." [--entrada B]`. Rellena en
`STATUS.md` la pregunta, la línea afectada y los datos de partida (marcados "declarado, sin verificar");
en `evidence.yaml` la pregunta (Q1) y las personas con su ID de Gramps; añade la fila a
`registry/ledger.md`; commit.
