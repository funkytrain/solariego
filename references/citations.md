# Citas, análisis de evidencias y el Genealogical Proof Standard

Convención: `[C#]` = URL de la fuente en el índice del final. `(SIN VERIFICAR)` = no confirmado en una página
leída al escribir este archivo (heredado de las skills `genealogy-research` y `genealogia-es-it`). Las
plantillas son patrones propios de la skill, en capas (de lo concreto a lo general); no copian *Evidence
Explained*: para sus formatos exactos, consultar la obra [C4].

---

## 1. Genealogical Proof Standard (GPS)

Cinco elementos, según el Board for Certification of Genealogists [C1]:

1. Búsqueda razonablemente exhaustiva.
2. Citas completas y exactas de las fuentes.
3. Análisis y correlación rigurosos.
4. Resolución de la evidencia contradictoria.
5. Conclusión bien razonada y por escrito, basada en la evidencia más sólida.

Del BCG [C1]: hacen falta los cinco; el GPS se aplica a identidades, relaciones y hechos; se busca la mejor
evidencia disponible; las conclusiones se presentan como basadas en el peso de la evidencia (la prueba
absoluta de un parentesco casi nunca es posible); los conflictos se resuelven antes de concluir; la mera
acumulación de evidencia no basta para probar.

En esta skill: (1) registro de todas las búsquedas, también las negativas, y auditoría de lo que ya hay;
(2) cita de cada dato al anotarlo; (3) clasificación de fuente/información/evidencia y cronologías;
(4) conflictos listados y resueltos o declarados; (5) conclusión con sus evidencias y su incertidumbre.

---

## 2. Vocabulario del análisis

Tres preguntas, por orden: ¿qué clase de **fuente** es? ¿qué clase de **información** contiene? ¿qué clase de
**evidencia** da esa información **para esta pregunta**? Las etiquetas son relativas a una fuente, una
afirmación y una pregunta, no absolutas [C2].

| Nivel | Etiqueta (`evidence.yaml`) | Significado |
|---|---|---|
| Fuente | `original` | El registro en su primera forma: el libro sacramental, el protocolo, el padrón tal como se escribieron. La imagen (foto o filmación) de la página original se trata como el original. |
| Fuente | `derivada` | Copia, certificación, extracto, índice, transcripción, traducción o base de datos hecha a partir de otra fuente [C2][C3]. |
| Fuente | `de_autor` | Obra en la que alguien interpreta o compila: árbol en línea, genealogía impresa, historia local, nota de razonamiento del usuario, comentario de IA. Nunca evidencia por sí sola. |
| Información | `primaria` | De alguien con conocimiento directo (participante o testigo) [C2][C3]. |
| Información | `secundaria` | De oídas: quien informa lo sabe por otros [C2][C3]. |
| Información | `indeterminada` | No se sabe quién informó, así que no se puede juzgar (SIN VERIFICAR como término). |
| Evidencia | `directa` | Responde por sí sola a la pregunta [C2][C3]. |
| Evidencia | `indirecta` | Pertinente, pero solo responde combinada con otras [C2][C3]. |
| Evidencia | `negativa` | La ausencia de un dato donde cabría esperarlo; no es lo mismo que "no encontrado" (SIN VERIFICAR). |

Puntos clave:

* Copiar no convierte información primaria en secundaria [C3]: una certificación literal de una partida de
  bautismo es fuente derivada con información primaria sobre el bautismo.
* Un mismo documento mezcla información primaria y secundaria: en una partida de defunción, la fecha de la
  muerte es primaria y la edad o los padres del difunto, secundarios.
* Índices, extractos, transcripciones de terceros y reconocimiento automático de texto son derivados y
  propensos a errores.

### Material del usuario y de Gramps

