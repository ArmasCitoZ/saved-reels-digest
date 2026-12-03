# Roadmap

Small, shippable steps. Each one is a real improvement that gets tested before it is merged.
Tick the box when done and link the commit. Ideas welcome via issues.

## Calidad y confianza
- [x] Tests con pytest para `collect.py` (export JSON, HTML, zip, colecciones)
- [x] Tests para `db.py` (next / set / similar / dump)
- [x] GitHub Actions: lint (ruff) + tests en Linux, macOS y Windows
- [x] Fixture de exportación de Instagram anonimizada para los tests
- [x] Badge de CI y versión en el README

## Instalación
- [x] Comprobar dependencias al inicio (`doctor.py`): Python, espacio en disco, ffmpeg opcional
- [x] Guía paso a paso para Windows (`docs/windows.md`)
- [ ] Añadir capturas reales a la guía de Windows
- [x] Elegir modelo Whisper automáticamente según la RAM del equipo
- [x] `setup_env.py`: no volver a llamar a pip si el entorno ya está completo (más rápido y funciona sin conexión al repetir la instalación)
- [x] `install.sh --upgrade` / `install.ps1 -Upgrade`: actualizar los paquetes del entorno (pasa `--upgrade` a `setup_env.py`)
- [x] `doctor.py`: avisar si yt-dlp tiene más de dos meses (Instagram y TikTok cambian a menudo y una versión vieja falla al descargar) y decir cómo actualizarlo
- [x] `install.sh`: instalación en un comando para macOS y Linux, como `install.ps1` en Windows
- [x] `setup_env.py --upgrade`: decir qué versión de yt-dlp había y cuál queda (para saber si la actualización sirvió de algo)

