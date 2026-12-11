# Fuentes en línea para España: qué puede usar el agente y qué es asistido

Origen: encuesta de acceso del 2026-12-04 (en inglés, traducida y resumida aquí) y comprobaciones del paso 5 de la
construcción (2026-12-04). Las webs cambian: si una fuente se comporta distinto, actualiza la fila con la fecha.

**Cómo se hizo**: solo búsqueda web, lectura de páginas y la herramienta honesta (`gr.py page`, `gr.py
pares-search`), que se identifica como `genealogy-research-skill/0.1 (AI-assisted genealogy research agent;
Claude)`, respeta robots.txt como ClaudeBot y se para ante BLOCKED/ROBOTS. Sin inicios de sesión, sin CAPTCHAs, sin
reintentos tras un bloqueo, sin nombres de personas en las consultas.

**Marcas**: **verificado** = página o robots.txt abiertos; **[resumen]** = solo texto de un buscador;
**BLOQUEADO (cómo)** = el sitio rechazó al agente honesto y no se reintentó. "Nombres IA" = si robots.txt nombra
ClaudeBot, Claude-User, Claude-Web o anthropic-ai.

**Modo**: **auto** (el agente lo consulta), **navegador** (lo hace el agente en el Chrome del usuario si el sitio
está activado: `modo-asistido.md` §1.1 y §7 aquí), **asistido** (el usuario busca y deja el archivo en `inbox/`),
**visita** (hoja de visita), **solicitud** (borrador en `drafts/`).

## 1. Tabla resumen

