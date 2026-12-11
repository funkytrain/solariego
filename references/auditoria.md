# Fase 2 — Auditoría de lo que ya hay

Objetivo: saber qué parte de la línea de la pregunta está realmente respaldada por documentos antes de buscar
nada nuevo. Termina con una lista de **verificados, conflictos y dudas**, presentada al usuario.

Por qué va antes de la búsqueda: un usuario con experiencia acumula años de trabajo en Gramps, y el error que
más cuesta es seguir subiendo sobre un eslabón falso (dos homónimos fundidos, una identificación hecha solo
con un índice, una partida atribuida a otra persona). Auditar es además lo que la skill puede hacer de forma
autónoma: casi todo el material está ya en la carpeta del usuario.

## 1. La lista de trabajo

```
gr.py auditoria <árbol> <ID raíz> --gen N --proyecto <slug>
```

Escribe `analysis/auditoria-lista.md` (solo personas publicables) con un item por persona de la línea y su
filiación, ordenados por prioridad y generación:

| Prioridad | Qué es | Qué hacer |
|---|---|---|
| 1 | Identificación por índice, duda anotada, dato de árbol ajeno, tradición oral o comentario de IA | Tratarlo como hipótesis: buscar la imagen; si no la hay, va al plan como primera búsqueda |
| 2 | Hay documento del usuario enlazado (o sugerido) | Leerlo y contrastarlo con Gramps |
| 3 | Solo cita en Gramps (libro, folio), sin imagen | Candidato a tanda asistida u hoja de visita |
| 4 | Filiación sin ninguna cita | Sin respaldo: decir de dónde salió (preguntar al usuario) |

`N` sale de la pregunta: las generaciones entre la raíz y la persona de la pregunta, más una. No se audita
el árbol entero: solo la línea que la pregunta necesita.

**Documentos sin emparejar.** `--persona` solo enseña lo enlazado o sugerido. Por cada apellido de la línea, busca
también `gr.py medios <árbol> --texto <APELLIDO>` con **cada grafía** (Vidal, Vidar, Bidal…) y con el apellido
del cónyuge. Una partida «sin emparejar» puede ser justo la que falta. Ejemplo: en una calibración, la boda que
nombraba a los padres del novio estaba en la carpeta con una letra cambiada en el apellido (como «VIDAR» frente al
«Vidal» de Gramps) y el emparejador no la relacionó.

**Antes de pedir nada fuera.** Cada partida que se vaya a pedir en una tanda o en una visita se busca primero en la
carpeta (`medios --texto`), por el apellido y por el del cónyuge. En un proyecto real se gastó el cupo diario del
usuario en siete fichas de índice de bautismos cuyos originales ya tenía fotografiados.

**Hijos y nietos.** Para una pregunta de origen o de padres, lee también en la carpeta los actos de los **hijos y
nietos** de la persona (bodas de los hijos, bautismos de los nietos): nombran a la persona y a veces su naturaleza,
y los da otro informante. En un proyecto real, el bautismo de un nieto que estaba en la carpeta (con los abuelos
«naturales de esta Ciudad») no se miró hasta la revisión adversarial.

**Una foto, dos fuentes.** Dos imágenes enlazadas al mismo evento pueden ser documentos distintos: la partida
parroquial y el registro municipal del mismo acto, en formulario impreso (`registros-espana.md` §8). Mira qué es
cada imagen antes de tratarlas como copias.

## 2. Cómo se audita un item

1. **Lee la ficha**: `gr.py persona <árbol> <ID>` (eventos, citas con libro y folio, notas clasificadas,
   familia, documentos).
2. **Lee el documento** con la herramienta Read directamente en la carpeta del usuario (es lectura; nunca
   escribir allí). Para letra difícil, recorta al proyecto con la ruta **relativa a la carpeta de documentos** y
   `--doc <árbol>` (el hook de protección bloquea las órdenes que nombran esa carpeta):
   `gr.py tiles <ruta relativa> --doc <árbol> --outdir projects/<slug>/analysis/tiles` (no se sube) y
   `gr.py crop <ruta relativa> --doc <árbol> --box x0,y0,x1,y1 --out projects/<slug>/sources/S#-<desc>.jpg`
   (la caja va en **fracciones** 0–1 del ancho y el alto, no en píxeles: `0,0.4,1,0.6` es la franja central).
   Los recortes van **siempre** al proyecto.
3. **Transcribe antes de mirar Gramps con detalle** cuando la partida sea clave, para no leer lo que se
   espera encontrar. Transcripción literal en `sources/S#.md` (normas en `search.md`). Si en la carpeta del
   usuario hay una transcripción suya, compárala **después** de la tuya y anota las diferencias: es una
   fuente derivada, útil pero no sustituye a la segunda lectura ciega.
