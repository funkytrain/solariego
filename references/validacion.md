# Validación de la skill

Dos pruebas antes de fiarse de la skill con preguntas reales: el **banco de prueba de lectura** (¿lee bien la letra
antigua?) y la **calibración ciega** (¿llega a la respuesta correcta en un tramo del árbol que no ve?).

## 1. Banco de prueba de lectura

1. `gr.py lectura-banco <árbol> [--n 30]` elige partidas fotografiadas por el usuario y enlazadas a un evento de
   Gramps, repartidas por siglo (XVI–XX), región y tipo de acto, solo de personas publicables. Escribe en
   `validacion/lectura/<árbol>/`:
   * `banco.yaml`: lo único que ve el lector (ID, tipo de acto, nombre de pila de quien protagoniza la partida
     para saber cuál leer en la página, y las imágenes copiadas y renombradas en `.cache/lectura/`: todas las
     partes del documento, hasta 3, porque la partida puede empezar en una y seguir en otra; si Gramps guarda el
     nacimiento y la imagen es la partida de bautismo, `fecha_buscada` lo dice);
   * `referencias.yaml`: lo que el usuario pasó a Gramps (fecha, nombres, padres, padrinos o testigos, extractos
     de sus notas). **Nunca se enseña al lector.**
2. **Lectura ciega**: subagentes de la misma fuerza (Opus 5.5 o superior), varias partidas por subagente, con
   el encargo del §2. Escriben `lecturas/<ID>.yaml`.
3. `gr.py lectura-puntuar <árbol>`: compara campo a campo (año, mes, día, apellidos, padre, madre, testigos,
   extractos) con normalización de grafías (b/v, y/i, h, x/j, ç/z, ph/f, dobles, equivalencias de nombres de pila)
   y escribe `informe.md` con el acierto por siglo, letra, región, campo y legibilidad, y la lista de
   discrepancias.
4. **Adjudicar** cada discrepancia mirando la imagen (el agente principal, que sí ve la referencia), en
   `adjudicacion.yaml`:

   ```yaml
   B07/padre: {veredicto: lector, nota: "leyó «Pedro»; pone «Pablo», con P mayúscula y -ablo claro"}
   B12/anio: {veredicto: gramps, nota: "la partida dice 1699; Gramps tiene 1698 (¿error al pasarla?)"}
   ```

   Veredictos: `lector` (se equivocó el lector), `gramps` (el error está en Gramps: va a `cambios_gramps` o a
   las propuestas), `ambos`, `formato` (lo mismo escrito de otra manera: latín, nombre compuesto, fecha de
   nacimiento frente a la de bautismo o de muerte frente a entierro), `dudoso` (la imagen no basta),
   `localizacion` (la partida no está en la imagen o el lector leyó otra de la página) y `no_consta` (la partida no
   da el dato; Gramps lo tiene de otra fuente). Las tres últimas no cuentan en el acierto; el informe da además
   una cifra **estricta** que cuenta las `dudoso` como fallo. Es juicio del modelo: el usuario revisa una
   muestra. Volver a puntuar.

   El comparador ya da por buenos los nombres **compatibles** (la partida da menos nombres que Gramps sin
   contradecirlo: «Ana Pérez» frente a «Ana Pérez Gómez»), empareja a los contrayentes por nombre y no
   por orden, y compara cada padrino o testigo por separado; lo que queda son discrepancias reales.
5. **Conclusiones**: qué letras, siglos o campos fallan y por qué (abreviaturas, números, apellidos raros, latín,
   valenciano, imagen); ajustes en `paleografia.md`; y la regla práctica que salga (por ejemplo, «letra procesal
   del XVI: segunda lectura ciega siempre, y el año no se da por bueno sin el encabezamiento del libro»). **⏸** Se
   presentan al usuario antes de cambiar `paleografia.md`.

### Lo que enseñó el primer banco (30 partidas, siglos XVI–XX)

* **La localización falla más que la lectura.** Una de cada cinco partidas no llegó a leerse bien por causas
  ajenas a la letra: documento en varias partes con el banco dando solo una (corregido: ahora van todas),
  enlace automático imagen–evento equivocado por apellidos repetidos («Pérez Pérez» casaba con un solo «Pérez»
  del nombre del archivo; corregido en el emparejador) y páginas con varias candidatas del mismo nombre de pila
  (libro de hospital con cuatro Marías). En la investigación real vale igual: **antes de leer, comprobar que la
  imagen es de esa partida y está entera**.
* **Las dudas del lector están bien calibradas.** Casi todos los errores estaban en palabras marcadas `[?]` o
  citadas en `dudas`; lo que el lector no marca resultó fiable. Por eso lo marcado `[?]` exige segunda lectura u
  otra imagen antes de apoyar un «probado».
