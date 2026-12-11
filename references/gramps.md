# Gramps: importación, propuestas e informe de limpieza

Gramps es el maestro. La skill lee el export en **solo lectura**, guarda su propio árbol de investigación con los
ID de Gramps y **propone**; el usuario aplica cada cambio en Gramps y decide. Nada de lo de este archivo escribe
en Gramps ni en su export.

## 1. Importación

`gr.py arbol-importar <árbol>` lee el export (Gramps XML 1.7.1–1.7.2, comprimido o no) a
`.cache/<árbol>/importacion.json`, que no se sube:

* **Privacidad** de cada persona: fallecida (evento de defunción o entierro con contenido), presunta fallecida
  (nacida antes del corte de 100 años, por fechas propias o propagadas por padres e hijos), privada o
  indeterminada (sin ninguna cota: se trata como privada). Solo las dos primeras son publicables.
* **Notas clasificadas** (`gr.py notas`): extracto, identificación por índice, duda, árbol ajeno, tradición
  oral, comentario de IA, razonamiento, testigos…; las correcciones del usuario van en
  `arboles/<árbol>/notas-correcciones.yaml`.
* **Diferencias** con la importación anterior: tras una nueva exportación, dicen qué cambió el usuario (qué
  propuestas aplicó).

## 2. Árbol de investigación

`arboles/<árbol>/afirmaciones.yaml`, escrito por `gr.py afirmar <proyecto>` con las relaciones y hechos de
cada proyecto y su nivel (formato en `writing.md` §2). Personas que aún no están en Gramps: `N0001…`. Cuando el
usuario las crea, se pone su ID en `gramps:` de la persona en `evidence.yaml` y se vuelve a ejecutar `afirmar`.

## 3. Propuestas por persona

`gr.py propuestas <árbol>` escribe `arboles/<árbol>/propuestas/propuestas.md` (se sube) comparando con Gramps:

