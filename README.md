# Solariego

**Una skill de Claude Code para investigar antepasados en España (1563–1925) a partir de tu árbol de Gramps, sin
tocarlo nunca.**

*Solariego: del solar, la casa de donde viene una familia.*

[Guía de uso](docs/guia.md) · [Casos reales](docs/casos.md) · [English summary](#english-summary)

Casi nada de lo que guardan los archivos españoles se puede consultar de forma automática: los libros parroquiales están
en sala, en índices con cuenta o en FamilySearch. Por eso esta skill no promete encontrar a tus antepasados sola. Trabaja
con lo que ya tienes: revisa tu árbol y tus partidas, separa lo probado de lo que solo viene de un índice, te dice qué
buscar y dónde, lee las partidas contigo y explica con qué certeza queda cada vínculo.

## ¿Es para ti?

**Sí, si** llevas tu árbol en Gramps, tienes partidas fotografiadas y te has atascado, o quieres saber qué parte de tu
árbol aguanta un examen serio.

**No, si** buscas a personas vivas, herederos o análisis de ADN, o esperas un árbol hecho con solo dar un apellido.

## Cómo es usarla

Se habla con ella en español. Este ejemplo es inventado:

> **Tú:** ¿Quiénes eran los padres de Juan Ficticio (I0123), casado en 1755?
>
> **La skill:** Antes de buscar he revisado la línea. Tu árbol da por madre a María Inventada, pero se apoya en un índice y
> en la parroquia hay otras dos con ese nombre. En tu carpeta hay una boda de 1781 sin enlazar que puede ser la de su hijo.
> Propongo leerla primero y, si no basta, pedirte cuatro búsquedas en FamilySearch. ¿Sigo?

Al final recibes un informe en PDF, con cada dato citado, y una lista de cambios para Gramps que aplicas tú, si quieres.

## Qué hace

| | |
|---|---|
| **Audita** | Contrasta tu árbol con tus documentos: vínculos apoyados solo en un índice, fechas mal pasadas, partidas sin enlazar |
| **Planifica** | Dice qué registros podrían responder, dónde están y si merece la pena seguir |
| **Busca** | Por su cuenta donde se permite (PARES, Internet Archive, BOE). Para lo demás te prepara listas de búsquedas, hojas de visita a archivos y solicitudes al Registro Civil. Si tú lo activas, hace algunas de esas búsquedas en tu navegador |
| **Lee** | Partidas en castellano, latín y valenciano, del siglo XVI al XX |
| **Razona** | Clasifica cada vínculo como *probado*, *probable*, *posible* o *descartado*. Los padrinos y testigos le sirven para deducir dónde buscar |
| **Se corrige** | Otro agente relee las partidas a ciegas y otro intenta echar abajo la conclusión antes de dártela |

Trae módulos a fondo de Navarra, Orihuela-Alicante y Valencia, Murcia-Cartagena, Ciudad Real, León (Laciana y Babia) y
Jaén, y uno general para el resto.

## Qué tal funciona

| Prueba | Resultado |
|---|---|
| Leer a ciegas 30 partidas, siglos XVI–XX | **96 %** de los datos correctos (179 de 187); 88 % si se cuentan como fallo las lecturas dudosas. El año, siempre bien |
| Reconstruir a ciegas tres generaciones de un árbol ya documentado | **6** vínculos acertados, **4** no hallados, **ninguno falso** |
| Tres investigaciones reales | Vínculos probados, un antepasado ilustre descartado y varias preguntas que siguen sin respuesta |

Son pocas pruebas, hechas sobre dos árboles. Los [casos reales](docs/casos.md) cuentan también lo que salió mal.

## Instalación

Necesitas [Claude Code](https://claude.com/claude-code), Python 3 y un árbol en **Gramps** (si lo tienes en GEDCOM, ábrelo en
Gramps y expórtalo como Gramps XML). Para leer letra antigua se recomienda Claude Opus 5.5 o superior. Probado solo en
Windows 10 con Python 3.14.

1. **Descarga la skill** en `%USERPROFILE%\.claude\skills\solariego` e instala sus dependencias:
   ```
   cd %USERPROFILE%\.claude\skills\solariego
   pip install -r requirements.txt
   ```
2. **Crea tu registro**, la carpeta donde vivirán tus investigaciones:
   ```
   python scripts\gr.py registro-nuevo C:\genealogia --git --venv
   ```
   La orden te devuelve las siguientes **ya escritas con tus rutas**: dar de alta el árbol, protegerlo, comprobar la
   protección y leerlo. Ejecútalas en ese orden, y reinicia Claude Code después de proteger.
3. **Abre Claude Code en esa carpeta y pregunta.** La [guía de uso](docs/guia.md) sigue desde aquí.

## Garantías

- **No toca tu árbol.** Gramps y tu carpeta de documentos son de solo lectura, con tres barreras que lo impiden. Los cambios
  los propone; los aplicas tú.
- **No expone a los vivos.** Quien nació hace menos de 100 años y no consta como fallecido se trata como vivo: no se le
  investiga, ni sale en búsquedas, ni en lo que se comparte.
- **No se salta las normas.** Su lector web se identifica como IA y respeta robots.txt, y no resuelve CAPTCHA. En tu
  navegador y con tu sesión solo trabaja en los sitios que tú actives, de una lista revisada contra sus condiciones de
  uso, y nunca teclea tus contraseñas.
- **No inventa.** Si no se puede resolver, lo dice. Todo informe separa lo que dicen los documentos, lo que se deduce y lo
  que es solo su opinión.

Ten en cuenta que los documentos que le das a leer se envían a Claude, como todo lo que usas en Claude Code.

## Más

- [`docs/guia.md`](docs/guia.md): guía de uso y todas las órdenes.
- [`docs/casos.md`](docs/casos.md): qué se ha conseguido y qué no.
- [`references/`](references/): el método y el conocimiento (paleografía, archivos, regiones).
- Skills hermanas, aún sin publicar: `genealogia-es-it`, para familias del antiguo Reino de Valencia con origen en el norte
  de Italia, y `genealogy-research`, para Estados Unidos.
- Conector opcional con GenHelper, de [Rayzes](https://github.com/funkytrain/rayzes).

Licencia MIT: ver [`LICENSE`](LICENSE).

---

## English summary

Solariego (from *solar*, the ancestral house) is a Claude Code skill for Spanish genealogy (1563–1925), built around your **Gramps** tree, which it reads but never writes.
It works in Spanish. It audits what the tree already holds, separates proof from index-only identifications, plans searches,
queries open sources (PARES, Internet Archive, BOE) where allowed, prepares search lists for sites that need an account
(and, if you enable it, runs some of them in your own browser),
archive visit sheets and Civil Registry requests. It reads records in Spanish, Latin and Valencian, applies the Genealogical
Proof Standard with a blind second reading and an adversarial review, and returns proposals that you apply in Gramps
yourself. Early validation: 96 % of fields correct in a 30-record blind reading test; a blind reconstruction of three
documented generations found 6 links, missed 4 and got none wrong. Tested on Windows only. MIT licence.