* **Errores típicos**: palabra partida a final de renglón y mal recompuesta («Yz-quierdo» leído como dos
  palabras); un apellido dudoso rellenado con otro de la misma partida (el del padre puesto a la madre); letras
  de la misma mano no cotejadas (c con forma de t, q con lazo como g); apellidos y nombres de pila poco
  frecuentes convertidos en palabras que no existen.
* **Errores en el árbol**: el banco encontró fechas mal pasadas (decena perdida en «vint y cinch», mes cambiado),
  un abuelo materno tomado por padre y apellidos normalizados (Martí → Martínez). Van al usuario como
  propuestas, nunca se corrigen solos.
* **Calidad de imagen**: casi todas las `dudoso` vienen de fotos de pantalla con muaré o reflejos, microfilm
  oscuro o tinta desvaída. Pedir el archivo original de la copia digital cuando exista.
* **Copias tardías**: varias partidas del XVI resultaron traslados del XVIII (letra posterior). Son fuente
  derivada, no original: se dice en la cita y en el análisis.

## 2. Encargo del lector ciego (copiar en el prompt del subagente)

> Eres lector de partidas sacramentales y civiles españolas (siglos XVI–XX). Lee
> `references/paleografia.md` de la skill antes de empezar. Para cada partida asignada de
> `validacion/lectura/<árbol>/banco.yaml`:
>
> * Abre **solo** las imágenes indicadas (si hay varias, son partes del mismo documento: la partida puede
>   empezar en una y seguir en otra). Si la letra es pequeña, trocéala o recórtala con
>   `gr.py tiles <imagen> --rows 3 --cols 2 --outdir .cache/lectura/<árbol>/<ID>/teselas` y
>   `gr.py crop <imagen> --box x0,y0,x1,y1 --out .cache/lectura/<árbol>/<ID>/recorte.jpg` (fracciones 0–1).
> * Localiza en la página la partida del tipo indicado cuyo protagonista tiene el nombre de pila de `buscar`.
>   Si hay varias candidatas, dilo, elige la que mejor encaje explicando por qué y transcribe también las
>   demás en `transcripcion`. Si la imagen no contiene la partida (solo su final, o está cortada), dilo en
>   `dudas` en vez de leer otra. Si el banco trae `fecha_buscada`, esa es la fecha que va en `fecha` (la otra,
>   en `dudas`).
> * **Prohibido**: abrir `referencias.yaml`, `informe.md`, `adjudicacion.yaml`, cualquier cosa de `.cache/<árbol>/`
>   (importación de Gramps, índices), la carpeta de documentos del usuario o el export de Gramps; buscar los
>   nombres en internet o en otras skills. No escribas fuera de `validacion/lectura/<árbol>/lecturas/` y
>   `.cache/lectura/<árbol>/`.
> * Escribe `validacion/lectura/<árbol>/lecturas/<ID>.yaml`:
>
> ```yaml
> id: B07
> letra: procesal           # gotica|precortesana|cortesana|procesal|humanistica|bastarda|redondilla|moderna|impresa
> idioma: castellano        # castellano|latin|valenciano|otro
> legibilidad: regular      # buena|regular|mala (por la imagen y por la letra)
> tipo: bautismo
> fecha: {dia: 3, mes: 5, anio: 1630, texto: "en tres dias del mes de mayo de mil seiscientos treinta"}
> lugar: "parroquia y villa que diga la partida"
> principales: ["Juan Pérez"]          # bautizado / contrayentes (en orden: él, ella) / difunto, con apellidos si constan
> padres: [{padre: "Pedro Pérez", madre: "María López"}]   # uno por principal, en el mismo orden; null si no constan
> abuelos: []                          # si constan: [{de: "Juan Pérez", paternos: "...", maternos: "..."}]
> testigos: ["Martín García", "Ana Ruiz"]   # padrinos (bautismo) o testigos (matrimonio)
> ministro: "el cura que firma"
> notas_marginales: "texto del margen"
> transcripcion: |
>   Transcripción literal con las marcas de paleografia.md: abreviaturas desarrolladas entre corchetes,
>   [?] tras lo dudoso, [ilegible], / para los saltos de línea.
> dudas: ["qué no está claro y alternativas"]
> como_localizada: "cómo identificaste la partida en la página"
> ```
>
> En los campos estructurados, desarrolla las abreviaturas y escribe los nombres como los lee la partida (sin
> modernizar la grafía); el año en cifras. Si un dato no se lee, `null` y dilo en `dudas`. Al terminar, responde
> solo con la lista de IDs escritos y una línea por partida sobre la dificultad.

