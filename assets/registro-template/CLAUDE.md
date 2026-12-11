# Registro de solariego

Registro de la skill `solariego` (investigación genealógica en España, 1563–1925). Para cualquier
investigación aquí, carga esa skill y síguela. Al retomar un proyecto, lee primero `projects/<slug>/STATUS.md`.

- Python: `{{PYTHON}} -I "{{GR}}" ...` (venv propio del registro; dependencias en `requirements.txt` de la skill).
- **Rutas de solo lectura:** el export de Gramps, la carpeta de documentos, GenHelper y las demás que declaren los
  `arboles/*/config.local.yaml`. Nunca se escribe, mueve ni borra nada en ellas, ni con herramientas ni con la consola.
  Hay tres capas (guarda de los scripts, reglas deny y hook de consola). Tras crear un árbol o cambiar una ruta:
  `gr.py proteccion --aplicar` y después `gr.py proteccion --probar`, y corrige lo que diga.
- GenHelper es un conector opcional de solo lectura: nunca su write-back.
- Gramps es el maestro: la skill solo **propone** cambios; el usuario los aplica.
- Privacidad: nacidos hace < 100 años sin defunción = privados. Nada de vivos en consultas externas ni en lo que
  se sube a git; lo que los contiene vive en `.cache/` o en `config.local.yaml`.
- Nunca se suben `.venv/`, `.cache/`, `.secrets/`, `config.local.yaml` ni originales grandes de `projects/*/downloads/`.
- Todo en español; transcripciones literales en el idioma original.
