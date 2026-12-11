# Fase 8 — Vuelta a Gramps y compartir

Objetivo: que lo averiguado llegue al árbol del usuario **por su mano**, y borradores para compartir si lo
pide. Nunca se modifica el export de Gramps ni la carpeta de documentos; nunca se publica, envía ni sube nada
fuera del registro.

## 1. Propuestas para Gramps

Gramps es el maestro. La skill **propone**; el usuario aplica cada cambio y decide.

Detalle en `gramps.md`.

1. `gr.py afirmar <slug>` (si no se hizo en la fase 7) para que `afirmaciones.yaml` tenga las conclusiones.
2. Los cambios concretos de la auditoría y del análisis (fecha mal pasada, folio, cita enlazada a quien no
   es) van en `cambios_gramps` de `evidence.yaml`, con su evidencia; `gr.py check`.
3. `gr.py propuestas <árbol>` → `arboles/<árbol>/propuestas/propuestas.md`, por persona: ID de Gramps (o
   N#### si es nueva), qué cambiar, lo que hay ahora, lo propuesto, nivel y evidencia (S# con su cita, para
   crear la cita en Gramps con libro y folio). Las relaciones *posibles* van, si acaso, como nota.
4. La limpieza general (confianza de las citas, jerarquía de lugares, fuentes y repositorios):
   `gr.py informe-gramps <árbol>` → `informe-gramps.xlsx`, con su columna «Aplicado».
5. Resume en el chat, en español, lo pendiente (primero Conflicto y Revisar). **El usuario decide y aplica.**
6. Tras la siguiente exportación, `gr.py arbol-importar` y las dos órdenes de nuevo: lo aplicado desaparece;
   lo no aplicado queda pendiente, sin insistir.

## 2. Compartir (solo si el usuario lo pide)

Condiciones previas:

1. `gr.py check` limpio y la conclusión ha pasado la fase 6.
2. **Ninguna persona viva** nombrada ni identificable en lo que vaya a otros (árboles en línea solo con
   fallecidos; los vivos, privados u omitidos).
3. El usuario ha leído "Hallazgos delicados" y decidido qué se comparte.
4. La redacción corresponde al nivel.

Destinos posibles (borradores en `report/publicar/`):

* **Informe para la familia**: el propio PDF.
* **Árboles en línea** (FamilySearch, Geneanet, WikiTree, MyHeritage): datos a introducir o corregir, persona
  por persona, con las citas; el usuario edita con su cuenta.
* **Archivos o parroquias que ayudaron**: nota de agradecimiento con el resultado, si el usuario quiere.
* **Revistas o sociedades de genealogía e historia local** (resultados de interés general): adaptar el
  informe a sus normas (búscalas y cita la URL); afirmar solo "no publicado en las fuentes consultadas".
* **Mención de la ayuda de IA**: si el usuario lo decide, decir con claridad en lo que se publique que la
  investigación se hizo con una herramienta de IA y que los documentos están citados para comprobarlos.

Guía en `report/publicar/GUIA.md`: pasos por destino, qué cuenta hace falta, qué pegar o adjuntar, qué
comprobar y qué pasos no tienen vuelta atrás.
