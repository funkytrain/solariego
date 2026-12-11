# Fase 5 — Análisis

Objetivo: una respuesta provisional a cada pregunta, con cada relación de `evidence.yaml` en un nivel
justificado y cada conflicto resuelto o declarado. Termina con una conclusión provisional.

## Pasos

1. **Clasificar cada afirmación** (vocabulario en `citations.md`): fuente original / derivada / de autor;
   información primaria / secundaria / indeterminada (¿quién la dio y podía saberlo?); evidencia directa /
   indirecta / negativa **para esta pregunta**. Anota cuándo se escribió el documento respecto al hecho (una
   partida de bautismo da primaria sobre el bautismo y los padres; la edad en una partida de defunción es
   secundaria y a menudo redondeada).
2. **Cronología por persona** (`analysis/cronologia-P#.md`): una fila por hecho fechado (fecha, lugar, hecho,
   edad declarada → intervalo de nacimiento, con quién, afirmación). Aparecen aquí los imposibles: un hijo
   bautizado después de la muerte de la madre, alguien en dos lugares a la vez, un matrimonio a los 9 años,
   una madre de 57.
3. **Correlación de identidad**: antes de tratar dos documentos como de la misma persona, compara el perfil
   (intervalo de edad, naturaleza, padres, cónyuge, hijos, oficio, vecindad, padrinos, firma). Lista las demás
   personas del mismo nombre en la parroquia y el periodo y di qué descarta a cada una. **Nunca se funden dos
   personas por el nombre y una edad aproximada.** Al contar homónimos, agrupa por padres: tres «Jusep» de la
   misma pareja en seis años suelen querer decir que murieron los primeros (posible, no probado sin el entierro),
   así que cuentan como un homónimo vivo, no como tres. Y un hombre que sigue teniendo hijos con su mujer no es el
   homónimo que se casa con otra ese mismo año.
4. **Padrinos, testigos y entorno** (FAN). Como indicio de dónde buscar, ya desde la auditoría; como prueba, cuando falta la evidencia directa: `testigos.md`. Solos, llegan
   como mucho a *probable* (`testigos: true` en la afirmación).
5. **Conflictos** (`conflictos:` en `evidence.yaml`, discusión en `analysis/conflictos.md`): para cada uno,
   las afirmaciones, su calidad (original o derivada, primaria o secundaria, cercanía al hecho, motivo de
   quien informa), `estado: resuelto | sin_resolver` y la resolución o lo que la daría. Un conflicto sin
   resolver bloquea *probado* y *probable* para las relaciones que usan sus afirmaciones (`gr.py check` lo
   aplica). «Atenuado» es *sin resolver*. Si no toca a una relación aunque comparta afirmaciones (es sobre cuál
   de dos hermanas era, no sobre si era hija de esos padres), dilo con `afecta:` y explícalo en `resolucion`.
6. **Evidencia negativa**: la ausencia de un registro esperado (el hijo que falta en un testamento que nombra
   a todos los demás) solo es evidencia si la serie se revisó entera y debería contenerlo. Di por qué. Antes de
   apoyarte en un negativo de un índice, **comprueba su cobertura** para esa parroquia, serie y años (página de
   cobertura, una búsqueda de prueba con un apellido común) y di cuánto cubre: «bodas indexadas al 8 %» es un
   negativo débil.
   **Sucesiones y pleitos de herencia** dan negativos fuertes: si a la muerte intestada de una hija hereda su
   hermana «sin otro pariente más próximo» (y una sentencia lo confirma), otra hermana legítima viva entonces no
   existía, porque habría tenido el mismo derecho. Vale para hijos **legítimos**; a un hijo natural no le alcanza.
   Si el documento llega copiado en un memorial de pleito, recuerda que solo copia las cláusulas útiles al pleito:
   una manda menor (a un hijo natural, a una criada) puede faltar.
7. **Hipótesis rivales, por escrito y alternativas.** Para la identidad de una persona, escribe todas las
   hipótesis en una tabla (qué es cada uno, qué explica, qué le cuesta, nivel). Si se excluyen entre sí, no las
   pongas como filas compatibles de la respuesta. Una evidencia que pesa igual contra todas (el bautismo que no
   aparece en ninguna) ya no sirve para elegir entre ellas: dilo.

## Errores que la revisión adversarial suele encontrar

Sacados de proyectos reales; evítalos antes de la fase 6.

* **El eslabón más débil.** Una relación no puede tener más nivel que la relación o identificación en la que se
  apoya. Si R6 (padres de la madre) solo vale si la madre es una persona concreta y esa identificación es
  *posible*, R6 es *posible*. Escríbelo con `depende_de:` y `check` lo vigila.
* **Emparejar por nombre en índices sin edad.** Dos «María» muertas, tres hijas con María en el nombre: hay
  varios emparejamientos coherentes. No cierres una hipótesis eligiendo uno por parsimonia. Anota todos, di qué
  le cuesta a cada uno (una muerte justo tres días después de un bautismo apunta a la recién nacida) y pide las
  partidas, que dan la edad.
* **Cambiar de lectura dos veces** con la misma clase de evidencia es la señal de que no basta. Pon la cuestión
  en *indeterminado* y busca el documento que la decide.
* **Explicaciones de un índice que el propio índice refuta.** Antes de decir «la lista corta los nombres» o «el
  índice se queda con el primer nombre», mira si la misma captura tiene nombres largos completos.
