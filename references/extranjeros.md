# Extranjeros en España: hallar el lugar de origen en fuentes españolas

La skill sigue a un inmigrante **hasta la frontera**: identifica en documentos españoles de dónde venía, con la
forma exacta en que lo escriben, y entrega una nota de traspaso. La investigación en el país de origen no se hace
aquí: Italia (sobre todo el norte) va a la skill `genealogia-es-it`; el resto, nota de traspaso para el usuario.

"Forastero" no es "extranjero": un navarro o un aragonés en Castilla era de otro reino, pero español; se investiga con
los módulos regionales.

## 1. Orden de búsqueda

| Paso | Fuente | Qué buscar |
|---|---|---|
| 1 | **Matrimonio** en España | "natural de …", padres (a veces "difuntos" o "residentes en…"), testigos (a menudo paisanos) |
| 2 | **Expediente matrimonial** (archivo diocesano) | Para un extranjero se pedía más prueba de libertad: testigos que lo conocieran de su tierra, a veces fe de bautismo o carta de soltería de su parroquia (traducida), licencia del provisor. Es la fuente que más veces da la parroquia de origen **(SIN VERIFICAR como regla en cada diócesis)** |
| 3 | **Bautismos de los hijos** | Abuelos paternos "naturales de …": la naturaleza del padre se repite (o cambia) en cada hijo; compara todas |
| 4 | **Defunción y testamento** | "natural de …", padres, mandas a su tierra, poderes a parientes de allí, deudas con paisanos |
| 5 | **Protocolos notariales** | Poderes otorgados a alguien en el país de origen, compañías con paisanos, fletes, aprendizajes |
| 6 | **Padrones y vecindarios** | Naturaleza y años de residencia (padrones del XIX); en el XVIII, listas de vecinos con "francés", "genovés" |
| 7 | **Matrículas de extranjeros** | Ver §2 |
| 8 | **Cartas de naturaleza** y Junta de Dependencias de Extranjeros | AHN (Consejos; Estado): solo los que la pidieron (comerciantes con interés en Indias, cargos). Su ausencia no prueba nada |
| 9 | **Inquisición** | Protestantes que abjuraban ("espontáneos"), procesos de fe con genealogía y discurso de vida (AHN Inquisición; tribunales de distrito): muy ricos en lugar de origen **(SIN VERIFICAR la serie por tribunal)** |
| 10 | **Militares y Marina** | Regimientos extranjeros (irlandeses, valones, suizos, italianos) y marinería: hojas de servicio en el Archivo General Militar de Segovia; matrícula de mar en puertos |

## 2. Matrículas de extranjeros (1764 y 1791)

* **1764**: real cédula de Carlos III que manda hacer cada año en puertos y plazas de comercio una lista de los
  extranjeros, por naciones, distinguiendo **transeúntes** y **domiciliados**, con oficio, estado y religión. Se
  incumplió pronto en casi todas partes. Navarra la hizo de forma continua (24 matrículas en 27 años, 1764–1791).
* **Julio de 1791**: Carlos IV la renueva tras la Revolución francesa, con una instrucción sobre cómo hacerla y qué
  datos debía llevar. **Domiciliado**: con casa abierta o residencia fija (tres años), bienes y modo de vivir
  conocido; **transeúnte**: sin residencia fija.
* Fuente de estas reglas: A. D. Brito González, estudio de las matrículas de Las Palmas 1765–1854 (leído en la
  construcción de `genealogia-es-it`). El día exacto de la cédula de 1791 (20 o 29 de julio) está sin confirmar: cita
  "julio de 1791".
* **Dónde están**: en los archivos municipales (las hacían los ayuntamientos y justicias), a veces copias en el AHN
  (Estado, Consejos) **(SIN VERIFICAR por ciudad)**. Pregunta por ellas en la hoja de visita del archivo municipal.

## 3. Grupos frecuentes y pistas

| Grupo | Dónde y cuándo | Pistas |
|---|---|---|
| Genoveses y ligures | Alicante, Cartagena, Cádiz, Sevilla, Málaga (XVI–XVIII); Nueva Tabarca (tabarquinos, 1769–1770) | "natural de Génova" puede significar la República de Génova, no la ciudad; Matrícula de los Tabarquinos (Archivo Municipal de Alicante) → `genealogia-es-it` |
| Franceses | Todo el país; bearneses y gascones en Aragón, Navarra, Valencia; comerciantes en puertos; caldereros, panaderos | Expulsiones y matrículas de 1793 (guerra con Francia) **(SIN VERIFICAR)**; nombres castellanizados (*Juan* por *Jean*) |
| Portugueses | Frontera, Andalucía, Madrid | "natural del reino de Portugal"; la diócesis de origen suele constar |
| Irlandeses | Militares, comerciantes, estudiantes (colegios de Salamanca, Alcalá) | Informaciones de nobleza irlandesas en el AHN y en Simancas **(SIN VERIFICAR)** |
| Malteses, sicilianos, napolitanos | Puertos mediterráneos (XVIII–XIX) | Sicilia y el sur de Italia quedan fuera del foco de `genealogia-es-it`: nota de traspaso |
| Alemanes y suizos | Colonos de Sierra Morena y Andalucía (1767, Olavide), militares | Listas de colonos de las Nuevas Poblaciones **(SIN VERIFICAR la custodia)** |

## 4. Trampas

* El nombre del lugar de origen llega deformado por el oído del cura: *Saona* (Savona), *Oneglia/Oñella*, *Vic* en
  Bearn o en Cataluña. Transcribe la forma exacta y da candidatos, nunca un lugar único sin comprobar.
* El mismo hombre puede declarar sitios distintos en distintos actos (la ciudad del puerto, el pueblo, la diócesis).
  Recoge todos con su fecha y su fuente.
* El apellido castellanizado o traducido (*Rizo/Rizzo*, *Pesceto/Pescetto*) no prueba el origen; tampoco un apellido
  "italiano" prueba que la persona fuera inmigrante (puede llevar generaciones en España).
* Testigos del matrimonio y padrinos paisanos son una pista fuerte de origen (y de parentesco), pero solos no pasan
  de *probable* (`testigos.md`).

## 5. Nota de traspaso (fin del rastro en España)

En `report/traspaso-<pais>.md`:

* Persona: nombres en todas las formas en que aparece, fechas y lugares en España.
* Origen declarado: cada mención **literal**, con fecha, tipo de acto y cita; candidatos de identificación (lugar,
  municipio, diócesis actuales) con el razonamiento y su nivel.
* Padres y parientes nombrados, oficio, religión, fecha estimada de llegada.
* Fuentes españolas consultadas y no consultadas (y por qué).
* Para Italia: indicación de abrir un proyecto en `genealogia-es-it` con este archivo como punto de partida.
