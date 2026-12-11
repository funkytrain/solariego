# Fase 6 — Verificación

Objetivo: una conclusión que ha resistido un intento serio de romperla. Termina con `gr.py check` limpio y cada
relación *probada* con su entrada `revisado:` y la segunda lectura ciega de sus fuentes.

## 1. Segunda lectura ciega

Para toda fuente transcrita que sostenga una relación *probada*, y para toda fuente en letra **procesal** que
sostenga una *probable*:

1. Un subagente de la misma fuerza (Opus 5.5 o superior), contexto nuevo. Recibe **solo** el recorte (o los
   recortes) de la partida, la indicación del tipo de documento y la época. No recibe la transcripción, ni los
   nombres esperados, ni la pregunta.
2. Devuelve su transcripción literal con las mismas normas (`search.md` §6) y una lista de lecturas dudosas.
3. Compara campo a campo: nombres, apellidos, fechas, lugares, palabras de parentesco, notas marginales.
   * coinciden → `lectura_ciega: {fecha, lector: subagente, resultado: coincide}`;
   * difieren y se resuelve (tercer recorte más ampliado, otra aparición de la misma palabra en el folio, la
     misma mano en otra partida) → `difiere_resuelta` con la explicación en `notas`;
   * difieren y no se resuelve → `difiere`: la relación baja de nivel o se pide otra imagen (tanda o visita).

## 2. Revisión adversarial

Un subagente de la misma fuerza con contexto nuevo. Recibe la pregunta, `evidence.yaml`, `sources/`
(imágenes y transcripciones), `analysis/` (incluida la auditoría) y el registro de búsquedas. No recibe tu
respuesta preferida como cosa hecha. Su encargo, en este orden:

1. **Releer él mismo las imágenes clave** e informar de cualquier lectura distinta de la transcripción.
2. **Construir la hipótesis rival más fuerte** (un homónimo, un primo con el mismo nombre del abuelo, un
   segundo matrimonio, un padrastro, un expósito prohijado, un error del índice o de la cita en Gramps) y
   probarla contra cada afirmación.
3. **Revisar la búsqueda**: qué tipos de registro de `registros-espana.md` para ese lugar y época no se han
   consultado y si alguno podría cambiar la conclusión (sobre todo el **expediente matrimonial** si alguien era
   de otra diócesis, y los actos de **hijos y nietos** como otros informantes); si la auditoría dejó dudas que
   la conclusión ignora.
4. **Revisar cada paso**: ¿cada eslabón se apoya en una afirmación o se da por supuesto? ¿Tiene alguna relación
   más nivel que el eslabón del que depende? ¿Se cierra una hipótesis emparejando nombres en índices sin edad?
   ¿Pesan demasiado fuentes derivadas, notas del árbol o informantes indeterminados? ¿Está justificada la
   evidencia negativa, con la cobertura del índice? ¿Hay compadrazgo presentado como si fuera prueba directa?
   Lista de errores frecuentes: `analysis.md`, «Errores que la revisión adversarial suele encontrar».
5. **Veredicto por relación**: confirmar el nivel, bajarlo o marcarla descartada, con razones.

Responde a cada objeción: corrige la evidencia o el análisis, haz las búsquedas que pida (vuelta a la fase 4
si hace falta) o explica por escrito por qué no se sostiene. Un desacuerdo que no se resuelve baja el nivel.
Anota el resultado en `revisado:` (fecha, veredicto, una línea) y guarda la revisión en
`analysis/revision-AAAA-MM-DD.md`. Si después una evidencia nueva vuelve a subir un nivel que la revisión
bajó, dilo en `revisado:` y en una adenda de la revisión: qué evidencia nueva es y por qué no es volver al
razonamiento que se objetó.

La revisión adversarial juzga la **conclusión**. Las vías que nadie abrió se miran aparte:

**Revisión de la estrategia**, antes del informe, en `analysis/estrategia.md` (media página):

1. **Pistas**: cada una de `pistas:`, ¿explicada o investigada? Relee además los padrinos y testigos como si fuera la
   primera vez: ¿qué tienen de raro?
2. **Preguntas aparcadas**: ¿alguna puede ser el camino a la principal?
3. **Condición social**: los fondos de `registros-espana.md` §6.1, ¿se han mirado?
4. **Material que ya está en la carpeta del usuario** y no se ha leído: PDF, revistas, libros (`gr.py doc-grep`).
5. **Si hubiera que empezar hoy**, ¿por dónde? Si la respuesta no es lo que se hizo, hazlo antes de escribir.

Cada hueco acaba en «se hace ahora», «queda propuesto al usuario» o «no merece la pena, porque…».

## 3. Comprobaciones mecánicas

`gr.py check <slug>` sin errores: cada fuente citada y guardada; *probado* y *probable* con fuente guardada
sólida; ningún conflicto sin resolver debajo; segunda lectura donde se exige; nada de comentarios de IA como
evidencia; nadie posiblemente vivo ni privado en Gramps. Lee los avisos y responde a cada uno en la
argumentación (p. ej. "probado con una sola fuente" exige una justificación expresa).

## 4. Las tres listas

Prepara, por pregunta, las tres listas que lleva todo informe:

1. **Lo que dicen los documentos**: cada punto con su afirmación y su cita.
2. **Lo que se deduce**: cada paso, citando las afirmaciones que usa.
3. **Solo juicio del modelo**: lecturas difíciles (con las dos lecturas), argumentos de verosimilitud, y lo
   que la revisión adversarial no pudo confirmar por su cuenta.

`STATUS.md`; commit.