* **Dos índices que discrepan** (el que se hizo desde el libro sacramental y el que se hizo desde el libro
  índice; véase `regiones/orihuela-alicante.md`) son dos lecturas de la misma partida, no dos fuentes que se
  confirman. Tampoco son independientes dos bases de la misma web ni un árbol en línea que copia un índice (la
  grafía rara del índice, repetida en el árbol, lo delata).
* **Atribuciones conjuntas.** «Hija de Pedro y Ana López, de X» dice de dónde es la **pareja**, no cada
  uno. Un «id.» en un formulario repite la línea de arriba: no es una declaración propia.

## Niveles

| Nivel | Cuándo |
|---|---|
| **probado** | Se cumple el GPS para esta relación: la búsqueda prevista está hecha y registrada; la conclusión se apoya en evidencia directa de una fuente fiable o en indirecta de dos o más fuentes independientes que convergen; todo conflicto está resuelto; las hipótesis rivales están descartadas por escrito; ha pasado la revisión adversarial y la segunda lectura ciega (fase 6). |
| **probable** | La evidencia apunta en una dirección y nada la contradice, pero la búsqueda no es aún exhaustiva, o descansa en una sola fuente, o una hipótesis rival está debilitada pero no excluida. Es el techo de lo que se apoya solo en padrinos o testigos. |
| **posible** | Compatible con la evidencia pero con poco apoyo (una pista indirecta, un índice, un árbol ajeno, la tradición familiar, una cita de Gramps sin imagen). Una pista, no una conclusión. |
| **descartado** | La evidencia lo excluye (di cuál). |

"Probado" quiere decir probado según el GPS, no seguro: una evidencia nueva siempre puede reabrirlo. Solo la
fase 6 confirma *probado*. El nivel va en `nivel:` de cada relación (y de un hecho si se quiere volcar al
árbol de investigación).

**Candidatos sin elegir.** Si un hueco queda sin conclusión pero hay un candidato con más apoyo que los demás
(mismo apellido raro en la misma parroquia, nombre que se repite en los hijos), regístralo como relación
**posible**, con los rivales en las notas, en vez de dejarlo solo en el texto: así cuenta en la comparación y en
las propuestas, sin subir de nivel.

## Salida

`analysis/conclusion-borrador.md`: por pregunta, la respuesta, su nivel, la cadena de razonamiento afirmación
por afirmación, las hipótesis rivales y por qué fallan, y qué búsquedas podrían cambiar el resultado.
`STATUS.md`; commit.

## Particularidades de los registros españoles

* **Apellidos.** El doble apellido (paterno + materno) no se fija como norma hasta el siglo XIX (Registro
  Civil, 1871); antes, una persona puede usar un solo apellido, el de la madre o de un abuelo, o cambiarlo
  entre actos; hermanos con apellidos distintos no son raros. Las mujeres conservan su apellido al casarse
  (a veces con "de" + el del marido en el XIX). Compara familias, no apellidos sueltos.
* **Nombres.** Formas castellanas, valencianas o catalanas, vascas y latinas del mismo nombre (Juan / Joan /
  Joannes / Joanes; Josefa / Josepha / Josepa); nombres compuestos que se abrevian (María Josefa → Josefa);
  santoral (el nombre del santo del día del nacimiento o del bautismo es frecuente; GenHelper lo usa como
  indicio, nunca como prueba); un hijo con el nombre de un hermano muerto antes.
* **Edades** en matrimonios, padrones y defunciones: aproximadas y a menudo redondeadas a la decena. En una
  boda, la edad de la novia puede estar ajustada a un umbral legal (licencia o consentimiento paterno según la
  edad: `registros-espana.md` §3): una edad declarada justo en el umbral es un indicio, no un dato firme.
* **Nombre de uso.** Una mujer bautizada «Teresa María» puede aparecer como Teresa en unos actos y como
  María en otros, sobre todo lejos de su pueblo. Es posible, no se presume: hace falta un documento que la
  llame de las dos formas, o el bautismo con el nombre completo.
* **Vecino / natural / residente / habitante / morador / forastero**: vecindad legal y lugar de nacimiento
  son cosas distintas; "natural de" es la clave para buscar el bautismo fuera.
* **Párvulos** (niños muertos antes del uso de razón): suelen registrarse aparte o con fórmula corta, a
  veces sin nombre; su ausencia en la defunción no prueba que vivieran.
* **Expósitos**: apellidos dados por la inclusa o la parroquia (Expósito, de la Iglesia, del lugar o del
  santo); la filiación biológica casi nunca se documenta y puede aparecer décadas después en una
  legitimación o un testamento.
* **Hidalguía y "don"**: el tratamiento de "don" se generaliza en el XVIII y el XIX; no prueba hidalguía.
* **Casas solares** (Navarra, País Vasco, montaña de León y Asturias): la casa o el apodo de la casa puede
  identificar a la familia mejor que el apellido; el heredero de la casa puede tomar su nombre.
* **Fórmulas latinas**: *filius legitimus et naturalis*, *quondam* o *q.* ("difunto", señal de que el padre
  había muerto), *conjuges*, *patrini*; "difunto" o "que en paz descanse" tras el nombre de un padre en una
  partida de matrimonio fecha su muerte antes de la boda.