4. **Contrasta campo a campo** con Gramps: nombre y apellidos del bautizado o contrayentes, padres, abuelos,
   padrinos y testigos, fecha (del acto y, si consta, de nacimiento), parroquia y lugar, estado y oficio,
   notas marginales (velaciones, confirmación, defunción en párvulo). Un apellido distinto, un abuelo que no
   cuadra o un padrino que es "hermano del bautizado" pueden señalar otra persona.
5. **Resultado** del item, en `analysis/auditoria.md`:
   * **verificado**: el documento dice lo que dice Gramps;
   * **conflicto**: dice otra cosa (qué campo y cómo);
   * **duda**: lectura insegura, o el documento podría ser de un homónimo;
   * **sin material**: no hay imagen ni copia (va al plan de la fase 3);
   * **no corresponde**: el documento enlazado es de otra persona (es un fallo del índice o de Gramps).
6. **Registra** la lectura en `research-log.md` y, para los items que sostienen la pregunta, la fuente y sus
   afirmaciones en `evidence.yaml` (`origen: material_usuario`, `documento_usuario:` con la ruta relativa),
   con la relación (R#) y su nivel provisional (`auditoria:` = nº de item).

## 3. Prioridad 1: identificaciones por índice y otras hipótesis

Una nota que dice que la identificación se hizo con un índice ("el único indexado", "en el índice aparece
solo…") significa que nadie ha visto el libro con esa pregunta en mente. Antes de aceptarla:

* ¿Qué cubre el índice (parroquia, años, solo bautismos)? Un "único indexado" en un índice parcial no
  excluye a nadie fuera de él.
* ¿Hay homónimos plausibles (misma parroquia, ±10 años; primos con el mismo nombre del abuelo)? Lístalos.
* ¿Encaja el perfil completo (padres, padrinos, oficio, vecindad, edad en el matrimonio o la defunción)?
* Sin imagen, el item queda como **posible** y es la primera búsqueda del plan.

Los comentarios de IA que haya en las notas **nunca** son evidencia: se leen solo para saber qué se
afirmó y comprobarlo. Un árbol ajeno o la tradición oral son pistas.

## 4. Niveles que puede dar la auditoría

* Partida original leída (imagen del libro), concordante con Gramps y sin homónimo plausible: **probable**
  (una sola fuente). Pasa a **probado** solo con el resto del GPS y la verificación de la fase 6, incluida
  la segunda lectura ciega.
* Certificación literal o en extracto expedida por la parroquia o el archivo: fuente **derivada** de
  información primaria; vale para probable, y conviene ver la imagen del libro si está a mano.
* Solo cita en Gramps sin imagen, o nota con extracto del usuario: **posible** hasta ver el documento.
* Conflicto sin resolver: bloquea probable y probado para esa relación.

## 5. Cambios para Gramps

Cada discrepancia confirmada (fecha mal pasada, padre equivocado, cita sin folio, partida enlazada a quien no
es) se apunta en la tabla final de `analysis/auditoria.md`. **No se toca Gramps**: en la fase 8 se entregan
como propuestas y el usuario decide.

## 6. Cosas que llaman la atención

Una auditoría que solo dice «verificado» pierde lo más útil: lo que no encaja o sorprende. Apunta cada cosa en
`pistas:` de `evidence.yaml`:

```yaml
pistas:
  L1: {que: "Padrinos de rango en 6 de 8 actos", tipo: rango, familia: F0000, estado: pendiente, nota: ""}
```

Qué mirar (`auditoria-lista.md` trae ya las tres primeras):

* padrinos o testigos **de rango** o de otra clase social (`testigos.md` §2);
* **cambio de parroquia** o de lugar; **hueco** de años entre la boda y el primer hijo conocido;
* cambio de oficio, tratamiento o apellido; una dispensa; una boda en otro sitio o con mucha prisa;
* el mismo padrino, apellido raro o escribano en actos muy alejados en el tiempo;
* un forastero, un hijo que desaparece, un nombre que no se explica por los abuelos.

Cada una termina **explicada** (se sabe por qué) o **investigada** (se buscó, con resultado o sin él), o **aparcada**
con un motivo. Es una pregunta: «¿por qué pasa esto y qué papel lo explicaría?». La mayoría se despacha con una línea;
no hace falta investigarlas todas. `gr.py check` avisa si faltan o si siguen pendientes en la fase 5.

**Preguntas aparcadas.** Antes de aparcar una («¿qué relación tenían con los X?»), mira si puede ser el **camino** a la
pregunta principal. Si lo es, díselo al usuario antes de que decida.

## 7. Cierre de la fase

Presenta al usuario, en español y en pocas líneas: cuántos items de cada resultado, los conflictos y dudas
que afectan a la pregunta, y si la pregunta sigue en pie o cambia (a veces el muro era un eslabón falso más
abajo). Actualiza `STATUS.md` (sección Auditoría); commit. El usuario decide si se pasa al plan.