| Fuente | Ámbito | Contenido / años | Acceso | Agente y robots | Modo |
|---|---|---|---|---|---|
| **PARES** (pares.cultura.gob.es) | España | AHN, AGS, Chancillería de Valladolid, Nobleza, AGI, CDMH… muchos con imagen | Libre | **OK**. robots `*` bloquea `/*docroot/` y `/man/eu|gl|ca|va/`; sin nombres IA. Búsqueda con `gr.py pares-search` (lenta, a veces > 3 min). La antigua `pares.mcu.es` ya no busca (2026-12-04) | auto |
| PARES Catastro de Ensenada (/catastro/) | Corona de Castilla | Respuestas Generales (copia de Simancas), 350.000 imágenes | Libre | Páginas OK; **el buscador de localidades da "error al conectar con la Base de Datos"** (2026-12-04, dos veces, también con la consulta exacta del formulario). `pares-search "Respuestas generales <lugar>"` no devuelve nada | auto (cuando funcione) / asistido |
| PARES Movimientos Migratorios | Emigrantes | Listas de pasajeros (Veracruz), licencias a Cuba y Puerto Rico, Registro de Extranjeros de México, Montevideo, Rosario | Libre | Páginas OK | auto |
| Internet Archive | Impresos | Madoz (1845–50: series `diccionariogeogr01mado`… y `b22012412_00NN`), historias locales, obras de referencia | Libre | **OK**; robots bloquea solo /control/ y /report/ | auto |
| BOE | Legislación | Textos consolidados | Libre | OK; sin nombres IA | auto |
| Archivo Diocesano de Pamplona (iglesianavarra.org) | Navarra | Libros sacramentales centralizados y microfilmados desde el XVI | Sala con cita; copias con fecha exacta; "No se realizan búsquedas" | Páginas OK; sin nombres IA | visita / solicitud |
| Archivos Eclesiásticos de Tudela | Navarra (Tudela) | Catedral, diocesano y parroquias | Presencial, jueves y viernes | robots.txt 404 | visita |
| Archivo Real y General de Navarra – Archivo Abierto | Navarra | Procesos de los Tribunales Reales (> 100.000), protocolos, libros de fuegos [resumen] | Libre [resumen] | **BLOQUEADO**: respuesta 202 vacía (desafío) y robots.txt 403 "Acceso bloqueado" | asistido |
| culturanavarra.es | Navarra | Boletines y revistas | Libre | **robots: ClaudeBot Disallow /** | asistido |
| Archivo Diocesano de Orihuela (archivodiocesano.com) | Orihuela-Alicante | Originales de 4 parroquias de Orihuela; copias digitales del resto; app "Archivo Digital" | Información libre; app con registro | Web OK (sin nombres IA); app con login: fuera de alcance | asistido / solicitud |
| **Raíces Reino de Valencia** (raicesreinovalencia.com, «Índices sacramentales») | Arzobispado de Valencia, obispados de Orihuela-Alicante y Segorbe-Castellón | Índices de bautismos y matrimonios «prácticamente completos», defunciones incompletas; fichas con libro, folio, fecha y nombre de pila de los padres (los matrimonios, sin padres; las defunciones de Alicante, solo libro y folio); indexado desde el libro sacramental | Registro gratuito; cupo diario por usuario (unas 30 consultas según un usuario, 2026-12; otro decía 10–15) | Web OK (robots solo cierra carpetas técnicas, 2026-12-04); consulta con usuario y clave: fuera del alcance del agente. Según un usuario, con arxparrvalencia cubre casi todos los libros sacramentales del ADO (2026-12-05) | navegador (cupo: 15 fichas) / asistido |
| Raíces Reino de Valencia, sección Registro Civil (listado público) | Comunidad Valenciana | PDFs del pre-registro civil municipal 1841–1870 (Alicante, Elche, Orihuela, Ibi, Alzira, Requena, Vila-real…) y bases indexadas públicas (Xixona, Alicante, Relleu, Santa Pola, Xàtiva…); «Censos prov. de Alicante» (174 censos y padrones de pueblos) | Libre, sin cuenta | Web OK; leído y descargado por el agente (2026-12-05) | auto |
| Raíces Reino de Valencia, sección Protocolos (buscadores públicos, dentro de un `iframe`) | Comunidad Valenciana | Notarios por población (archivo y, a veces, signatura) y **búsqueda por palabra en la descripción del documento** (testamentos, cartas dotales…; sobre todo del Archivo Diocesano de Orihuela). Cómo: `regiones/orihuela-alicante.md` | Libre, sin cuenta | Web OK; leído por el agente (2026-12-11) | auto |
| Índices sacramentales (arxparrvalencia.org; fichas «Archivos diocesanos de Orihuela-Alicante y València») | Orihuela-Alicante y Valencia (Jijona y Torremanzanas comprobados) | Índices hechos con el servicio de archivos parroquiales de Valencia, "acceso abierto"; desde el **libro índice** («no cotejados con las partidas»): puede discrepar de Raíces RV | Libre (declarado) | **robots: ClaudeBot, Claude-Web, anthropic-ai Disallow /**; no leído | asistido |
| archivo.diocesisoa.org (web antigua) | Orihuela-Alicante | PDFs antiguos | — | Error 500 en todas las páginas | — |
| Archivo Municipal de Alicante | Alicante | Buscador de fondos (signaturas); privilegios 1366–1811, actas desde 1709, cartas 1665–1842, pleitos; Matrícula de los Tabarquinos 1769 | Catálogo libre; documentos en sala con cita | alicante.es sin nombres IA, crawl-delay 10 | auto (catálogo) / visita |
| Archivo Histórico Municipal de Elche | Elche | Registro civil municipal 1841–1870, actas 1736–1924, padrones, en línea [resumen; confirmado por prensa 2026-12-04] | Libre [resumen] | URL del archivo sin localizar; elche.es sin nombres IA | asistido hasta localizarla |
| Archivo Histórico de Orihuela | Orihuela | Digitalización de 80.000 imágenes anunciada [resumen] | ? | Sin catálogo en línea | visita |
| Archivo Diocesano de Cartagena-Murcia | Murcia | Origen de las películas de FamilySearch | Presencial | robots permite todo; sin página del archivo | visita |
| **Genae** (genae.org/buscar; antes indexacionmurcia.es) | Diócesis de Cartagena-Murcia | Índice sacramental con búsqueda fonética; fichas con parroquia, libro, acta y folio | Libre, sin registro (según el usuario, 2026-12-05) | robots `*` cierra todo salvo portada, `/buscar/ayuda` y `/colaborar` (la ayuda se lee: ver `modo-asistido.md`); el buscador, `/cobertura` y `/estadisticas`, solo para Googlebot y Bingbot (2026-12-05). Los libros en «Reindexar» sí se buscan (prueba del usuario, 2026-12-06) | asistido |
| Archivo Municipal de Murcia (archivo.murcia.es) | Murcia ciudad | Fondos desde 1266; 90 padrones y 521 libros de enterramiento digitalizados [GeneaHub] | Libre [GeneaHub] | **robots excluye a la skill** (2026-12-05) | asistido |
| AGRM (archivogeneral.carm.es) | Murcia | Catálogo con filtro "solo digitalizados" [resumen] | Libre [resumen] | **BLOQUEADO**: CAPTCHA de Radware en la portada; robots bloquea fichas y listas de resultados | asistido |
| AHD Ciudad Real | Ciudad Real | Libros parroquiales (filmados por FamilySearch) [resumen] | Lunes a viernes 11–13 con cita | diocesisciudadreal.es sin robots; `archivo.diocesisciudadreal.es` con certificado TLS autofirmado: no se fuerza | visita / asistido |
| AHD León | León | Libros sacramentales; sin catálogo en línea | Presencial | robots permite todo | visita |
| Archivo Diocesano de Astorga | Astorga, Bierzo | Libros sacramentales; formulario en línea de solicitud de partidas | Lunes a miércoles 9–13 con cita, máx. 3 | robots.txt vacío | solicitud / visita |
| AHD Oviedo | Oviedo (y León hasta 1954) | Archivo diocesano | Citas solo por correo el día 20 de cada mes; cerrado agosto–septiembre | robots permite todo | visita |
| AHD Jaén | Jaén | Libros sacramentales y expedientes matrimoniales | Horario de tarde en invierno; cerrado en agosto | robots bloquea /wp-admin/, /clero/ | visita |
| AHP León / Ciudad Real / Jaén | 3 provincias | Protocolos (Ciudad Real desde 1559), Catastro (León) | Presencial | Webs regionales sin nombres IA; catálogo de Ciudad Real no localizado (2026-12-04). León y Jaén: filas siguientes | visita |
| **SIEGA** (siega.jcyl.es/opac) | Castilla y León | Catálogo del Archivo General y de los 9 AHP (León incluido), filtro "con objetos digitalizados" | Libre | Página OK (2026-12-05); búsquedas por formulario POST sin probar | auto (catálogo) / visita |
| **@rchivAWeb** (ws096.juntadeandalucia.es/archivaWeb) | Andalucía | Catálogo de los archivos de la Junta (AHP y Archivo General de Andalucía), 2,4 millones de documentos, parte con imagen | Libre; servicios con Cl@ve | Portada OK (2026-12-05); la lista de archivos se carga con JavaScript (AHP Jaén: secundario) | auto (catálogo) / navegador (lista de archivos) / asistido |
| Chancillería de Granada | Sur del Tajo | Catálogos en línea de hidalguías y pleitos, índice de recibimientos (según su FAQ); PDF *Hidalgos y ejecutorias* | Libre | URL del buscador y robots sin comprobar | por comprobar |
| Archivo General Militar de Segovia | España | Expedientes personales XVII–XX | Por solicitud | Sin índice nominal en línea | solicitud |
| Biblioteca Virtual de Defensa | España | Escalafones, anuarios, mapas | Libre | No se lee sin JavaScript; sin robots real | asistido (navegador pendiente: §7) |
| Hispana; BVPB | España | Agregador; libros digitalizados | Libre | **robots: ClaudeBot, Claude-Web, anthropic-ai Disallow /** | asistido |
| Biblioteca Digital Hispánica (BNE) | España | Fondos digitalizados | Libre | **BLOQUEADO**: 403 "Verificación de seguridad" y robots `*` Disallow / | asistido |
| Biblioteca Digital de Castilla y León | León | Libros y prensa | Libre | robots excluye a ClaudeBot | asistido |
| Biblioteca Virtual de Asturias | Asturias | Impresos (p. ej. el cuadro de parroquias de Oviedo de 1892) | Libre | PDF leído el 2026-12-04 | auto (comprobar robots al usarla) |
| INE, Censo de Floridablanca 1787 | España | 7 tomos en PDF (recuentos, no nominal) | Libre | ine.es no accesible (error de cadena TLS) | asistido |
| FamilySearch | España | Ver §3 | Cuenta gratuita | Sin nombres IA; robots bloquea resultados de catálogo, `/ark:/61903/1:` y `/2:`, árbol y búsqueda; **condiciones de uso: asistido** | asistido (navegador **no**: §7) |
| MyHeritage, Ancestry, Geneanet | — | Índices (Navarra en MyHeritage) | De pago | — | asistido (si el usuario tiene cuenta; navegador **no** en MyHeritage y Ancestry, pendiente en Geneanet: §7) |

## 2. Lo regional, en los módulos

Jurisdicciones, custodia y series propias de cada zona están en `regiones/` y, por lugar, en `gr.py nomenclator`.

## 3. FamilySearch: colecciones para España (asistido; datos de buscador)

| Colección | Tipo |
|---|---|
| Spain, Catholic Church Records, 1307-2005 (1784529) | Imágenes por parroquia, parcialmente indexada |
| Spain, Baptisms, 1502-1940 (1500692) | Índice antiguo, sin imágenes ni ampliaciones |
| Spain, Deaths, 1600-1920 (1500694) | Índice, sin imágenes |
| Spain, Diocese of Cartagena, Catholic Church Records, 1503-1969 (2345225) | Imágenes, parcialmente indexada |
| Spain, Diocese of Albacete, 1504-1979 (1431011) | Imágenes |
| Spain, Catastro de Ensenada, 1749-1756 (1851392) | Imágenes |
| Spain, Municipal Records: Alicante 1762-1921 (2014774), Murcia 1500-1924 (2015363), León 1642-1897 (2015360), Jaén 1519-1941 (2015358); padrones de Ciudad Real en el catálogo | Imágenes (navegación) |
| Spain, Civil Records, 1475-2005 (4474509) | Alcance sin comprobar |

Muchas películas llevan la nota de que las imágenes solo se ven en un centro de FamilySearch o con sesión iniciada.
El catálogo por lugar dice, para cada película, "Microfilm de manuscritos en el Archivo …": es la pista de dónde
estaban los originales.

## 4. Registro Civil

Ver `registro-civil.md` (marco legal y práctica comprobados el 2026-12-04). mjusticia.gob.es: robots bloquea GPTBot,
PerplexityBot y Amazonbot; no nombra a Claude; `*` permite todo salvo las páginas de búsqueda. La FAQ de la sede
electrónica (SERECI) devolvió una página de error.

## 5. Puntos de la encuesta: estado

| # | Punto | Estado (2026-12-04) |
|---|---|---|
| 1 | Cobertura de los índices de arxparrvalencia | **Abierto**: robots excluye a Claude; lo comprueba el usuario (asistido). Alternativa con cuenta: Raíces Reino de Valencia (declarado completo para el ADO por un usuario, 2026-12-05) |
| 2 | Jijona en 1957 | **Resuelto**: de Valencia a Orihuela con su arciprestazgo (decreto 6-6-1957; efectivo 1-10-1957) |
| 3 | Diócesis histórica de los pueblos navarros (Mendavia, Piedramillera, Learza…) | **Resuelto**: Pamplona (libro del obispado de 1753); no están en la lista de Calahorra |
| 4 | Imágenes en Archivo Abierto (AGN) | **Abierto**: portal bloqueado para el agente |
| 5 | Palacios del Sil y Matalavilla | **Resuelto**: Oviedo, arciprestazgo de Laceana (cuadro de 1892) |
| 6 | Padrones y protocolos digitalizados del AGRM | **Abierto**: CAPTCHA |
| 7 | Web del archivo de Elche | **Medio**: la prensa confirma registro civil 1841–1870 y actas en línea; URL sin localizar |
| 8 | Catálogos en línea de los AHP de Ciudad Real, Jaén y León | **Medio** (2026-12-05): León en SIEGA (verificado); Jaén en @rchivAWeb (secundario); Ciudad Real sin localizar |
| 9 | Imágenes de expedientes de Órdenes Militares en PARES | **Abierto** (las dos muestras, sin imagen) |
| 10 | Buscador de la Chancillería de Granada | **Medio**: existe (FAQ oficial); URL y robots sin comprobar |
| 11 | Buscador de localidades del Catastro en PARES | **Abierto**: sigue con error de base de datos |
| 12 | Películas de FamilySearch de Daimiel, Viso del Marqués, Linares, Jabalquinto | **Abierto** (asistido) |
| 13 | Regla legal de "100 años" en el Registro Civil | **Resuelto**: no existe en los textos leídos (ver `registro-civil.md`) |
| 14 | Copia en línea del censo de Godoy (1797) | **Abierto** |

## 6. Otras zonas: índices diocesanos y archivos en línea (lista de GeneaHub, 2026-12-05)

Revisión de geneahub.com/es/recursos (36 enlaces; los de nuestras zonas ya están en §1 y en los módulos). Para un
árbol fuera de esas zonas, mira aquí antes de buscar desde cero. Acceso comprobado con `gr.py page` el 2026-12-05,
solo la portada o la página de búsqueda (sin consultas con nombres). Lo que dice "[GeneaHub]" no se ha visto en la
fuente.

**Índices sacramentales y archivos diocesanos**

| Fuente | Ámbito | Contenido | Agente | Modo |
|---|---|---|---|---|
| Méndez Mendé, índices de partidas (artxiboa.mendezmende.org/es/busque-partidas-sacramentales.html) | Diócesis de San Sebastián (Gipuzkoa) | 1.964.694 partidas, 1498–1900; posteriores a 1901, solo en el archivo | Página OK | auto (formulario por comprobar) |
| AHDV, SIGA-AKIS (internet.ahdv-geah.org/paginas/indexacion/n_indexacion.php) | Diócesis de Vitoria (Álava) | Registros sacramentales indexados 1481–1900, búsqueda simple y avanzada, listas de localidades por sacramento | Página OK | auto (formulario por comprobar) |
| Archivo Capitular de Mallorca (blog.catedraldemallorca.org) | Catedral de Palma | Índices en PDF de bautismos, matrimonios y defunciones, 1533–1913; los libros, en sala | Página y PDF OK | auto |
| Dispensas matrimoniales del Arxiu Diocesà de Barcelona (archive.org, `indices-1480-1900`) | Diócesis de Barcelona | Índices de expedientes 1480–1900 en imagen | Internet Archive OK | auto. **Subida por un particular**: copia derivada, cita el índice del archivo |
| Archivo Capitular de la Catedral de Barcelona (archive.org, `creator:"Catedral de Barcelona"`) | Barcelona | 928 documentos, entre ellos *Llibres d'Esposalles* (impuesto de matrimonios) y libros de la Obra | Internet Archive OK | auto |
| Arxiu Diocesà de Girona (arxiuadg.org) | Diócesis de Girona | "Les consultes de llibres sagramentals parroquials es fan únicament online" | Portada OK; consulta sin comprobar (probablemente con cuenta) | navegador / asistido |
| ADDO, Archivo Diocesano de Palencia (archivodiocesanopalencia.es/archivo-sacramental-digital/) | Diócesis de Palencia | Libros sacramentales de más de 100 años digitalizados; servicio de genealogías | Página OK; condiciones sin comprobar | asistido (navegador pendiente: §7) |
| Archivo Diocesano de Barbastro-Monzón (archivodiocesisbarbastromonzon.org) | Huesca oriental | Dispensas y expedientes matrimoniales, libros parroquiales, inventario de parroquias, cumplimientos pascuales | Página OK | auto (por comprobar) |
| AHAT, Arxiu en Línia (arxiuenlinia.ahat.cat) | Archidiócesis de Tarragona | Fondos documentales | Pide iniciar sesión | navegador / asistido |
| Archivo Diocesano de Madrid (OPAC en http://88.2.213.16/portalArchivo/…) | Archidiócesis de Madrid | Búsqueda de sacramentales [GeneaHub] | Aplicación JavaScript (Odilo) en una IP sin dominio, por HTTP: no se lee | asistido (navegador pendiente: §7) |
| Archivo General Diocesano de Valladolid (archivogeneraldiocesano-va.com) | Archidiócesis de Valladolid | Buscador de bautismos, matrimonios y defunciones [GeneaHub] | **Error 500** (2026-12-05) | — |

**Archivos regionales y municipales**

| Fuente | Ámbito | Contenido | Agente | Modo |
|---|---|---|---|---|
| Archivo Histórico de Euskadi / Dokuklik (artxibo.euskadi.eus) | Euskadi | Archivo del Gobierno Vasco (GeneaHub lo describe como eclesiástico: no lo es) | Página OK | por comprobar |
| Arabadok, Archivo de Álava (artxibo.araba.eus) | Álava | Catálogo: documentación foral, concejos y ayuntamientos, fondos familiares | Página OK | auto (catálogo) |
| Galiciana, Arquivo Dixital (arquivo.galiciana.gal) | Galicia | Arquivo do Reino de Galicia y otros; búsqueda por lugares, productores y materias | Página OK | auto (catálogo) |
| Archivo Provincial de Badajoz, Archivo Digital (dip-badajoz.es) | Badajoz | Protocolos, catastros (Ensenada 1761) y actas municipales | Página OK (codificación rota en partes) | auto |
| Portal de Archivos Municipales de Córdoba (portaldearchivos.dipucordoba.es) | 43 municipios cordobeses | Padrones, actas, ordenanzas | Página OK | auto |
| eSPERIA (gobiernodecanarias.org) | Canarias | AHP de Las Palmas y Santa Cruz de Tenerife, más de 5 millones de imágenes [GeneaHub] | Aplicación JavaScript: no se lee | asistido (navegador pendiente: §7) |
| Archivo Municipal de Oviedo (oviedo.es/archivo-municipal/documentos-digitalizados) | Concejo de Oviedo | Padrones de vecindad 1536–1833, hidalguías, Registro Civil 1841–1869 [GeneaHub] | Página OK | auto |
| Arquivo Municipal de Lugo | Lugo | Libros de actas 1541–1960 | Página OK | auto (poco nominal) |
| Archivo de la Catedral de Burgos (Fundación Círculo) | Burgos | Catálogo de 275.000 documentos [GeneaHub] | **403** al agente | asistido |
| Digitarq (digitarq.arquivos.pt) | Portugal | Archivos de la DGLAB: parroquiales, notariales, judiciales; 63 millones de imágenes | Página OK | auto; para el lado portugués de la frontera → `extranjeros.md` |

**Descartados o ya cubiertos**: certificados de la sede del Ministerio de Justicia (no sirven antes de 1950, ver
`registro-civil.md`); censos del INE (recuentos, no nominales); Diccionario de Abreviaturas Novohispanas de la UNAM
(Nueva España; certificado TLS que no valida, no se fuerza); PARES, Catastro, Raíces RV, arxparrvalencia y Censo-Guía,
ya en §1 y en los módulos.

**Nota sobre robots.txt** (2026-12-05): hasta esta fecha `common.py` usaba `urllib.robotparser`, que aplica la primera
regla que coincide y no entiende `*` ni `$`. Ahora sigue el RFC 9309 (gana la regla más larga; a igual longitud,
Allow; comodines). Efectos comprobados con la caché de robots: se abren la portada y la ayuda de genae.org (y la
portada de indexacionmurcia.es), y pasan a respetarse `Disallow: /*docroot/` de PARES, `/*?` de araba.eus y
`/*.pdf$` de gobiernodecanarias.org, que antes no bloqueaban nada.

## 7. Condiciones de uso para el modo navegador (leídas el 2026-12-11)

Qué dicen las condiciones de uso y robots.txt de los sitios con cuenta o que solo funcionan con JavaScript. El modo
navegador (`modo-asistido.md` §1.1) consiste en que el agente maneje el Chrome del usuario con su sesión. El
veredicto de cada sitio está en `assets/navegador.yaml`, y `gr.py tanda` lo hace cumplir. Leído con el lector web,
sin iniciar sesión; si algo se leyó de segunda mano, se dice.

| Sitio | Qué dicen | Veredicto |
|---|---|---|
| FamilySearch (condiciones del 2023-09-01, «Code of Conduct») | No usar «any software, technology, or device to perform a bulk download, to scrape content» ni para «otherwise harvest any information» sin permiso escrito; no rodear los controles de uso. La sanción puede ser perder el uso del sitio. No nombra la IA | **no** |
| MyHeritage (condiciones del 2026-04-19, versión para Israel; la global no se pudo leer) | Prohíbe los «AI agents, bots, automated systems» para acceder al servicio y «facilitate access to your MyHeritage account by any AI Tool»; licencia para uso «personal, non-commercial, and human» | **no** |
| Ancestry (2026-05-12, **de segunda mano**: la web da 403) | Prohíbe el acceso «manual, automated, or programmatic» que «exceeds the intended standard human use»; la versión de 2025 nombraba la IA | **no** |
| Geneanet | Condiciones no legibles (403); su §4.2.3 («utilisation des comptes») trata de robots | **pendiente**: que lo lea el usuario |
| Raíces Reino de Valencia | Sin aviso legal ni condiciones en la parte pública (solo «Todos los derechos reservados»). robots.txt solo cierra carpetas técnicas de Joomla. Lo de después del inicio de sesión no se ha leído | **si**; mirar lo que haya tras el inicio de sesión la primera vez |
| Arxiu Diocesà de Girona | Normativa, aviso legal y preguntas frecuentes: nada sobre robots ni IA. Consulta en línea y gratuita de lo de más de 100 años; uso no comercial citando la fuente. robots.txt permite todo. Página de registro sin leer | **si** |
| AHAT, Arxiu en Línia | Pide identificarse. El aviso legal limita a uso personal o educativo y sin cesión a terceros; nada sobre automatización. robots.txt permite todo | **si** |
| ADDO Palencia | Protección antibots (Imunify, «Content is protected»); aviso legal no legible (429) | **pendiente**: leer el aviso desde el navegador; ante un desafío, parar |
| @rchivAWeb (lista de archivos y catálogo) | Sin cuenta para el catálogo. Sus condiciones generales de uso (página de registro) permiten ver, imprimir, copiar o guardar «para fines personales y privados», piden citar la procedencia y respetar la interfaz de consulta; nada sobre automatización ni IA. Los servicios con certificado o Cl@ve, nunca | **si** |
| Biblioteca Virtual de Defensa | En mantenimiento; solo se leyó el aviso genérico del Ministerio de Defensa (reutilización libre citando la fuente), que no la nombra | **pendiente**: falta su aviso propio |
| eSPERIA | No se llegó a la web; solo el aviso genérico del Gobierno de Canarias, que no la nombra | **pendiente**: falta su aviso propio |
| OPAC del Archivo Diocesano de Madrid | Ni la web de la archidiócesis (solo JavaScript) ni el catálogo (conexión rechazada) se pudieron leer | **pendiente** |
| arxparrvalencia, Genae, Hispana, BVPB, Archivo Municipal de Murcia, culturanavarra, BDCyL | robots.txt excluye a Claude o solo admite a buscadores (§1) | **no** |
| AGRM, BNE, Archivo Abierto de Navarra | CAPTCHA, verificación de seguridad o desafío antibots (§1) | **no** |
