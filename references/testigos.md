# Padrinos, testigos y entorno (compadrazgo)

Dos usos distintos:

* **Para decidir dónde buscar** (§2, siempre, desde la auditoría): quién rodea a la familia dice de qué condición
  era, y la condición dice qué papeles dejó.
* **Para probar una relación** (§3 a §5, si hace falta): falta la evidencia directa (no hay partida, o no nombra a los
  padres, o hay dos candidatos homónimos) y hay que apoyarse en las personas que rodean a la familia. Es la versión
  española del análisis FAN (*friends, associates, neighbors*) o de *cluster research*.

**Límite de prueba:** padrinos y testigos **solos** llevan una relación como mucho a **probable**. Para
*probado* hace falta además al menos una afirmación de otra naturaleza (una partida que nombre la relación, un
testamento, un expediente matrimonial, una dispensa). `gr.py check` lo aplica a las afirmaciones marcadas
`testigos: true`.

## 1. Qué dicen las normas (y qué no)

* Desde Trento, el bautismo admite un padrino o una madrina, o uno de cada sexo como mucho; el padrinazgo
  crea **parentesco espiritual** con el bautizado y sus padres, que era impedimento matrimonial. Por eso un
  padrino casi nunca es el padre, y un padrino que más tarde se casa con la madre viuda necesitó dispensa.
* El párroco puede escribir el parentesco del padrino ("su abuelo paterno", "tía del bautizado",
  "hermano"): es evidencia **directa** del parentesco del padrino, no solo una pista.
* Las costumbres de elección (primer hijo apadrinado por los abuelos paternos, el segundo por los maternos;
  tíos solteros; un notable del lugar) **varían por región y época**: no se usan como regla sin haberlas
  comprobado en la misma parroquia con familias bien documentadas.
* Los testigos de matrimonio, de testamentos y de escrituras suelen ser parientes, vecinos, compañeros de
  oficio o personas de confianza del párroco o del escribano (en algunos lugares, casi siempre los mismos):
  mira la parroquia entera antes de dar peso a un testigo.

## 2. El entorno dice dónde buscar

```
gr.py entorno <árbol> <persona o familia>
```

Reúne los padrinos y testigos de la boda y de los hijos, marca los que llevan cargo o tratamiento y lo compara con
las demás familias del árbol en el mismo lugar y época. `gr.py auditoria` y `gr.py check` lo hacen solos con las
familias de la línea.

1. **¿Es normal aquí?** Un padrino con «don» puede ser un adorno de la ceremonia. Cuenta si se sale de lo normal (la
   orden lo dice) y son **personas distintas**: un mismo ciudadano que apadrina a ocho hermanos es un solo dato.
   Cuidado: compara lo que el usuario **anotó** en Gramps; si de esta familia anotó más cargos que de otras, exagera.
2. **¿Qué condición explica a esas personas?** Escribe la hipótesis («¿era ciudadano?», «¿criado o administrador del
   señor?», «¿pariente?») y mira en `registros-espana.md` §6.1 **qué papeles deja esa condición**. Esos fondos entran
   en el plan (`planning.md`), aunque la pregunta sea «¿quiénes eran los padres?».
3. **Busca a la familia en los papeles de su entorno**: los índices y archivos donde salen sus padrinos (testamentos,
   capitulaciones, cargos, censos) pueden traerla a ella.
4. **Tope.** Uno o dos actos por notable (quién era, con quién casó), solo para ver si dos de ellos se tocan entre sí o
   llevan a un fondo. Si a la segunda fuente no vuelve a la familia de la pregunta, se apunta y se deja: no se hace la
   genealogía de los padrinos.

En un proyecto real, en la mayoría de los actos de la familia había padrinos o testigos de rango, algo raro en las demás
familias del lugar. Estaba escrito en el plan desde el primer día, pero la relación con ellos se aparcó como curiosidad. Al final, buscar a esos notables en
unos índices de testamentos que **ya estaban en la carpeta del usuario** trajo a la propia familia: eran **ciudadanos**, y
unas capitulaciones nombraban a los padres del novio, justo lo que faltaba. La idea fue del usuario.

## 3. Método

1. **Reunir el entorno** de la pareja o persona: padrinos de todos sus hijos, testigos de su matrimonio y de
   los matrimonios de hermanos e hijos, testigos y albaceas de sus testamentos, otorgantes y fiadores en
   escrituras, vecinos en padrones y vecindarios. Con GenHelper: `gr.py genhelper <árbol> testigos` (pares
   testigo–persona a revisar, con la subcategoría de la nota: relación, profesión, rango social, estado
   civil, origen); son **candidatos**, no identificaciones.
2. **Tabla** en `analysis/entorno-<familia>.md`: persona del entorno, papel, acto, fecha, parentesco
   declarado (si lo hay) y parentesco hipotético.
3. **Patrones**: la misma persona apadrinando en dos familias que se sospechan hermanas; un padrino que es
   abuelo declarado en otra partida; un testigo "primo" en un matrimonio; una dispensa por consanguinidad
   entre dos supuestos primos. Cada patrón se escribe como afirmación con su fuente (C#) y `testigos: true`
   si su única fuerza viene del compadrazgo.
   **Cuando falta la familia de la madre** (la boda no da padres), busca en los padrinos de todos los hijos los
   **apellidos que se repiten** y no son del padre (dos madrinas con el mismo) y los **nombres que
   se repiten** en los hijos: cada uno es una hipótesis de parentesco que se prueba buscando el
   bautismo del padrino (¿su madre lleva el apellido que se busca?) o la familia de la candidata con ese apellido. Pídelo en la tanda de
   forma sistemática, no solo cuando salta a la vista.
   **Apellidos raros**: busca también el apellido raro (no uno de los corrientes) entre los padrinos y testigos que ya
   están en Gramps, de cualquier familia. Sirve para saber en qué parroquia vivían los de ese apellido y para
   rebajar un padrino que parecía señal: si apadrinaba a media parroquia, no une a dos familias.
   **Una costumbre local** (casarse en la parroquia de la novia, padrinos por orden de abuelos) no se usa como
   argumento por un recuento pequeño: 5 casos contra 3 no dicen nada. Di el tamaño de la muestra o no lo uses.
4. **Hipótesis rivales**: el mismo nombre puede ser un homónimo (comprueba que el padrino está vivo, en el
   lugar y con edad para serlo); el vecino de al lado puede ser solo vecino.
5. **Circularidad**: no uses como prueba de una relación un parentesco que tú mismo dedujiste de los mismos
   padrinos.

## 4. Lo que más rinde

* **Dispensas matrimoniales** por consanguinidad o afinidad: el expediente suele traer un **árbol de
  parentesco** que sube hasta el tronco común; es evidencia directa y a menudo resuelve lo que el compadrazgo
  solo sugiere.
* **Expedientes matrimoniales** (información de libertad y soltería): testigos que declaran conocer a los
  contrayentes "desde su niñez", su naturaleza y la de sus padres.
* **Testamentos**: nombran hijos, a veces nietos y sobrinos, albaceas parientes, y remiten a deudas y
  bienes heredados.

## 5. Al escribir

En el informe, el razonamiento por compadrazgo va en "lo que se deduce", con cada paso citado, y las lecturas
de parentescos no declarados en "juicio del modelo" si no hay más apoyo.