* cada relación y hecho de `afirmaciones.yaml`;
* cada entrada de `cambios_gramps` del `evidence.yaml` de los proyectos de ese árbol: los cambios concretos que
  no salen solos de las conclusiones (fecha mal pasada, folio, cita enlazada a quien no es). Cada una lleva
  `persona` (P#) o `gramps` (I, F, E o C), `campo`, `ahora`, `propuesto`, `afirmaciones` y `motivo`; `check`
  rechaza las que tocan a personas privadas.
* las discrepancias del banco de lectura adjudicadas a Gramps (`validacion/lectura/<árbol>/`) y las filas de
  `validacion/calibracion/<árbol>/para-gramps.yaml` (lo adjudicado al cerrar una calibración; `validacion.md` §3).
  Las personas privadas no se listan.

| Cambio | Cuándo | Qué se pide |
|---|---|---|
| Confirmada / Confirmado | probado o probable, y Gramps ya lo tiene | añadir la cita de la evidencia (libro y folio) |
| Añadir relación / Añadir evento | probado o probable, y Gramps no lo tiene | crearlo, con la cita |
| Corregir | hecho probado o probable con otra fecha en Gramps | corregir, con la cita |
| Conflicto | Gramps tiene a otra persona en ese papel | leer el informe del proyecto antes de tocar nada |
| Solo posible / Nota | nivel posible | como mucho una nota con el razonamiento, nunca como dato |
| Revisar | la investigación lo descarta y Gramps lo tiene | quitarlo o marcarlo, si el usuario está de acuerdo |
| Cambio | `cambios_gramps` | lo que diga la entrada |

El usuario escribe en **Tu decisión** «hecho», «no» o un comentario; se conserva al regenerar, y «hecho» y «no»
pasan la fila a *Cerradas*. Resume en el chat, en español, las pendientes (primero Conflicto y Revisar).

## 4. Informe de limpieza

`gr.py informe-gramps <árbol>` escribe `arboles/<árbol>/propuestas/informe-gramps.xlsx`. No se sube a git: es
binario y se regenera; la columna «Aplicado» vive solo en ese archivo. Hojas, en el orden de aplicación:

1. **Repositorios a crear**: archivos que custodian los libros y sitios donde se consultan (con contacto y estado
   del dato).
2. **Fuentes-repositorios**: cada fuente parroquial («Lugar - Parroquia» en el autor) con **dos repositorios**
   (decisión del usuario, 2026-12-04): la **custodia** (primer archivo del nomenclátor para el lugar; soporte
   Manuscrito; signatura = título del libro) y **dónde se consultó** («Consultado en», con su soporte). «Consultado
   en» se rellena con la vía habitual del archivo (`consulta` en `_fuentes.yaml`: FamilySearch para
   Cartagena-Murcia y Ciudad Real, copia digital para Orihuela) y el usuario lo corrige en la celda; se conserva al
   regenerar, y un sitio nuevo pasa a «Repositorios a crear». «También en» da las demás custodias posibles.
3. **Lugares a crear**: país, comunidad autónoma (región fuera de España), provincia y municipio que faltan, de
   arriba abajo.
4. **Lugares**: tipo y «dentro de» de cada lugar del árbol. Jerarquía administrativa actual (decisión del usuario):
   País > Comunidad autónoma > Provincia > Municipio (> Localidad para las pedanías). La comunidad usa el tipo
   «Región» de Gramps (el usuario puede escribir «Comunidad autónoma» como tipo propio); provincia → comunidad en
   `assets/nomenclator/_comunidades.yaml`; fuera de España, la región sale del paréntesis del nomenclátor
   («Savona (Liguria)»). Las diócesis no se meten en la jerarquía de lugares: viven en el nomenclátor.
5. **Confianza de citas** (§5), con el motivo de cada cambio.
6. **Avisos**: lugares sin nomenclátor, fuentes no parroquiales (repositorio a mano), títulos que juntan varios
   libros, fuentes duplicadas o sin citas, citas sin folio.

Las columnas que escribe el usuario (amarillas: «Aplicado», «Consultado en», «Soporte consulta») se leen del
informe anterior y se conservan. Lo que Gramps ya
cumple tras una nueva exportación deja de proponerse (`ya_no_propuestas_desde_el_anterior`). Si el archivo está
abierto en Excel, la orden falla con un aviso: hay que cerrarlo.

## 5. Niveles → confianza de la cita

Gramps tiene cinco grados: 0 Muy baja, 1 Baja, 2 Normal, 3 Alta, 4 Muy alta. La propuesta, por orden:

| Situación | Propuesta |
|---|---|
| Un proyecto ha concluido algo con la fuente que corresponde a esa cita (`gramps_cita` en `evidence.yaml`) | probado → 4, probable → 3, posible → 2 (el mejor nivel) |
| Esa fuente solo se usa en conclusiones descartadas | 0, y la propuesta en `propuestas.md` |
| Partida fotografiada en la carpeta del usuario y enlazada a ese evento (índice de documentos, automático o confirmado) | 3 |
| Lo mismo, pero con nota de identificación por índice, duda, árbol ajeno, tradición oral o IA en el evento o la cita | 2 (hasta resolver la nota) |
| Solo una de esas notas, sin imagen | 1 |
| Ninguna de las anteriores | sin propuesta |

Reglas aceptadas por el usuario el 2026-12-04, incluido subir a 3 las citas con partida fotografiada y enlace
automático.

La confianza de Gramps no sustituye al nivel GPS: el nivel es de la conclusión y vive en `afirmaciones.yaml`; la
confianza resume, en Gramps, cuánto se fía el usuario de esa cita.

## 6. Cómo se aplica en Gramps (para explicárselo al usuario)

Recomienda una copia de seguridad (export) antes de cambios en bloque. Los nombres de menús y campos son los de
Gramps 5.x y pueden variar en la traducción al español **(SIN VERIFICAR)**:

* **Confianza**: abrir la cita (desde la vista Citas o desde el evento) y cambiar «Confianza».
* **Repositorios**: vista Repositorios → añadir (nombre y tipo). Después, en cada fuente, pestaña de
  repositorios → compartir uno existente, con signatura y tipo de soporte; dos veces si custodia y consulta son
  repositorios distintos.
* **Lugares**: crear primero País, Comunidad y Provincia (vista Lugares → añadir, con su tipo); en cada lugar, poner el
  tipo y, en la pestaña de lugares que lo contienen («Encerrado por»), añadir el superior.
* **Relaciones, eventos, personas nuevas**: a mano, con la cita de la evidencia (libro, folio, parroquia).
  No se genera un Gramps XML con personas nuevas: importarlo crearía duplicados fáciles de pasar por alto.

Tras aplicar, el usuario exporta de nuevo; `arbol-importar`, `propuestas` e `informe-gramps` muestran lo que
falta.

## 7. Privacidad

Solo se listan personas publicables. Lo que toca a privados (citas, eventos, familias) se cuenta y no se nombra,
también en el `.xlsx`. `propuestas.md` se sube; el `.xlsx` no.
