# Módulo genérico: cualquier lugar de España sin módulo propio

Para preguntas fuera de Navarra, Orihuela-Alicante, Murcia, Ciudad Real, León noroeste y Jaén. Es un método, no un
catálogo: cada dato que encuentres se añade al nomenclátor (`assets/nomenclator/`) con su fuente y estado.

## 1. Fijar la jurisdicción del lugar en la fecha

1. **Municipio y entidad**: el nombre de Gramps puede ser una aldea, un barrio, una parroquia o una provincia. Con
   las coordenadas y Madoz (*Diccionario geográfico-estadístico-histórico*, 1845–1850, en Internet Archive:
   `gr.py ia-grep`), identifica a qué municipio y a qué parroquia pertenecía. Madoz suele decir la parroquia, el
   obispado y el partido judicial de cada lugar a mediados del XIX.
2. **Diócesis en la fecha**: el **Concordato de 1851** y los arreglos de 1949–1966 (tras el Concordato de 1953)
   cambiaron muchos límites para ajustarlos a las provincias. Busca para la diócesis actual su historia de límites
   (Catholic-Hierarchy, GCatholic: "Territory added/lost"; la web de la diócesis). Ejemplos verificados: Navarra
   1955, Laciana/Babia 1954, Jijona 1957.
3. **Fuente de época** cuando la frontera sea dudosa: relaciones de parroquias de un obispado (como el libro de
   Pamplona de 1753 o el cuadro de Oviedo de 1892), sínodos, guías del clero, *Guía eclesiástica*. Suelen estar en
   bibliotecas digitales regionales o en Internet Archive.
4. **Territorios exentos**: órdenes militares (prioratos de Uclés, San Marcos de León, Calatrava, Alcántara),
   abadías nullius, jurisdicciones palatinas y castrenses: la documentación de curia está en otro sitio.

## 2. Dónde están los libros

* Primero la **diócesis actual**: muchas han centralizado los libros antiguos (archivo diocesano o histórico
  diocesano); otras los dejan en las parroquias. Busca su página de archivo, normas y horario (`gr.py page`).
  Antes, mira `fuentes-acceso.md` §6: índices y archivos en línea ya localizados (San Sebastián, Vitoria, Mallorca,
  Barcelona, Girona, Palencia, Barbastro, Tarragona, Madrid; Galicia, Álava, Badajoz, Córdoba, Canarias…).
* **Censo-Guía de Archivos** (censoarchivos.cultura.gob.es): fichas de archivos parroquiales y diocesanos con
  fondos y fechas.
* **FamilySearch** (asistido): busca el lugar en el catálogo y anota los rangos de cada película; la nota
  "Microfilm de manuscritos en el Archivo …" dice dónde estaban los originales al filmar.
* **PARES**: la sección "Protocolos y Padrones" de la Chancillería de Valladolid contiene algunos libros
  parroquiales sueltos con imagen (p. ej. bautismos de 1562–1656 de parroquias de Cantabria y Burgos; verificado en
  la encuesta). Prueba `gr.py pares-search "<lugar> bautismos"` antes de dar un libro por inaccesible.
* **Pérdidas** de 1936–1939 y de otras guerras: comprueba antes de planificar (Censo-Guía, la diócesis, estudios
  locales).

## 3. Series por tipo de territorio

| Territorio | Catastro de Ensenada | Hidalguía | Notas |
|---|---|---|---|
| Corona de Castilla (salvo Vascongadas y Canarias) | Sí (PARES, Respuestas Generales; libros locales en AHP) | Valladolid (norte del Tajo) o Granada (sur) | Padrones de distinción de estados |
| Navarra | No | Tribunales Reales (AGN) | Libros de fuegos; ver módulo |
| Vascongadas | No | Juntas y diputaciones forales, Valladolid (Sala de Vizcaya) | Hidalguía universal en Vizcaya y Guipúzcoa (sin verificar alcance) |
| Corona de Aragón (Aragón, Cataluña, Valencia, Mallorca) | No | Audiencias; Real Acuerdo | Equivalente (Valencia), Catastro (Cataluña), Única Contribución (Aragón): sin verificar |
| Canarias | No | Audiencia de Canarias | Matrículas de extranjeros (Las Palmas, estudiadas) |

* **Protocolos**: archivo histórico provincial (salvo excepciones: Madrid tiene Archivo Histórico de Protocolos;
  Navarra, el AGN; algunos en archivos municipales o de distrito notarial).
* **Padrones, quintas, actas**: archivo municipal; FamilySearch tiene *Municipal Records* de varias provincias.
* **Registro Civil** desde 1871: `registro-civil.md`.
* **Nobleza, órdenes, Inquisición, militares, emigración**: PARES (autónomo) y `registros-espana.md`.

## 4. Lengua

Castellano y latín en general; catalán en Cataluña, Baleares y la Franja; valenciano en Valencia; gallego raro en
libros; euskera casi nunca escrito en partidas, pero sí en nombres y apodos. Ver `paleografia.md`.

## 5. Al terminar

Añade el lugar al nomenclátor (región `otros` o un archivo nuevo si son varios lugares de una zona) con fuentes y
estados, y ejecuta `gr.py nomenclator --validar` y `gr.py nomenclator --arbol <árbol> --emparejar`.
