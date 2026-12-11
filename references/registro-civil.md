# Registro Civil: marco, práctica y solicitudes

Desde 1871 el Registro Civil inscribe nacimientos, matrimonios y defunciones por municipio. Para generaciones
del XIX final y principios del XX suele ser la mejor fuente: las inscripciones de nacimiento nombran a los abuelos y
su naturaleza. Lo comprobado el 2026-12-04 lleva su fuente; lo demás, **(SIN VERIFICAR)**.

## 1. Marco legal

| Norma | Qué importa aquí | Fuente |
|---|---|---|
| Ley provisional del Registro Civil (junio de 1870) y su reglamento (14-12-1870) | Registro Civil general desde el **1 de enero de 1871** | BOE/Gaceta (es-it, secundario) |
| Registros civiles municipales anteriores | Algunos ayuntamientos los llevaron desde 1841 (p. ej. Elche, 1841–1870, en línea en su archivo municipal: secundario) | encuesta |
| **Ley del Registro Civil de 8-6-1957** | Sigue rigiendo la publicidad de los **libros no digitalizados** (Ley 20/2011, disposición transitoria 5.ª: "La publicidad formal de los datos incorporados a libros no digitalizados continuará rigiéndose por lo previsto en la Ley del Registro Civil de 8 de junio de 1957") | BOE, verificado |
| **Reglamento del Registro Civil de 1958** | Art. 17: "El interés en conocer los asientos se presume en quien solicita la certificación." Art. 21: sin autorización especial no se da publicidad de, entre otros, la filiación adoptiva o desconocida o circunstancias que la descubran, ni de la rectificación del sexo; la autorización, "sólo a quienes justifiquen interés legítimo y razón fundada". Art. 22: no necesitan autorización el inscrito, sus ascendientes, descendientes o herederos (en el caso de la filiación). El Ministerio lo sigue citando (arts. 17–35) como normativa del trámite | BOE y mjusticia.gob.es, verificado |
| **Ley 20/2011** (en vigor desde el 30-4-2021, modificada por la Ley 6/2021) | Art. 80.4: con carácter excepcional y con fines de investigación familiar, histórica o científica, se podrá autorizar el acceso a la información registral; arts. 83–84: datos especialmente protegidos; disp. trans. 6.ª: los libros son patrimonio documental y no se destruyen | BOE, verificado |
| Ley 16/1985 (Patrimonio Histórico), art. 57.1.c | Documentos con datos personales que afecten a la intimidad: consulta libre 25 años después de la muerte o 50 desde la fecha del documento | BOE, verificado |

**No hay una regla legal de "100 años"** en los textos leídos. Los 100 años aparecen como práctica de algunos
registros y archivos y como norma propia de algunas diócesis (Orihuela-Alicante para sus libros parroquiales). La
política de la skill (nacidos hace menos de 100 años sin defunción = privados) es propia y más estricta.

## 2. Cómo se pide un certificado (práctica, 2026-12-04)

* **En línea (sede electrónica del Ministerio)**: **no sirve para asientos anteriores a 1950** ni para los hechos en
  registros civiles delegados (juzgados de paz) o consulares. Tampoco se puede repetir la misma petición antes de 15
  días. Para la genealogía clásica, casi nunca es la vía.
* **Presencial o por correo**: en el **registro civil donde consta la inscripción** (el del municipio del hecho o,
  si era juzgado de paz, la oficina que custodie hoy sus libros: las oficinas colaboradoras de los juzgados de paz
  "expedirán certificaciones de los asientos registrales obrantes en los libros físicos … que estén a su cargo",
  Ley 20/2011, disp. adic. 5.ª). Presencial con DNI y cita previa; por correo, con el formulario del Ministerio,
  nombre y dirección postal del solicitante. Datos de la persona: nombre, apellidos, fecha y lugar del hecho.
* **Coste**: el certificado es gratuito **(SIN VERIFICAR para todas las oficinas; las páginas leídas no mencionan
  tasa)**.
* **Tipo**: pedir **certificación literal** (copia íntegra del asiento con notas marginales), no extracto ni
  negativa, salvo que se busque otra cosa.
* **Interés**: se presume en quien solicita (art. 17 RRC); solo los datos restringidos (filiación no matrimonial o
  desconocida, adopción…) piden autorización especial. Si la partida puede contener esos datos (p. ej. un hijo
  natural), dilo en la solicitud y prepara la justificación (descendiente directo).
* **Consulta directa de libros**: una instrucción de la DGRN de 2008 permite negar la consulta directa y masiva de
  libros (p. ej. de defunciones) para investigación histórica y ofrecer certificaciones en su lugar ([resumen],
  encuesta). Pide asientos concretos, no "revisar el libro".
* **Libros antiguos fuera del registro**: algunos registros han entregado libros del siglo XIX a archivos
  históricos provinciales o municipales **(SIN VERIFICAR por provincia)**: si el registro no responde, pregunta al
  AHP. FamilySearch tiene registros civiles municipales filmados de varias provincias (*Municipal Records*,
  asistido).

## 3. Borradores de solicitud (`drafts/`)

* **Solo de personas fallecidas** (lo exige la skill, no la ley): hace falta constancia de la defunción (partida,
  mención como difunto en otro acto) o un nacimiento de hace más de 100 años. Si la persona nació hace menos de
  100 años y no consta su defunción, **no se pide**: se avisa al usuario.
* El borrador lleva: registro civil destinatario (municipio; si es pedanía o antiguo juzgado de paz, nota de dónde
  pueden estar hoy los libros), tipo de certificación (literal), datos del asiento (nombre, apellidos, fecha y lugar;
  tomo y folio si se conocen por un índice), finalidad ("investigación familiar"), parentesco del solicitante si
  hace falta, forma de entrega.
* El usuario firma y envía; nada sale del registro de la skill. Cuando llegue, va a `inbox/` con el ID de la
  petición.

## 4. Qué trae cada inscripción (para leerla)

* **Nacimiento**: fecha y hora, lugar (calle y número), padres con naturaleza, edad, estado, oficio y domicilio,
  **abuelos paternos y maternos con su naturaleza**, testigos; notas marginales (matrimonio y defunción en
  inscripciones posteriores a ciertas reformas: **SIN VERIFICAR desde cuándo se anotan**).
* **Matrimonio**: contrayentes con edad, naturaleza, padres; desde 1871 hasta 1875 hubo matrimonio civil
  obligatorio; después, el canónico se transcribe al Registro **(SIN VERIFICAR fechas exactas)**.
* **Defunción**: fecha, causa, edad, estado y cónyuge, padres (a veces "se ignoran"), domicilio, si testó, lugar de
  enterramiento. Los datos de padres y edad los da un declarante: información secundaria.