| Qué | Fuente | Comentario |
|---|---|---|
| Foto del usuario de la página del libro (carpeta de documentos) | `original` | Imagen del original; cita el libro y folio y la ruta del archivo. |
| Certificación literal o en extracto expedida por la parroquia, el archivo o el Registro Civil | `derivada` | Hecha por un tercero que leyó el original; puede tener errores de lectura. |
| Transcripción del usuario | `derivada` | Útil para comparar **después** de la lectura propia; no sustituye la segunda lectura ciega. |
| Cita de Gramps (fuente + página) sin imagen | `derivada` | Puntero al documento: dice dónde mirar, no lo que dice. Como mucho apoya *posible*. |
| Nota de extracto en Gramps | `derivada` | Extracto del usuario; contrastar con la imagen. |
| Nota de identificación por índice, duda, razonamiento | `de_autor` | Hipótesis del usuario: se audita (`auditoria.md`). |
| Nota con dato de árbol ajeno o tradición oral | `de_autor` | Pista. |
| Comentario de IA en una nota | `de_autor` | **Nunca** evidencia (`categoria_nota: ia`; `check` lo rechaza). |
| La confianza de la cita en Gramps | — | Se ignora salvo que el usuario la haya puesto a conciencia. |

Plantilla rápida para las notas de trabajo:

```
Afirmación: <qué se afirma>
Fuente: <original|derivada|de_autor> — <por qué>
Información: <primaria|secundaria|indeterminada> — informante: <quién / desconocido>
Evidencia para "<pregunta>": <directa|indirecta|negativa>
Conflictos: <otros documentos que dicen otra cosa>; resolución: <razonamiento>
```

---

## 3. Citas en capas

Una buena cita permite volver a encontrar el documento. Se construye de lo concreto a lo general:

1. **El asiento**: persona o partida, tipo de acto, fecha, folio (recto/verso), número de partida.
2. **El contenedor**: libro y su número y años, legajo, caja, protocolo del escribano, película o imagen.
3. **El archivo** que lo custodia (con signatura) y, si se usó, la copia digital (sitio, URL, fecha de
   consulta) o cómo se vio (en sala, foto del usuario, copia remitida).

Tras la cita, si hace falta, una nota de análisis: informante, problemas de lectura, carácter derivado. Se
cita lo que se vio; si el índice difiere de la imagen, se dice.

---

## 4. Plantillas para registros españoles

En español; los nombres de archivos en su lengua. Ejemplos con personas ficticias.

### 4.1 Partida sacramental — vista en el original o en foto del usuario

Patrón: Parroquia de [advocación], [localidad], Libro [n] de [Bautismos/Matrimonios/Difuntos] ([años]),
fol. [n][r/v], partida de [tipo] de [nombre], [fecha]; [archivo que lo custodia, signatura]; [cómo se vio:
fotografía del usuario (ruta relativa) / visto en sala, fecha].
Ejemplo: Parroquia de San Miguel Arcángel, Villaficticia, Libro 4 de Bautismos (1720–1745), fol. 33v,
partida de bautismo de Juan Ficticio Inventado, 3 de mayo de 1730; Archivo Diocesano de X, sig. [X];
fotografía del usuario (CERTIFICADOS/BAUTISMO JUAN FICTICIO INVENTADO 1730.jpg).

### 4.2 Partida en FamilySearch (filmada)

Patrón: [como 4.1]; imagen digital, FamilySearch, "[colección o título del catálogo]", película o DGS [n],
imagen [n] ([URL] : consultado [fecha]).

### 4.3 Certificación eclesiástica o civil

Patrón: Certificación [literal/en extracto] de la partida de [tipo] de [nombre] ([libro, folio, fecha del
asiento]), expedida por [párroco/archivero/encargado del Registro Civil] de [lugar], [fecha de expedición];
[en poder del usuario / ruta relativa].

### 4.4 Expediente matrimonial o de dispensa

Patrón: Expediente matrimonial [o de dispensa de (grado) de consanguinidad/afinidad] de [contrayentes],
[lugar], [año]; [archivo], [fondo/serie], [caja o legajo], [nº de expediente]; declaraciones de testigos
(fols. [n–n]) [; árbol de parentesco, fol. n].

### 4.5 Protocolo notarial