## Funciones
- [x] `export_digest.py`: exportar `digest.md` a una bóveda de Obsidian (una nota por idea)
- [x] Exportar a Notion (vía el conector de Notion de Claude, sin API keys)
- [x] Soporte para posts carrusel: leer el texto de las imágenes (Claude las mira)
- [x] Soporte para vídeos guardados de TikTok (exportación oficial de TikTok)
- [x] Soporte para YouTube "Ver más tarde" / listas
- [x] Filtro por colección de Instagram (`--collection "IA"`)
- [x] Fecha de guardado en el digest y sección "guardado esta semana"
- [x] Marcar ideas como "probado / descartado" y que el digest lo recuerde
- [x] Exportadores: reconocer la lista principal y el estado aunque el digest esté en otro idioma
- [x] Reconocer las colecciones de Instagram aunque la exportación esté en otro idioma
- [x] Exportador: que una idea llamada "Index" no pise `INDEX.md`, y evitar nombres reservados de Windows
- [x] Exportador: aceptar slugs con acentos (`{#automatización}`)
- [x] Exportador: ignorar los `##` y `###` que haya dentro de bloques de código
- [x] `db.py similar`: que funcione con cualquier alfabeto (portugués, francés, cirílico...)
- [x] `db.py recent`: no listar los posts borrados sin texto
- [x] `db.py set`/`show` y `transcribe.py --shortcodes`: aceptar enlaces de YouTube pegados (`watch?v=`, `youtu.be`, Shorts)
- [x] `db.py check`: comparar `digest.md` con la base de datos (ideas sin reels, reels que apuntan a ideas que ya no están)
- [x] Usar `db.py check` en el paso 5 de la skill y documentarlo en el README
- [x] `db.py status`: cuántos reels hay de cada plataforma (Instagram, TikTok, YouTube)
- [x] `db.py status` y `unavailable`: aceptar `--collection`, como `next`, `dump`, `similar` y `recent`
- [x] `--collection` y `db.py collections`: explicar que también valen las listas de YouTube (hoy la ayuda solo habla de Instagram)
- [x] Exportadores: usar las marcas de `reels.json` (`db.py mark`) para el estado de cada idea, como ya hace el visor (hoy `export_digest.py` solo lee el texto del digest, así que una idea marcada como probada sale pendiente en Obsidian y Notion)
- [x] Obsidian: `status` (y la nota de `db.py mark`) en las propiedades de cada nota, e indicar en `INDEX.md` qué ideas están probadas o descartadas, para poder filtrarlas con Bases o Dataview
- [x] `export_digest.py --prune`: borrar las notas que creó el exportador y ya no están en el digest (sin tocar las que tienen algo escrito bajo `## My notes`); hoy solo se listan
- [x] `db.py check --strict`: terminar con código 1 cuando hay algo que arreglar, para poder usarlo en scripts y en CI
- [x] `db.py rename VIEJO NUEVO`: pasar todos los reels de una idea (y su marca de `db.py mark`) a otro slug al renombrarla o fusionarla con otra; hoy hay que repetir `db.py set entry` con cada código y la marca se pierde
- [x] `db.py rename --digest`: cambiar también el `{#viejo}` del título y los enlaces `(#viejo)` en `digest.md`, para que digest y base sigan de acuerdo en un solo paso
- [x] `db.py check`: cuando unos reels apuntan a una idea que ya no está, sugerir el `db.py rename` exacto (con el slug nuevo si solo hay una idea sin reels)
- [x] Skill: usar `db.py rename` al fusionar o renombrar ideas y al arreglar lo que diga `db.py check`
- [x] README: documentar `db.py rename`
- [x] `db.py marks --status tried|discarded`: listar solo las ideas probadas o solo las descartadas
- [x] `db.py set entry`: rechazar slugs inválidos (espacios, `#`, paréntesis...) con la misma regla que `db.py rename`; hoy `set entry "Claude Code"` se guarda y luego ni el `{#slug}` ni los enlaces del digest pueden apuntar a esa idea
- [x] `db.py ideas`: listar cada idea de la base con cuántos reels tiene, cuándo se guardó el último y su marca, para que Claude vea los slugs que ya existen antes de crear uno nuevo al fusionar
- [x] `db.py ideas --status todo|tried|discarded`: listar solo las ideas pendientes, probadas o descartadas
- [x] Skill y README: usar `db.py ideas` en el paso de fusión para reutilizar slugs en vez de inventar uno parecido
- [x] `db.py mark` y `rename`: cuando un slug no existe, sugerir el más parecido ("¿quisiste decir `subagents`?") en vez de solo listar los primeros 15
- [x] `--collection`: si el nombre no existe, sugerir la colección o lista más parecida (erratas como `--collection "Ideas IA"` por "Ideas de IA")
- [x] `db.py check --fix`: aplicar solo el arreglo que no tiene dudas (un slug perdido y una sola idea sin reels → `db.py rename`), en vez de que Claude copie el comando a mano
- [x] `db.py ideas --collection`: listar solo las ideas con reels de una colección o lista, como ya aceptan `status`, `next`, `dump`...
- [x] `db.py ideas SLUG ...`: ver los reels de una idea (código, autor, enlace, fecha) para revisar de dónde sale antes de fusionarla o renombrarla
- [x] Skill y README: documentar `check --fix`, `ideas --collection` e `ideas SLUG`
- [x] `db.py rename --dry-run`: decir cuántos reels se moverían, qué pasa con la marca y cuántos títulos y enlaces cambiarían en `digest.md`, sin escribir nada, para revisar una fusión antes de hacerla
- [x] `db.py set entry`: avisar cuando el slug es nuevo pero hay uno casi igual en uso (`subagent` con `subagents` ya en la base), porque así una idea acaba partida en dos; se guarda igual y el aviso dice el `db.py rename` para juntarlas
- [x] `db.py check`: señalar parejas de ideas con slugs casi iguales (`subagent` / `subagents`, `mcp_servers` / `mcp-servers`) y sugerir el `db.py rename` para fusionarlas
- [x] Skill, README y CHANGELOG: documentar `rename --dry-run` y los avisos de slugs parecidos
- [x] `db.py ideas --sort reels|recent|name`: ordenar la lista como el visor (hoy solo por número de reels), para ver primero las ideas con reels guardados hace poco
- [x] `db.py check`: señalar reels que apuntan a una idea pero no están marcados como relevantes (se reclasificaron después de fusionar), porque `dump` y `similar` ya no los ven aunque sigan respaldando la idea; decir el `db.py set` que lo arregla
- [x] `db.py set relevant false|maybe|none`: avisar cuando alguno de esos reels respalda una idea del digest y decir cómo sacarlo de ella (`db.py set entry none CODE`)
- [x] Skill, README y CHANGELOG: documentar `ideas --sort` y los avisos de reels reclasificados
- [x] `db.py mark`: conservar la nota de una idea al marcarla otra vez sin `--note` (hoy `mark discarded X` después de `mark tried X --note "..."` borra la nota sin avisar); `--note ""` la quita a propósito
- [x] `db.py ideas --older-than DÍAS`: listar solo las ideas cuyo último reel se guardó hace más de DÍAS días; con `--status todo` salen las ideas pendientes olvidadas, para repasarlas y probarlas o descartarlas
- [x] Skill y README: documentar la nota que se conserva en `db.py mark` e `ideas --older-than` (y usarlo en el repaso semanal de la skill)
- [x] `db.py marks`: decir cuántos reels se guardaron sobre cada idea después de marcarla (una idea descartada que sigue recibiendo reels quizá merece otra oportunidad; una probada con reels nuevos puede tener trucos nuevos)
- [x] Obsidian: propiedades `reels` (cuántos reels respaldan la idea) y `last_saved` (fecha del último) en cada nota, leídas de `reels.json`, para ordenar y filtrar con Bases o Dataview como hace `db.py ideas --sort`
- [x] Skill, README y CHANGELOG: documentar los reels nuevos tras una marca y las propiedades `reels` / `last_saved` de Obsidian
- [x] `export_digest.py --json`: incluir `reels` y `last_saved` en cada idea, como ya tienen las notas de Obsidian, para que las páginas de Notion digan cuántos reels respaldan la idea y cuándo se guardó el último (hoy Claude solo cuenta los `sources`, que no incluyen los reels guardados después de escribir la entrada)
- [x] `db.py marks --new`: listar solo las ideas marcadas que recibieron reels después de la marca, para repasar de un vistazo qué probadas tienen trucos nuevos y qué descartadas siguen apareciendo; combina con `--status`
- [x] Skill, README y CHANGELOG: documentar `reels` / `last_saved` en el JSON (y usarlos en el paso de Notion) y `marks --new` (usarlo en el repaso semanal de la skill)
- [x] `db.py ideas SLUG --since-mark`: enseñar solo los reels de esa idea guardados después de marcarla, para leer justo los que `marks --new` cuenta como `+N new` (hoy salen todos mezclados y hay que comparar fechas a mano)
- [x] Exportadores: `new_since_mark` (reels guardados después de la marca) en las notas de Obsidian y en `--json`, para filtrar con Bases las ideas probadas que tienen trucos nuevos o las descartadas que siguen apareciendo, como `db.py marks --new`
- [x] Skill, README y CHANGELOG: documentar `ideas --since-mark` (usarlo en el repaso semanal tras `marks --new`) y `new_since_mark`
- [x] Obsidian: en `INDEX.md`, poner `+N` junto al ✅ / 🚫 de las ideas con reels guardados después de la marca, y cuántas son en la línea de resumen, para ver las novedades sin abrir Bases ni Dataview
- [x] `db.py marks --new`: explicar al final que, una vez leídos los reels nuevos, `db.py mark tried|discarded SLUG` otra vez pone el contador a cero (la nota se conserva), y que la skill lo haga tras el repaso semanal; hoy el `+N new` se queda para siempre y el repaso vuelve a enseñar las mismas ideas cada semana
- [x] Visor: insignia `+N nuevos` en las ideas marcadas que recibieron reels después de la marca (el visor ya lee `updated` de `reels.json`) y un filtro "con novedades", como `db.py marks --new`, guardado en la URL como los demás
- [x] `db.py ideas`: poner `+N new` junto a la marca de las ideas probadas o descartadas con reels guardados después de marcarlas, como ya hacen `db.py marks`, `INDEX.md` y el visor; hoy la lista de ideas, que es la que Claude mira al fusionar, no lo dice
- [x] `db.py ideas --min-reels N`: listar solo las ideas respaldadas por al menos N reels (las que más se repiten en lo que guardas), para elegir qué probar primero; combina con `--status`, `--sort` y `--collection`
- [x] Skill, README y CHANGELOG: documentar `+N new` en `db.py ideas` e `ideas --min-reels` (y usar `--status todo --min-reels 3` en el resumen final de la skill para proponer qué probar primero)
- [x] `db.py ideas --newer-than DÍAS`: listar solo las ideas con algún reel guardado en los últimos DÍAS días (los temas que estás guardando ahora), lo contrario de `--older-than`; combina con `--status`, `--min-reels`, `--sort` y `--collection`, y no se puede usar junto a `--older-than`
- [x] `db.py ideas --limit N`: enseñar solo las N primeras ideas después de filtrar y ordenar, y decir cuántas quedan fuera, para que el resumen de la skill proponga unas pocas ideas en vez de una lista de 40
- [x] Skill, README y CHANGELOG: documentar `ideas --newer-than` e `ideas --limit` (y usar `--status todo --min-reels 3 --limit 5` en el resumen final de la skill)
- [x] `db.py -h`: la ayuda de `ideas` no menciona `--newer-than` ni `--limit` (ni el texto de `--collection` dice que `ideas` cuenta solo esos reels con `--min-reels`); ponerla al día, porque es lo primero que lee Claude cuando duda de un comando, y un test que compruebe que cada opción de `ideas` aparece en la ayuda
- [x] `db.py marks --collection`: listar solo las ideas marcadas con reels de esa colección o lista, contando en `+N new` solo los reels de ella, como ya aceptan `ideas`, `status`, `next`, `dump`...; así el repaso semanal de una colección (`marks --new --collection "IA"`) no mezcla las novedades de otras
- [x] Skill, README y CHANGELOG: documentar `marks --collection` (y usarlo en el repaso semanal cuando el usuario trabaja con una sola colección)
- [x] `db.py marks --sort status|new|date`: ordenar las ideas marcadas por estado (como hoy), por cuántos reels nuevos tienen desde la marca (`+N new`, de más a menos) o por la fecha de la marca (las más antiguas primero); así el repaso semanal empieza por las ideas con más novedades en vez de por orden alfabético
- [x] Skill, README y CHANGELOG: documentar `marks --sort` (y usar `marks --new --sort new` en el repaso semanal de la skill)
- [x] `db.py marks --limit N`: enseñar solo las N primeras ideas marcadas después de filtrar y ordenar, y decir cuántas quedan fuera, como ya hace `ideas --limit`; así el repaso semanal (`marks --new --sort new --limit 5`) empieza por pocas ideas aunque haya 40 marcadas
- [x] `db.py marks --older-than DÍAS`: listar solo las ideas marcadas hace más de DÍAS días (sin fecha, fuera), para revisar decisiones viejas: una idea descartada hace medio año quizá merece otra oportunidad; combina con `--status`, `--sort` y `--collection`
- [x] `db.py check`: cuando una idea marcada ya no está en el digest, decir cómo arreglarlo (`db.py rename VIEJO NUEVO` si se renombró, con el slug nuevo cuando solo hay una idea sin reels, o `db.py mark todo VIEJO` para olvidar la marca); hoy solo avisa
- [x] Skill, README y CHANGELOG: documentar `marks --limit`, `marks --older-than` y el arreglo de marcas huérfanas en `check`
- [x] `db.py ideas --json`: la misma lista (con sus filtros y orden) en JSON, con `slug`, `reels`, `last_saved`, `status`, `note` y `new_since_mark` como en `export_digest.py --json`, para que Claude y otros scripts la lean sin depender del formato de las columnas
- [x] `db.py marks --json`: las ideas marcadas en JSON (`slug`, `status`, `marked`, `note`, `new_since_mark`), con los mismos filtros y orden que la salida de texto
- [x] Skill, README y CHANGELOG: documentar `ideas --json` y `marks --json`
- [x] `db.py status --json`: los mismos contadores (total, por plataforma, triaje, transcritos, en el digest, pendientes de fusionar) en JSON, para que Claude decida el siguiente paso de la skill sin leer columnas alineadas; acepta `--collection`
- [x] `db.py collections --json`: cada colección o lista con su número de reels y si es una lista de YouTube, para elegir el `--collection` exacto desde un script
- [x] `db.py check --json`: `ok`, `ideas`, `problems` y `hints` (las parejas de slugs casi iguales) en JSON; con `--strict` sigue terminando con código 1, así un job de CI puede guardar el informe y fallar a la vez
- [x] `db.py recent --json`: los reels relevantes guardados en los últimos `--days` días (código, autor, fecha, idea o `null`), para el resumen semanal sin depender del formato del texto
- [x] `db.py similar --json`: los grupos de posibles duplicados y las parejas entre idiomas como listas de códigos, igual con el motor de Python que con el de Rust
- [x] Skill, README y CHANGELOG: documentar `status`, `collections`, `check`, `recent` y `similar` con `--json`
- [x] `db.py next --json`: los posts pendientes de triaje en JSON (`code`, `author`, `collection`, `platform`, `caption`; con `--maybe`, también `transcript` e `images`), con `total` y los mismos `--limit` y `--chars`, para que Claude haga el triaje sin partir líneas por `|` (un caption con `|` hoy descoloca las columnas)
- [x] `db.py unavailable --json`: los posts borrados o privados en JSON (`code`, `url`, `author`, `collection`, `platform`), para limpiarlos o revisarlos desde un script; acepta `--collection`
- [x] `--platform instagram|tiktok|youtube` en `status`, `unavailable`, `next`, `dump`, `similar` y `recent`: trabajar solo con los reels de una plataforma (p. ej. triar primero lo de TikTok), igual que `--collection`; combina con él
- [x] `--platform` en `ideas` y `marks`: listar solo las ideas con reels de esa plataforma, contando solo esos reels (en `--min-reels` y en `+N new`), como ya hace `--collection`
- [x] Skill, README y CHANGELOG: documentar `next --json`, `unavailable --json` y `--platform`
- [x] `db.py dump --json`: los reels para fusionar en JSON (`code`, `author`, `url`, `entry`, `saved`, `caption`, `lang`, `transcript`, `images`), con el mismo límite de tamaño, `total` y `next_offset` (`null` al terminar) en vez de la línea "Continue with"; hoy un caption que contenga `### ` o `TRANSCRIPT:` se confunde con el comienzo de otro bloque
- [x] `db.py ideas SLUG --json`: los reels de esas ideas en JSON (con su marca, nota y, con `--since-mark`, solo los nuevos), para revisar una idea antes de fusionarla sin leer columnas; hoy `--json` con slugs es un error
- [x] Skill, README y CHANGELOG: documentar `dump --json` e `ideas SLUG --json`
- [x] `transcribe.py --platform`: transcribir solo los reels de una plataforma (p. ej. primero los de YouTube, que suelen ser más largos), como ya aceptan los comandos de `db.py`
- [x] `db.py show` con varios códigos: imprimir una lista JSON válida (hoy son objetos seguidos que `json.loads` no puede leer de una vez); con un solo código, igual que ahora
- [x] Skill, README y CHANGELOG: documentar `transcribe.py --platform` y `db.py show` con varios códigos
- [x] `fetch_meta.py --collection` y `--platform`: leer primero los captions de una colección, lista o plataforma (con 2.000 guardados, el triaje de "IA" puede empezar en minutos en vez de esperar a todo), como ya aceptan `transcribe.py` y `db.py`; una colección que no existe sugiere la más parecida
- [x] `slides.py pending --json` y `fetch --json`: los posts de imágenes por leer y las rutas de sus imágenes en JSON (`code`, `author`, `images`), para que Claude no tenga que partir líneas `IMAGE:` (una ruta con espacios o acentos en Windows hoy se lee mal fácilmente)
- [x] `slides.py pending` y `fetch --collection`: si la colección no existe, sugerir la más parecida, como `db.py`, en vez de decir que no hay nada que leer
- [ ] Skill, README y CHANGELOG: documentar `fetch_meta.py --collection/--platform` y `slides.py --json`

