# Paleografía: leer partidas españolas, 1563–1925

Para transcribir partidas sacramentales, protocolos y padrones en castellano, latín y valenciano. Lo que una
conclusión necesita de una lectura se marca en `evidence.yaml` (campo de lectura y confianza por dato); las
reglas de segunda lectura ciega están en `verification.md`. Lo marcado **(SIN VERIFICAR)** es conocimiento
general no comprobado en una fuente durante la construcción de la skill: úsalo como guía de lectura, no como
dato citado.

## 1. Método (siempre igual)

0. **¿Es esta la partida y está entera?** Antes de leer: si el archivo es una parte («… 1581 2.jpg»), busca las
   demás; si la partida se corta al pie o empieza a media página, la otra mitad está en la página vecina; si hay
   varias candidatas con el mismo nombre de pila, identifícala con lo que ya se sabe (fecha aproximada, padres)
   y dilo. Una imagen mal enlazada o incompleta produce lecturas «correctas» de la partida equivocada. Si es una
   foto de pantalla con muaré o reflejos, pide al usuario el archivo original de la copia digital.
1. **Imagen entera primero.** Mira la página completa (`gr.py tiles`) para saber dónde empieza y acaba la
   partida, si hay notas marginales, tachados o partidas añadidas después, y qué mano escribe.
2. **Recorta y amplía** cada partida (`gr.py crop --box …`, ancho 1800–2400 px). Lee renglón a renglón.
3. **Lee varias partidas del mismo libro y la misma mano** antes de la que importa: el alfabeto de cada escribiente
   (cómo hace la *d*, la *s*, el 5, el 7) se aprende en las partidas vecinas, y las fórmulas se repiten, así que
   lo que no se lee en una se lee en otra.
4. **Transcripción literal** (grafía, mayúsculas, puntuación y saltos de línea del original), con estas marcas:

   | Marca | Significado |
   |---|---|
   | `dho [dicho]` | abreviatura y su desarrollo entre corchetes (o solo el desarrollo, entre corchetes, si está claro: `d[ic]ho`) |
   | `[?]` tras una palabra | lectura dudosa de esa palabra |
   | `[ilegible]`, `[ilegible, 2 palabras]` | no se lee; nunca rellenes por plausibilidad |
   | `[roto]`, `[mancha]`, `[cosido]` | daño material |
   | `<texto>` | tachado en el original |
   | `{texto}` | añadido entre líneas o al margen (di dónde) |
   | `(sic)` | así en el original, cuando parece error |

   **Cotejo dentro de la página**: antes de dar por leída una palabra dudosa, busca la misma palabra o las mismas
   letras en otro lugar de la página (un apellido que se repite, el mes en la partida vecina) y anótalo en las
   dudas («la c de esta mano parece t: *Gartia* = Garcia, como dos renglones arriba»).
5. **Extracto normalizado** aparte: nombres en forma actual, fecha en ISO, lugares identificados, cada dato con su
   confianza: **seguro / probable / dudoso**. El extracto nunca sustituye a la transcripción. Si la partida da dos
   fechas (nacimiento y bautismo, muerte y entierro), anota las dos y di cuál es cuál: Gramps suele guardar la
   de nacimiento o muerte, y confundirlas parece un error que no lo es.
5b. **Cotejo con un léxico de nombres**, siempre **después** de la lectura y nunca para hacerla: un nombre o
   apellido leído que no aparece en los apellidos y nombres de pila de la región o del árbol (y que no es una
   grafía conocida de uno de ellos) se marca `[?]` y se proponen los más cercanos («Afeanor» → ¿Nicanor?). La
   lectura no se cambia por el léxico: se vuelve a la imagen.
6. **Lo que decide la pregunta** (un nombre de padre, una fecha, un "natural de") se lee dos veces y, si va a
   sostener un *probado* o la letra es procesal, pasa a **segunda lectura ciega** por un subagente que solo ve el
   recorte. Las diferencias se resuelven mirando la imagen otra vez, no por mayoría.
7. **No "corrijas" el documento.** Si el cura escribió *Ysabel*, *Ximenez* o *Joseph*, eso se transcribe; la
   normalización va en el extracto.

## 2. Letras por época

