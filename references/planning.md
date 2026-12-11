# Fase 3 — Plan y viabilidad

Objetivo: un plan escrito (`analysis/plan.md`) y una recomendación honesta **SIGUE / NO SIGUE**. Termina con
la decisión del usuario.

## El plan

1. **Preguntas** y las subpreguntas previas, incluidas las que deja abiertas la auditoría ("¿es I0456 la
   bautizada en 1702 o su prima homónima?" antes de "¿quiénes eran sus abuelos?").
2. **Perfil de identidad** de cada persona ancla: variantes del nombre (castellano, valenciano, vasco, latín;
   grafías antiguas), apellidos tal como aparecen en cada acto (en los siglos XVI–XVII pueden cambiar de un
   acto a otro), fecha aproximada de nacimiento, naturaleza y vecindad, cónyuge(s), hijos, oficio, estado
   (don, hidalgo, labrador, jornalero), parroquia, padrinos y testigos habituales. Es lo que la separa de sus
   homónimos.
   Este perfil no es solo para distinguir homónimos: léelo también preguntando **qué papeles deja una familia así**.
3. **Jurisdicciones en la época**: lugar → parroquia (cuál, si había varias; anejos y ayudas de parroquia) →
   diócesis **de entonces** (los límites diocesanos cambiaron mucho, sobre todo con el Concordato de 1851 y en
   el siglo XX) → archivo que custodia hoy los libros (parroquia, archivo diocesano, archivo histórico
   diocesano). Lo civil: municipio, corregimiento o partido, reino (Castilla, Aragón, Valencia, Navarra), y el
   archivo histórico provincial para protocolos. Empieza por `gr.py nomenclator <lugar> --anio <año>` y el
   módulo de la región (`regiones/`; fuera de los seis módulos, `regiones/generico.md`). Un dato del nomenclátor
   *inferido* o *sin_verificar* que decida dónde buscar se comprueba antes; si el lugar no está, se investiga, se
   cita la fuente de cada dato y se añade al nomenclátor. Para el acceso de cada archivo o web,
   `fuentes-acceso.md`.
4. **Inventario de registros** (`registros-espana.md`): para cada tipo que podría responder, anota:
   * si existe para ese lugar y periodo (pérdidas: guerras, incendios de 1936, traslados; compruébalo);
   * **cómo se llega**: material del usuario (ya está), autónomo (PARES, Internet Archive, BOE, webs abiertas
     que admiten agentes), asistido (FamilySearch y sitios con cuenta o que excluyen agentes: **tanda**; en los
     activados para el navegador, la petición la hace el agente: `modo-asistido.md` §1.1),
     visita (solo en sala: **hoja de visita** del archivo), solicitud (Registro Civil: **borrador**);
   * qué mostraría y a qué subpregunta sirve.
   * **Por la condición de la familia**: para las familias de la pregunta escribe una línea, «condición probable (por
     qué) → fondos», con `gr.py entorno` (`testigos.md` §2) y la tabla de `registros-espana.md` §6.1. Si no hay nada que
     la indique, dilo. Y por cada pista abierta de `pistas:` (`auditoria.md` §6), qué registro la explicaría.
5. **Hipótesis**, también las rivales (otro progenitor, un homónimo, otra parroquia de origen).
6. **Orden de trabajo**: primero lo que resuelve dudas de la auditoría y lo que el usuario ya tiene; después
   lo autónomo (impresos, catálogos); la primera tanda asistida, pequeña y decisiva (≤ ~10 peticiones,
   agrupadas por sitio); lo que solo se ve en sala, a la hoja de visita del archivo para cuando el usuario
   vaya.
7. **Criterios de parada**: qué resultado responde la pregunta, y cuándo se declara callejón sin salida con
   las fuentes accesibles.

## Informe de viabilidad (en `STATUS.md` y en el chat)

La pregunta y el plan en 6–10 líneas; qué parte es autónoma, asistida, de visita o de solicitud (y que una
visita o una solicitud pueden tardar semanas o meses); riesgos principales (homónimos, libros perdidos,
lagunas, letra procesal, apellidos que cambian); probabilidad aproximada de llegar a *probado* o *probable*;
recomendación. Después, parar y esperar.

**La vía de las imágenes, en el plan y con pregunta bloqueante.** Si las partidas solo se ven con visita, copia
del archivo o una cuenta, pregunta en la fase 3, con opciones (AskUserQuestion), si el usuario puede conseguirlas
y cuándo. Di qué huecos quedarán sin respuesta con solo índices: el índice no enlaza generaciones que solo la
partida de matrimonio une (padres de los contrayentes, naturaleza de un forastero). Una pregunta así dentro de un
mensaje largo se pierde (calibración 2026-12-05).