## Robustez
- [x] Reanudar transcripción tras cortes de red sin repetir trabajo
- [x] Detectar posts borrados o privados y listarlos aparte
- [x] Mejorar `similar` con n-gramas para detectar duplicados en distintos idiomas
- [x] Límite de tamaño en `dump` para no saturar el contexto de Claude con 500+ reels
- [x] `dump`: que la línea "Continue with" conserve los filtros (`--collection`, `--all`...)
- [x] `db.py set`: rechazar campos desconocidos y valores de triaje inválidos
- [x] Salida UTF-8 en Windows para que los emojis de los captions no rompan los scripts
- [x] Copia de seguridad diaria de `reels.json`
- [x] Mensaje claro si `reels.json` está dañado, en vez de un traceback
- [x] Que los posts borrados sin texto no queden pendientes para siempre
- [x] `fetch_meta.py`: parar si muchos posts seguidos parecen borrados (puede ser un bloqueo disfrazado)
- [x] `collect.py live`: guardar el progreso y explicar el error si Instagram corta la lectura
- [x] Mensaje claro si el zip de la exportación está dañado o a medio descargar
- [x] `save_db`: no dejar ficheros temporales si el disco se llena
- [x] `transcribe.py --shortcodes`: avisar de los códigos que no existen
- [x] `slides.py save`: no borrar las imágenes descargadas si el texto llega vacío
- [x] `fetch_meta.py`: guardar lo ya leído al pulsar Ctrl+C (ahora se pierden hasta 9 posts)
- [x] `db.py set` y `show`: aceptar enlaces pegados y terminar con error si ningún código existe
- [x] `slides.py save`: aceptar enlaces pegados, como `db.py set`/`show` y `transcribe.py`
- [x] `db.py mark`: no guardar marcas cuando ningún slug existe (casi siempre es una errata)
- [x] `collect.py urls`: aceptar también enlaces de TikTok y YouTube (hoy ignora todo lo que no sea de Instagram sin avisar)
- [x] `transcribe.py` y `fetch_meta.py`: cuando paran por fallos seguidos con errores típicos de un yt-dlp viejo ("Unable to extract", "Unsupported URL"...), sugerir `setup_env.py --upgrade` en vez de dejar solo el error

