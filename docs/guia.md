# Guía de uso de Solariego

Supone que ya has [instalado la skill](../README.md#instalación) y que tienes Claude Code abierto en la carpeta de tu
registro. No hace falta aprenderse ninguna orden: se lo pides en español y la skill usa las que necesita.

- [Qué pedirle](#qué-pedirle)
- [Una investigación, paso a paso](#una-investigación-paso-a-paso)
- [Lo que te toca hacer a ti](#lo-que-te-toca-hacer-a-ti)
- [Cómo leer sus conclusiones](#cómo-leer-sus-conclusiones)
- [Llevar los cambios a Gramps](#llevar-los-cambios-a-gramps)
- [Consejos](#consejos)
- [Si algo falla](#si-algo-falla)
- [Todas las órdenes](#todas-las-órdenes)

## Qué pedirle

| Quieres… | Dile, por ejemplo |
|---|---|
| Elegir por dónde empezar | «¿Qué preguntas de mi árbol merece la pena investigar?» |
| Subir una generación | «¿Quiénes eran los padres de I0123?» |
| Saber si un dato aguanta | «¿Es segura la identificación de I0123 con la bautizada en 1702?» |
| Leer una partida | «Transcribe esta partida» (con la ruta de la imagen) |
| Orientarte en un lugar | «¿Dónde están los libros parroquiales de Daimiel hacia 1650?» |
| Entender a una familia | «¿Quiénes eran los padrinos de los hijos de F0045?» |
| Preparar un viaje al archivo | «Prepárame la hoja de visita del archivo diocesano» |
| Retomar lo que dejaste | «¿Cómo vamos con el proyecto de los Ficticio?» |

Usa el **ID de Gramps** (I0123 para una persona, F0045 para una familia) siempre que puedas: evita confusiones con los
homónimos.

## Una investigación, paso a paso

Cada pregunta es un **proyecto** con su carpeta. Pasa por ocho fases, y la skill **se para y te pregunta** en las marcadas
con ⏸.

| Fase | Qué hace la skill | Qué haces tú |
|---|---|---|
| 1. Elegir ⏸ | Lee tu árbol y propone de 3 a 6 preguntas | Eliges una |
| 2. Auditar ⏸ | Lee las partidas que ya tienes y las compara con Gramps | Ves qué está verificado, qué choca y qué llama la atención |
| 3. Planificar ⏸ | Dice qué documentos podrían responder, dónde están y qué probabilidades hay | Decides si se sigue |
| 4. Buscar | Busca por su cuenta y te prepara lo demás | Haces las búsquedas y las visitas que puedas |
| 5. Analizar | Ordena las pruebas, compara hipótesis y descarta homónimos | — |
| 6. Verificar | Una relectura a ciegas y un revisor que intenta echar abajo la conclusión | — |
| 7. Redactar | Escribe el informe (PDF) y un GEDCOM | Lo lees |
| 8. Volver a Gramps ⏸ | Te da una lista de cambios | Aplicas los que quieras |

De la 5 se vuelve a menudo a la 4: al analizar aparece algo que falta por buscar. **Un proyecto puede quedarse abierto
meses**, a la espera de una visita, y retomarse cuando quieras. Que una pregunta no se pueda resolver también es un
resultado.

## Lo que te toca hacer a ti

### Tandas de búsquedas

Cuando algo exige cuenta (FamilySearch, Raíces Reino de Valencia…) o no admite robots, la skill te prepara una **tanda**: una
lista de unas diez búsquedas como mucho, en el archivo `assisted-requests.md` del proyecto.

1. Haz las que puedas, en el orden en que vienen.
2. Guarda las capturas en la carpeta `inbox/` del proyecto, con un nombre que **empiece por el número de la petición**:
   `T2-04-bautismo.jpg`.
3. Dile «he hecho la tanda 2», y cuéntale lo que no salió.

**Búsquedas que hace ella en tu navegador (opcional).** Algunas webs no prohíben que un agente busque por ti. En esas,
la skill puede hacer las peticiones de la tanda en tu Chrome, con la sesión que tú dejas iniciada.

- Necesita Claude in Chrome: se activa con `/chrome` o con `@browser` en Claude Code.
- La skill trae una lista de sitios con el veredicto de cada uno, sacado de sus condiciones de uso y de su robots.txt.
  Puedes verla con `gr.py navegador`.
- Tú decides cuáles activar, en el archivo `navegador.yaml` de tu registro. Al principio no hay ninguno activado.
- Los sitios cuyas condiciones lo prohíben no se pueden activar.
- Esas peticiones aparecen aparte en la tanda: no tienes que buscarlas.
- Mientras trabaja, la skill se limita a buscar y leer en una pestaña nueva: no escribe nada en la web, no abre árboles ni
  perfiles, respeta el cupo diario y se para ante cualquier comprobación.

**Lo que no aparece también cuenta.** Di siempre qué buscaste exactamente: en qué parroquias, en qué años y con qué grafías. Un
«no está» sin eso no sirve para descartar nada.

### Visitas a archivos

En `visitas/` hay una hoja por archivo que junta lo de **todos tus proyectos**, ordenado por libro y folio, para aprovechar
la mañana. A la vuelta, deja las fotos en `inbox/` con el número de la entrada (`V03-folio-12v.jpg`).

### Registro Civil

Te deja el borrador de la solicitud en `drafts/`, con tus datos en blanco. **Nunca envía nada**: la mandas tú.

## Cómo leer sus conclusiones

| Nivel | Qué quiere decir |
|---|---|
| **Probado** | Se ha buscado donde había que buscar, lo dicen documentos fiables leídos dos veces y nada lo contradice |
| **Probable** | Todo apunta ahí, pero falta algo: solo hay una fuente, o solo índices |
| **Posible** | Una pista. No la pases al árbol como un hecho |
| **Descartado** | Los documentos lo excluyen |

Con solo índices, sin ver la partida, nada pasa de *probable*. Los padrinos y testigos, por sí solos, tampoco. Y *probado* no
quiere decir seguro para siempre: un documento nuevo puede cambiarlo.

## Llevar los cambios a Gramps

La skill no escribe en tu árbol. Deja dos archivos en `arboles/<tu árbol>/propuestas/`:

- **`propuestas.md`**: qué cambiar, persona por persona, con la prueba de cada cosa. En la columna *Tu decisión* escribe
  «hecho» o «no».
- **`informe-gramps.xlsx`**: limpieza general (confianza de las citas, jerarquía de lugares, repositorios).

Haz una copia de seguridad de Gramps antes de aplicar muchos cambios. Cuando acabes, exporta el árbol de nuevo y dile «he
actualizado Gramps».

## Consejos

Lo que más ha ayudado en las investigaciones reales:

- **Pon nombre a las fotos**: `BAUTISMO JUAN FICTICIO 1730.jpg`. La skill enlaza cada imagen con su persona por el nombre del
  archivo.
- **Anota en Gramps a los padrinos y testigos, con su cargo.** «Ciudadano», «notario» o «caballero» dicen de qué clase era la
  familia, y eso dice en qué papeles buscarla.
- **Mete en la carpeta libros, revistas e índices en PDF.** En un caso, parte de la respuesta llevaba tiempo en una revista
  que nadie había mirado.
- **Discútele las conclusiones** y propón tus ideas. El mejor giro de una de ellas vino del dueño del árbol.
- **Dile lo que ya sabes**: si un archivo no busca en los márgenes, si un índice está casi completo, si una web tiene cupo.

## Si algo falla

| Ocurre | Haz esto |
|---|---|
| «No está importado» | Pídele que importe el árbol. Hazlo también siempre que cambies algo en Gramps |
| «Formato de export no reconocido» o un GEDCOM | Ábrelo en Gramps y expórtalo como Gramps XML (`.gramps`) |
| `PROTEGIDA` o «BLOQUEADO por la protección» | Es la barrera que cuida tus carpetas. No hay nada que arreglar |
| `BLOCKED` o `ROBOTS` | Esa web no admite agentes. La búsqueda pasará a tu próxima tanda |
| No se puede escribir el `.xlsx` | Está abierto en Excel: ciérralo |
| Lee mal una partida | Dale la imagen original, no una foto de la pantalla, y dile qué ves tú |
| Dos personas mezcladas | Díselo con sus ID de Gramps |

## Todas las órdenes

Solo hacen falta si prefieres la línea de órdenes. Todas empiezan igual, desde la carpeta de tu registro:

```
.venv\Scripts\python.exe -I "%USERPROFILE%\.claude\skills\solariego\scripts\gr.py" <orden>
```

`<orden> -h` enseña sus opciones.

### Montar y proteger

| Orden | Para qué |
|---|---|
| `registro-nuevo <carpeta> [--git] [--venv]` | Crear un registro vacío |
| `arbol-nuevo <árbol> --export <archivo> [--documentos <carpeta>]` | Dar de alta un árbol de Gramps |
| `proteccion --aplicar`, `proteccion --probar` | Proteger tus carpetas y comprobar que lo están |
| `arbol-importar <árbol>` | Leer el árbol, o volver a leerlo tras cambiarlo |
| `medios-indexar <árbol>` | Hacer el índice de tu carpeta de documentos |

### Consultar el árbol

| Orden | Para qué |
|---|---|
| `persona <árbol> <ID o nombre>` | Ficha completa de una persona |
| `linea <árbol> <ID> --gen N` | Antepasados, con el respaldo de cada vínculo |
| `entorno <árbol> <persona o familia>` | Padrinos y testigos: quién tenía cargo y si eso se sale de lo normal |
| `notas <árbol>` | Tus notas, clasificadas (dudas, índices, razonamientos…) |
| `medios <árbol> [--texto X]` | Buscar entre tus documentos, o confirmar de quién es uno |
| `doc-grep <árbol> <texto>` | Buscar dentro de tus PDF |
| `auditoria <árbol> <ID> --gen N` | Qué revisar de una línea, por prioridad |
| `genhelper <árbol> inconsistencias\|extremos\|testigos` | Conector opcional con GenHelper |

### Llevar un proyecto

| Orden | Para qué |
|---|---|
| `new <proyecto> --arbol <árbol> --titulo "…"` | Crear un proyecto |
| `tanda <proyecto>` | Preparar la tanda o recoger lo que has hecho |
| `navegador` | Ver los sitios del modo navegador, cuáles has activado y el cupo de hoy |
| `hoja-visita [archivo]` | Preparar las hojas de visita |
| `solicitud-rc <proyecto> …` | Borrador para el Registro Civil |
| `inbox <proyecto>` | Ver lo que falta por procesar |
| `log <proyecto> …` | Apuntar una búsqueda |
| `check <proyecto>` | Comprobar que las conclusiones se sostienen |
| `afirmar <proyecto>` | Guardar las conclusiones en el árbol de investigación |
| `gedcom <proyecto>`, `pdf <archivo>` | Exportar a GEDCOM 7 o a PDF |
| `propuestas <árbol>`, `informe-gramps <árbol>` | Preparar los cambios para Gramps |

### Buscar y leer

| Orden | Para qué |
|---|---|
| `nomenclator <lugar> --anio N` | Parroquia, diócesis y archivo de un lugar en una fecha |
| `pares-search`, `pares-desc` | Catálogo de los archivos estatales (PARES) |
| `ia-search`, `ia-files`, `ia-grep` | Libros de Internet Archive |
| `film-sheet`, `film-page` | Hojear un volumen escaneado de Internet Archive |
| `page`, `fetch` | Leer o descargar una web que lo permita |
| `wd-find`, `wd-sparql` | Wikidata |
| `crop`, `tiles` | Recortar y ampliar una imagen para leerla |

### Poner a prueba la skill

| Orden | Para qué |
|---|---|
| `lectura-banco`, `lectura-puntuar` | ¿Lee bien la letra antigua? La compara con lo que tú pasaste a Gramps |
| `calibracion-proponer`, `calibracion-ocultar`, `calibracion-revelar` | ¿Llega a la respuesta correcta? Le oculta un tramo de tu árbol y le pide reconstruirlo |
