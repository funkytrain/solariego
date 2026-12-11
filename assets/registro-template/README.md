# Registro de genealogía (España)

Registro de la skill [`solariego`](https://github.com/funkytrain/solariego). Aquí viven
tus árboles y tus proyectos; la skill está en `~/.claude/skills/solariego/`.

- `arboles/<árbol>/`: un árbol por persona o familia, nunca mezclados.
  - `config.local.yaml` (no se sube): dónde están el export de Gramps, la carpeta de documentos y GenHelper.
  - `afirmaciones.yaml`: árbol de investigación (hechos y relaciones con nivel y evidencias).
  - `propuestas/`: cambios propuestos para Gramps. Los aplicas tú.
- `projects/<slug>/`: una pregunta de investigación. Empieza por su `STATUS.md`.
- `visitas/<archivo>.md`: hojas de visita acumuladas por archivo.
- `drafts/`: solicitudes y mensajes para que los envíes tú.
- `registry/ledger.md`: todas las preguntas y su resultado.
- `validacion/`: banco de lectura y calibración ciega.
- `.cache/`, `.secrets/`, `.venv/` (no se suben).

Las carpetas del usuario (export de Gramps, documentos, GenHelper) son de solo lectura para la skill.
`gr.py proteccion --probar` comprueba que lo siguen siendo.