## Comunidad
- [x] CONTRIBUTING.md y plantillas de issues
- [x] CHANGELOG.md y releases versionadas por etiqueta (`release.yml`)
- [x] Publicar la primera versión con novedades: v0.3.0 (incluye todo lo de "Unreleased" desde 0.2.0)
- [x] Ejemplo de `digest.md` de muestra (con datos inventados) en `examples/`
- [x] GIF de demo en el README

## Fase 2: más allá de Python

Cada lenguaje entra donde aporta algo concreto; Python sigue siendo la base.

### Rust: motor de duplicados rápido
`db.py similar` compara cada reel con todos los demás (n²). Con 2.000+ reels eso tarda; en Rust es casi instantáneo.
- [x] Crate `reels-core` en `rust/` que calcula los grupos de duplicados (misma lógica TF-IDF que `db.py similar`), con tests en Rust
- [x] Binario `reels-similar` que lee `reels.json` y devuelve los grupos en JSON
- [x] `db.py similar` usa el binario de Rust si está instalado y si no, el Python actual; un test comprueba que ambos dan el mismo resultado
- [x] Benchmark Python vs Rust con 2.000 reels sintéticos en `docs/benchmarks.md`
- [x] CI: compilar y testear el crate en Linux, macOS y Windows, y adjuntar los binarios a cada release

### TypeScript: visor del digest
Leer un `digest.md` largo en un editor es incómodo; un visor local lo hace usable.
- [x] `viewer/`: página estática en TypeScript (sin servidor) que abre `reels.json` + `digest.md` y permite buscar y filtrar por categoría
- [x] Marcar ideas como probadas / descartadas desde el visor y exportar los cambios para `db.py`
- [x] Tests con Vitest y build del visor en CI
- [x] Visor: filtrar también por plataforma (Instagram, TikTok, YouTube), como ya hace `db.py status`
- [x] Visor: guardar la búsqueda y los filtros en la URL (`#q=...&plataforma=tiktok`) para que recargar no los pierda y se pueda guardar un enlace a una vista
- [x] Visor: ordenar las ideas (orden del digest, guardadas hace menos, con más reels) y guardar el orden en la URL como los filtros
- [ ] Publicar el visor en GitHub Pages con los datos de `examples/` (el workflow `pages.yml` ya está; falta activar Pages → "GitHub Actions" en Settings y lanzarlo)

### PowerShell: instalación en Windows
- [x] `install.ps1`: instalación en un comando (comprueba Python, crea el entorno y explica cómo añadir el plugin)