| Letra | Época en registros | Rasgos | Dificultad |
|---|---|---|---|
| Gótica cursiva / precortesana | s. XV – principios del XVI | trazos angulosos, muchas abreviaturas | alta; rara en libros sacramentales |
| **Cortesana** | finales del XV – mediados del XVI | letras pequeñas y redondeadas, enlazadas "en rueda", abreviaturas abundantes | alta |
| **Procesal** | XVI – mediados del XVII (escribanos, algunos curas) | la cortesana degenerada: palabras encadenadas sin levantar la pluma, letras deformadas, la *s* y la *e* se confunden; peor cuanto más deprisa | **muy alta**: segunda lectura ciega obligatoria (`check` lo exige) |
| **Humanística / itálica** | desde mediados del XVI; dominante en el XVII | letras separadas, legibles, influencia italiana | media |
| **Bastarda española** | XVII–XVIII (la "letra española" de los manuales de caligrafía) | inclinada, regular, con astiles largos | baja–media |
| Redondilla / letra del XIX, inglesa | XIX–XX | muy legible; los formularios impresos del Registro Civil y de algunos libros parroquiales | baja (cuidado con las firmas y los añadidos) |

Las fechas son orientativas **(SIN VERIFICAR como cronología exacta)**: un cura rural del XVII puede escribir en
procesal y un escribano del XVI en humanística. Identifica la letra por los rasgos, no por el año.

## 3. Trampas de lectura (todas las épocas)

* **Mínimos**: *m, n, u, i* son palotes iguales; cuéntalos (*mina/nuina*, *Juan/Jnan*). La *i* a menudo sin punto.
* **s**: la *s* alta (ſ) parece una *f* sin travesaño; la *s* final puede ser una sigma o un rasgo que parece *z* o
  *8*. *ss* doble alta en interior de palabra.
* **u/v, i/j/y**: intercambiables (*vno* = uno, *Joseph*, *yglesia*, *Ysabel*). No indican nada.
* **b/v, c/z/ç, g/j/x, h**: grafía libre; *x* = sonido j (*Ximenez*, *Xixona*, *dixo*); *ç* = z (*Gonçalez*);
  la *h* aparece y desaparece (*Hernandez/Ernandez*, *ospital*).
* **Dobles consonantes y mayúsculas**: *ff*, *rr*, *R* a principio de palabra; mayúsculas sin regla.
* **e/c/t, n/u, a/o, d con lazo**: dependen de la mano; compáralas con palabras seguras del mismo escribiente.
* **Apellidos**: *de* + topónimo, partículas que van y vienen (*de la Torre/Latorre*), patronímicos (*Martínez*)
  que no prueban parentesco. En Navarra y el País Vasco, grafías vascas variables (*Echeverría/Etxeberria/
  Chaverri*).
* **Notas marginales**: confirmación, velación, defunción, dispensa, "partida duplicada", rectificaciones; a veces
  muy posteriores y de otra mano. Transcríbelas aparte y fecha la mano si puedes.
* **Partidas fuera de orden** o añadidas al pie: un "en dicho día" remite a la partida anterior, no a la fecha de
  arriba de la página.
* **Palabras partidas a final de renglón**, a veces sin guion: prueba a unir los trozos antes de leerlos como
  palabras sueltas (*Maria / yz quierdo* es *Yzquierdo*, no «yo Cuervo»). La *Y* inicial de *Yzquierdo, Ysabel,
  Ygnacio* engaña a menudo.
* **No contagies apellidos**: si un apellido no se lee, `[?]` y alternativas; nunca lo rellenes con otro de la
  misma partida (el del padre puesto a la madre es el error más tentador).
* **Letras de la mano que se parecen**: *c/t* en la humanística del XVII, *q/g* (ambas con lazo) en la letra del
  XIX, *z/j* en apellidos valencianos. Resuélvelas con el cotejo dentro de la página.

En el banco de prueba de la skill (30 partidas, XVI–XX) casi todos los errores del lector estaban en palabras que
él mismo había marcado `[?]`: **marca siempre la duda**, porque es la señal que separa lo fiable de lo que hay
que volver a leer.

## 4. Números y fechas

* **Años en letra** ("mil setecientos y treinta y quatro"), a veces con el número al margen. Si letra y cifra
  difieren, manda la letra y anota el conflicto.
* **Números compuestos en letra**: lee el número entero antes de pasarlo a cifras (*a vint, y cinch de Juliol* =
  25; *veinte y uno* = 21). Al pasarlo a cifras se pierde a menudo la decena; es uno de los errores que más
  aparecen en árboles ya hechos.
* **@** en los libros valencianos antiguos es la preposición *a* ante la fecha (*@ 12 de Maig*), no una cifra.
* **Cifras arábigas antiguas**: el 5 y el 7 cambian mucho de forma; el 4 puede parecer una *x* o un lazo; el 1 y
  el 7 se confunden. Aprende las cifras del escribiente con las fechas de las partidas vecinas, que van en orden.
* **Romanos**: en minúscula y con *j* final (*iij* = 3, *viij* = 8); *U* o un signo parecido entre cifras marca el
  millar en algunos documentos (*1U700*) **(SIN VERIFICAR la difusión)**.
* **Fechas por fiestas** ("día de San Juan", "víspera de Pascua de Resurrección"): conviértelas con un calendario
  litúrgico del año y deja la fórmula original en la transcripción.