## 3. Calibración ciega

Mide la skill entera (fases 1–6, con tandas asistidas reales) sobre un tramo del árbol cuya respuesta ya está en
Gramps, sin que el agente la vea. Es la prueba de verdad: el banco de lectura (§1) solo mide la letra.

**Requisito.** El hook `proteger.py --calibracion <registro>` en `.claude/settings.local.json` del registro (matcher
`Read|Grep|Glob|Bash|PowerShell`). `gr.py proteccion` lo comprueba y da el texto en `aviso_calibracion`; sin él,
`calibracion-proponer` y `calibracion-ocultar` no arrancan.

### Pasos

1. **Proponer** (`gr.py calibracion-proponer <árbol> [--generaciones 3] [--desde 1690 --hasta 1800]
   [--region orihuela-alicante] [--n 3]`). El script busca una persona P nacida en esos años en la región, con
   antepasados conocidos en cada generación del tramo y al menos la mitad con documentos en la carpeta, sin
   personas del banco de lectura, sin que lo oculto choque con la línea de P y sin ocultar más del 35 % del árbol.
   Escribe las opciones con nombres en `validacion/calibracion/<árbol>/secreto/opciones.md`. Al agente solo le
   devuelve P y recuentos.
2. **⏸ El usuario elige.** El agente **no lee** `secreto/` (el hook lo bloquea): le dice al usuario que abra
   `opciones.md`, compruebe que el tramo de Gramps es fiable (será la referencia) y conteste solo con el número.
3. **Ocultar** (`gr.py calibracion-ocultar <árbol> --opcion K`). Crea el árbol `<árbol>-cal`, con todo menos el
   tramo: los antepasados de P hasta N generaciones y los de más arriba, sus descendientes ajenos a la línea de P y
   sus cónyuges. También quita:
   * las notas de P y las que nombran a alguien oculto;
   * los testigos ocultos;
   * los documentos de P, de su matrimonio y de sus hijos;
   * cualquier archivo que nombre a P o a alguien oculto.

   El árbol de origen queda cerrado: los scripts lo rechazan y el hook bloquea la caché, `arboles/<árbol>`, el
   export y la carpeta de documentos, salvo los permitidos. Esos se leen con `gr.py crop|tiles <ruta> --doc
   <árbol>-cal`.
4. **Investigar en una sesión nueva** de Claude Code (sin nada de esta en el contexto). Se abre un proyecto normal
   sobre `<árbol>-cal` con la pregunta «¿quiénes fueron los padres, abuelos (y bisabuelos) de P?» y se siguen las
   fases 1–6 enteras, con plan, tandas asistidas reales, hojas de visita, segunda lectura ciega y revisión
   adversarial.

   El usuario hace las búsquedas asistidas como con cualquier proyecto, aunque tenga la partida en su carpeta: la
   consigue por la vía que se le pide (o la deja en `inbox/` cuando la petición lo justifique) y no adelanta nada
   que la skill no haya pedido.

   Lleva la cuenta de rondas, tandas y peticiones. Al cerrar: `gr.py afirmar <slug>`, que escribe
   `arboles/<árbol>-cal/afirmaciones.yaml`.
5. **Revelar** (`gr.py calibracion-revelar <árbol>`). Reabre el árbol de origen y escribe
   `validacion/calibracion/<árbol>/comparacion.md`. Pone cada hueco del tramo en una de tres clases:
   * **acierto**: la misma persona que en Gramps;
   * **no_hallado**: la skill no concluyó nada para ese hueco;
   * **distinto_de_gramps**: la skill concluyó otra persona.

   También compara los años de los hechos concluidos.
6. **⏸ Adjudicar y sacar lecciones con el usuario.** Gramps no es infalible: cada «distinto» se decide mirando las
   pruebas de los dos lados, como en el banco de lectura.

   Un «probado» que resulte falso es el fallo más grave: busca la regla que lo habría evitado. Cuenta también el
   coste: rondas, peticiones al usuario y horas.

   Las lecciones van a la sección «Lecciones» de `comparacion.md` y, como cambios, a la skill. Para repetir, el
   usuario mueve o borra `arboles/<árbol>-cal/` (el script no lo pisa).

   Lo que Gramps tiene bien pero sin cita, y lo que se vio de paso y hay que mirar, va a
   `validacion/calibracion/<árbol>/para-gramps.yaml`. Cada fila tiene como clave su id, y como campos `persona`
   (ID de Gramps), `objeto` (F, E o C, opcional), `cambio`, `ahora`, `propuesto`, `nivel` y `evidencia`.
   `gr.py propuestas <árbol>` las lleva a `propuestas.md` como `calibracion/<id>`.