Patrón: [Testamento/capitulaciones matrimoniales/carta de dote/inventario/partición/poder…] de [otorgante],
[fecha], ante el escribano [nombre], [localidad]; [Archivo Histórico Provincial de …], Protocolos,
[escribano], [año], [signatura], fols. [n–n].

### 4.6 Padrón, vecindario, matrícula de cumplimiento pascual, Catastro

Patrón: [Título del documento], [localidad], [año], asiento de [nombre] ([folio/número/casa]); [archivo],
[fondo], [signatura] [; descripción o imagen en PARES ([URL] : consultado [fecha])].
Ejemplo: Catastro de Ensenada, Villaficticia, Libro de lo personal (memoriales), 1752, memorial de Pedro
Ficticio (fol. 120); Archivo Histórico Provincial de X, Catastro, sig. [X].

### 4.7 Hidalguía, órdenes militares, Inquisición, pasajeros

Patrón: [Pleito/expediente/ejecutoria/prueba de caballero/información de limpieza] de [nombre], [fecha];
[archivo], [sección], [signatura]; [PARES URL si procede].

### 4.8 Registro Civil (desde 1871)

Patrón: Registro Civil de [municipio], Sección [1.ª Nacimientos/2.ª Matrimonios/3.ª Defunciones], tomo [n],
folio [n], inscripción de [nombre], [fecha de inscripción]; [cómo se vio: certificación literal expedida
el (fecha) / imagen digital, FamilySearch, (URL) : consultado (fecha)].

### 4.9 Documento descrito en PARES

Patrón: [Título atribuido], [fecha]; [archivo], [signatura]; descripción en PARES ([URL] : consultado
[fecha]) [; imágenes digitalizadas, imagen [n]].

### 4.10 Obra impresa

Patrón: [Autor], *[Título]* ([lugar]: [editor], [año]), p. [n]; [copia digital: Internet Archive, [id],
imagen [n] ([URL])]. Fuente **de autor**: pista o apoyo, nunca prueba por sí sola.

### 4.11 Gramps

Patrón: Árbol Gramps del usuario, export de [fecha], [persona I#### / evento E####], cita [C####]
("[fuente]", "[página]") [/ nota N#### (categoría)]. Sirve para documentar de dónde salió una hipótesis;
la evidencia es el documento al que la cita apunta.

### 4.12 Árbol en línea o foro

Patrón: [Sitio], perfil/árbol de [nombre], gestionado por [usuario público] ([URL] : consultado [fecha]).
De autor y derivado: nunca evidencia por sí solo.

## 5. Reglas breves

* Cita el asiento exacto (libro, folio, fecha) y cómo se vio (original, foto del usuario, copia remitida,
  película, transcripción).
* Fecha de consulta para las copias en línea.
* No cites un índice o una transcripción si la imagen se puede conseguir; si no se puede, dilo.
* Señala las fuentes derivadas y de autor como tales.
* **Una afirmación por dato** en `evidence.yaml`: la filiación en una, la naturaleza de los padres en otra. Si
  van juntas, un conflicto sobre la naturaleza bloquea también la filiación en `check`.
* Un **índice sin capturas** (el usuario lo cuenta por escrito) se cita como tal: «informe escrito del usuario,
  sin capturas». Pesa menos que una ficha guardada.
* Dos bases de la misma web, o un árbol en línea que copia un índice, no son fuentes independientes: dilo en la
  cita o en la afirmación.

## Índice de fuentes

| ID | URL |
|---|---|
| C1 | https://bcgcertification.org/ethics-standards/ |
| C2 | https://evidenceexplained.com/node/1412 (QuickLesson 2: Sources vs. Information vs. Evidence vs. Proof) |
| C3 | https://cms-z-assets.familysearch.org/7d/7f/cd6334ed0906da14bd04d3e99541/analyzing-evidence-a-research-game-changer.pdf y https://fh.lib.byu.edu/wp-content/uploads/2023/07/Evidence-Analysis_-Handout-July-2023-.pdf (solo resultados de búsqueda) |
| C4 | https://www.evidenceexplained.com/ |