* **Calendario gregoriano** desde octubre de 1582 en España (del 4 se pasó al 15 de octubre). Antes de 1582 las
  fechas son julianas.
* **Comienzo del año**: en documentos anteriores al XVI algunos lugares contaban desde Navidad o la Encarnación
  **(SIN VERIFICAR por reino y época)**; en partidas de finales de diciembre a marzo de esos siglos, comprueba el
  año con las partidas vecinas.
* **Edades**: "de edad de", "de hedad como de", "párvulo", "de pecho": siempre aproximadas.

## 5. Abreviaturas frecuentes

Desarrolla solo si estás seguro; si no, deja la abreviatura y márcala `[?]`.

| Abreviatura (formas) | Desarrollo |
|---|---|
| dho, dha, dhos, dhas; susodho | dicho, dicha…; susodicho |
| q, q̄, qe | que |
| p̄, pr, pa | por / para / per- / pre- (según contexto) |
| ntro, nra, nro | nuestro, nuestra |
| Sr, Sra, Sto, Sta, Ssmo | señor, señora, santo, santa, santísimo |
| D., Dn; Dª, Da | don; doña |
| vº, vzº, vez°; vºs | vecino; vecinos |
| natl, nat. | natural |
| legmo, lexmo, legma | legítimo, legítima |
| matrimº, matrimo | matrimonio |
| parrª, parrochl, parrl | parroquia, parroquial |
| Iglª, ygla | iglesia |
| feligs, feligreses | feligreses |
| pbro, presbro | presbítero |
| Lic., Ldo, Lizdo; Br; Dr | licenciado; bachiller; doctor |
| thente, tente | teniente (de cura) |
| difto, difta; q. (latín *quondam*) | difunto, difunta; ya fallecido |
| fho, fha | fecho, fecha |
| mrs, rs, ds | maravedís, reales, ducados |
| Xpo, Xpto, Xptiano, Xpoval | Cristo, cristiano, Cristóbal (la *X* es la ji griega) |
| Mª, Ma | María |
| Jph, Josph, Joseph | José |
| Fco, Franco, Fca | Francisco, Francisca |
| Anto, Anta | Antonio, Antonia |
| Pº | Pedro |
| Juº, Jn | Juan |
| Migl, Mel, Mnl | Miguel, Manuel |
| Bme, Bartme | Bartolomé |
| Ygno, Ygnº | Ignacio |
| Sevn, Sebn | Sebastián |
| Gpar | Gaspar |
| Thomas, Thereza | Tomás, Teresa |

Una raya o tilde sobre una palabra indica que falta algo (normalmente *n*, *m* o una sílaba): *tpo* = tiempo,
*ques* = quienes según contexto. El signo final con forma de 9 o de *s* volada puede valer *-us*, *-os* o *-es*.

## 6. Fórmulas de las partidas

Las fórmulas sirven para reconstruir lo que no se lee: si sabes qué dice siempre ese cura, solo tienes que leer lo
que cambia (nombres, fechas, lugares). Copia la fórmula del libro en el `research-log.md` del proyecto la primera
vez.

### Castellano

* **Bautismo**: "En la villa de … a … días del mes de … de … años, yo el infraescrito cura … bauticé solemnemente
  a un niño/una niña que nació el día … a quien puse por nombre …, hijo legítimo de … y de …, vecinos de …; abuelos
  paternos …, maternos …; fueron sus padrinos … a quienes advertí el parentesco espiritual y obligación; testigos …;
  y lo firmé." *Hijo de padres no conocidos* = expósito; *echó el agua por necesidad* = bautismo de socorro.
* **Matrimonio**: "… habiendo precedido las tres canónicas moniciones (amonestaciones, proclamas) … y no
  resultando impedimento … desposé por palabras de presente que hacen verdadero matrimonio a …, hijo de …, natural
  de … y vecino de …, con …; testigos …". "Dispensadas las proclamas", "con dispensa del parentesco de tercer
  grado…". **Velación**: "les di las bendiciones nupciales" (puede ser otro día y otra partida).
* **Defunción / entierro**: "murió/falleció …, (viudo/a, mujer, hijo) de …; recibió los santos sacramentos; testó
  ante … escribano / no testó por pobre; se enterró en …; misas…". "Párvulo": niño; "de edad de" aproximada.

### Latín

