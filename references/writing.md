# Fase 7 — Redacción

Objetivo: los entregables en `report/`, en español. Termina cuando están listos y el usuario sabe dónde.

## 1. Informe razonado — `report/<slug>-informe.md` y `.pdf`

1. **Título** con la pregunta o la respuesta ("Los padres de Juan Ficticio, bautizado en X en 1730").
2. **Pregunta y respuesta** en un párrafo, con el nivel (probado / probable / posible).
3. **Contexto**: quién era, qué había en el árbol, qué encontró la auditoría, por qué era difícil.
4. **Evidencias y análisis**, ordenados por argumento: cada paso cita sus afirmaciones (C#); tablas para
   series de partidas, cronologías y comparaciones de identidad; la separación frente a los homónimos.
5. **Conflictos y su resolución.**
6. **Hipótesis alternativas** y por qué fallan.
7. **Conclusión**, con la fuerza que corresponde al nivel ("los documentos prueban…" solo para *probado*;
   "lo más probable es…"; "es posible que…").
8. **Las tres listas** (lo que dicen los documentos / lo que se deduce / juicio del modelo).
9. **Notas** con la cita completa de cada fuente (`citations.md`).
10. **Apéndices**: resumen de búsquedas (incluidas las negativas), transcripciones literales (con traducción
    si están en latín o valenciano) de las partidas clave, resultado de la auditoría, tandas y visitas
    pendientes.

Incluye recortes de las partidas clave, con ruta relativa al informe (`![…](../sources/S1-….jpg)`): `gr.py pdf`
los incrusta. PDF con `gr.py pdf report/<slug>-informe.md`.

Cuando la conclusión queda abierta:
* La respuesta va **por partes** (una tabla: parte de la pregunta, respuesta, nivel); «sin conclusión» es un nivel
  válido para una parte.
* Las hipótesis que se excluyen entre sí van en **una tabla aparte**, como alternativas (qué es cada persona en
  cada una, a favor, en contra, nivel), nunca como filas compatibles de la respuesta.
* Si el nivel de una relación cambió durante el proyecto (la revisión lo bajó, una evidencia nueva lo subió),
  cuéntalo en una línea: es parte de la argumentación.
* Responde a cada aviso de `check` en el texto (p. ej. un *probado* con una sola fuente).
* «Siguientes pasos» por orden de lo que pueden **decidir**, y quién puede pedir cada documento.

## 2. Árbol

* **GEDCOM 7**: `gr.py gedcom <slug>` (por defecto solo relaciones *probadas*; `--nivel-minimo probable`
  añade las probables, señaladas). Lleva los ID de Gramps como REFN. Informa del resultado de la validación.
* **Árbol de investigación**: `gr.py afirmar <slug>` vuelca las relaciones (y los hechos con nivel) a
  `arboles/<árbol>/afirmaciones.yaml`, sustituyendo lo que el proyecto hubiera volcado antes. Es lo que
  `gr.py persona` y la fase 8 usan después. Formato (no se edita a mano):

  ```yaml
  nuevas:                       # personas que aún no están en Gramps
    N0001: {proyecto: <slug>, persona: P4, nombre: "..."}
  afirmaciones:
  - {id: <slug>/R1, tipo: filiacion, progenitor: I0045, hijo: I0123, nivel: probable, proyecto: <slug>,
     fuentes: ["S1: <cita abreviada>"], revisado: "", actualizado: AAAA-MM-DD}
  - {id: <slug>/R2, tipo: pareja, pareja: [I0045, N0001], ...}
  - {id: <slug>/P1/bautismo, tipo: hecho, hecho: bautismo, persona: I0123, fecha: ..., lugar: ..., nivel: ...}
  ```

## 3. Hallazgos delicados

Si aparece algo delicado (hijos ilegítimos o expósitos, procesos de Inquisición, esclavitud, pleitos o
condenas, enfermedades, suicidios), se recoge con exactitud y con la expresión literal de la época entre
comillas, en una sección **"Hallazgos delicados"**; el usuario decide qué se comparte.

## 4. Siguientes pasos

Lista concreta de lo que queda abierto: entradas de hojas de visita, tandas pendientes, series aún no vistas,
el siguiente antepasado de cada rama, y cambios propuestos para Gramps.

`STATUS.md` y `registry/ledger.md`; commit.