| Fórmula | Sentido |
|---|---|
| *baptizavi / baptizatus est*, *infantem natum die …* | bauticé / fue bautizado; nacido el día … |
| *filium/filiam legitimum et naturalem* | hijo/a legítimo/a y natural |
| *patrini fuerunt*, *quibus monui cognationem spiritualem* | fueron padrinos; a quienes advertí el parentesco espiritual |
| *conjunxi in matrimonium per verba de praesenti*, *in facie Ecclesiae* | casé por palabras de presente; en la iglesia |
| *praemissis tribus denuntiationibus*, *dispensatis* | hechas las tres amonestaciones; dispensadas |
| *obiit*, *sepultus est*, *receptis sacramentis* | murió, fue enterrado, recibidos los sacramentos |
| *q.* / *quondam*, *defunctus* | difunto (el padre o el cónyuge ya había muerto) |
| *uxor*, *vidua*, *coniuges* | esposa, viuda, cónyuges |
| *oppidi / loci / civitatis de …*, *incola*, *naturalis* | de la villa / lugar / ciudad de …; vecino; natural |

Los nombres van declinados: *Joannis, Josephi, Mariae, Petri* (genitivo) o *Joanne, Maria* (ablativo); el extracto
los da en castellano y en nominativo (*Juan, José, María, Pedro*).

### Valenciano (pueblos del antiguo reino de Valencia)

| Fórmula | Sentido |
|---|---|
| *batejí, fon batejat/batejada* | bauticé, fue bautizado/a |
| *fill/filla de … y de … conjuges* | hijo/a de … y de … cónyuges |
| *foren padrins*, *padrí, padrina* | fueron padrinos; padrino, madrina |
| *muller de*, *viuda de*, *quondam* | mujer de, viuda de, difunto |
| *en dit dia*, *dit any* | en dicho día, dicho año |
| *vehí/veí de*, *natural de* | vecino de, natural de |
| *Na* ante nombre de mujer (*Na Maria*) | tratamiento femenino, no parte del nombre |
| *bategí … compares/compare …* | bauticé …; padrinos (Orihuela, XVII) |
| *despozí/desposí … a … ab …*, *segons lo S[agrat] Concili de Trento* | desposé a … con … según el Santo Concilio de Trento |
| *foren testimonis* | fueron testigos |
| *doní les benediccions nupcials* | di las bendiciones nupciales (velación) |
| *M[ossè]n*, *beneficiat*, *cavaller*, *ciutadà* | mosén (clérigo); beneficiado; caballero; ciudadano (rango) |

Nombres: *Joan, Josep, Vicent, Jaume, Pere, Bertomeu, Batiste, Tomàs, Gaspar; Vicenta, Josepa, Francisca, Maria*.
El mismo hombre puede ser *Joan* en un bautismo valenciano y *Juan* en un protocolo en castellano: es una sola
persona, no dos. Desde el XVIII los libros de muchas parroquias valencianas pasan al castellano **(SIN VERIFICAR
la fecha por parroquia)**.

## 7. Nombres y apellidos

* Los dos apellidos (paterno + materno) no se fijan como costumbre hasta el XIX; antes, una persona puede llevar
  el apellido de la madre, de un abuelo o de una casa, y cambiarlo entre actos. No descartes a alguien por el
  apellido sin mirar sus padres.
* Las mujeres conservan su apellido; "de" + apellido del marido es tardío y raro en estos libros.
* Nombres compuestos que se acortan (*Juan Bautista* → *Bautista*; *María Josefa* → *Josefa*) y nombres de
  devoción (*María de la Concepción* → *Concepción*).
* Hermanos con el mismo nombre: el segundo suele nacer tras morir el primero; busca la defunción del primero antes
  de fusionarlos.
* Apodos y *alias*: identifican ramas en pueblos con pocos apellidos; transcríbelos siempre.

## 8. Fiabilidad y lo que debe constar

* En el extracto, cada nombre, fecha y lugar lleva **seguro / probable / dudoso**. Un dato *dudoso* no sostiene más
  que *posible*.
* **Regla para «probado»**: una palabra marcada `[?]` no sostiene una conclusión *probada* sin segunda lectura
  ciega u otra imagen que la resuelva; una palabra sin marcar puede sostenerla si la imagen es la partida entera
  (paso 0 del §1).
* **Copias y traslados**: si la letra es claramente posterior a la fecha de la partida (un libro del XVI escrito
  en bastarda del XVIII), es un traslado: fuente **derivada**, y así se cita y se pondera.
* La transcripción del usuario (si existe) se compara **después** de la propia; no se usa para leer.
* La lectura de una letra difícil es **juicio del modelo**: va en esa sección del informe, aunque haya coincidido
  con la segunda lectura.

## 9. Para aprender más (SIN VERIFICAR ediciones)

* BYU Script Tutorial, *Spanish Handwriting* (script.byu.edu): ejemplos de partidas e informaciones matrimoniales
  con transcripción.
* A. Millares Carlo, *Tratado de paleografía española*; A. Riesco Terrero, *Vocabulario científico-técnico de
  paleografía, diplomática y ciencias afines*; diccionarios de abreviaturas (p. ej. Cappelli, para el latín).
