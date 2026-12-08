# Estado del proyecto — Punto de Control

Última actualización: 16-nov-2026 (Claude Code). Documentos: `docs/megaprompt-claude-code.md` (manda),
`docs/principios-producto.md`, `docs/plan-v2.md` (reconstruido del PDF; la versión anterior se sobrescribió por error).

## Novedades del 18-nov-2026 (noche)

### GTA 6 de verdad en los vídeos — HECHO Y PROBADO (con material oficial; tu gameplay, desde el 19-nov)
- Decisión de Javier: también **material oficial de Rockstar** (AGENTS.md actualizado; `fabrica.material_oficial: true`).
  Descargado de rockstargames.com/VI/media («Download and share»): 138 capturas, 51 Ultimate Edition, 12 Vintage
  Vice City y 9 clips en `assets/oficial/` (fuera de git, 328 MB). Los «Video Clip» duran 1–1,5 s y la «Cover Art»
  son logotipos: no se usan.
- **Tráiler de lanzamiento oficial** (781,8 MB, misma página de Rockstar) en `assets/oficial/trailers/`: cortado en 28
  planos verticales sin audio y sin logotipos ni rótulos (`planos/planos.json` con tiempos y etiquetas puestas mirando
  cada plano). Son la primera opción del fondo: atracos, armas, coches, motos, persecuciones, barcos, aviones y fiesta
  con vídeo en movimiento. Un plano más corto que la frase se pone a cámara lenta (hasta ×2) antes de repetirse.
- `fabrica/biblioteca.py`: etiqueta cada archivo (por carpeta, nombre y a mano mirando cada imagen: atraco, armas,
  coches, motos, barcos, aviones, policía, ropa, fiesta, playa, ciudad, Leonida…) y elige para cada frase la imagen que
  mejor encaja, sin repetir seguidas. Tu gameplay (`assets/gameplay/`) pasa por delante.
- Fondo: la imagen de cada frase a pantalla completa con zoom lento; en las rondas y los pasos la imagen va dentro de
  la tarjeta de GTA 6. Crédito en el cierre («Cuenta de fans · Imágenes oficiales de Rockstar Games») y en los textos.
- **No hay tanques** en el material oficial: saldrán de tu gameplay. Lista de tomas: `docs/lista-tomas-gameplay.md`.
- Muestras: `output/muestras/gta6_oficial_189438.mp4` (capturas) y `gta6_trailer_189438.mp4` (con el tráiler).

### Estilo «impacto» de los vídeos cortos — HECHO Y PROBADO (con voces de prueba y fondo gráfico)
- A partir de 3 vídeos de referencia de Javier: letra Anton (OFL, `assets/fonts/`), amarillo + rojo sobre negro,
  pastillas «RONDA 1 | SALIDA», contador «1/5», tarjetas con borde, círculo VS, destello amarillo entre escenas y
  cierre con «+ Seguir → ✓ Siguiendo» y «ENVIAR» (dibujo propio, sin logos de TikTok). Se copia el estilo, no el material.
- `fabrica/estilo.py` (kit, curvas, globo con Natural Earth en `assets/mapas/`) y `fabrica/animar.py` (capa a 30 fps:
  solo se guardan los fotogramas que se mueven). Plantillas: comparación → Rondas VS · lista por país → globo que gira
  hasta el país · guía → tarjetas de pasos · verdad o bulo y última hora con el kit nuevo.
- `config.yaml › fabrica.estilo: impacto` (por defecto); `clasico` deja los fotogramas fijos de antes.
  Subtítulos en Anton; sin onda de audio. Montaje de un vídeo de 30 s: unos 7 s.
- Pruebas: `tests/test_estilo.py` (10) + las 56 anteriores en verde; `podcast.run --demo --sin-subir` correcto.
- Muestra: `output/muestras/estilo_impacto_189438.mp4` (guion 189438, voces Edge TTS, fondo gráfico).
- **No probado todavía:** con gameplay real de fondo (llega desde el 19-nov) y en el Estudio con tu voz.
- Pendiente: tarjetas con fotogramas de tu gameplay en la plantilla de pasos; el guion 189438 avisa de que el cierre
  no repite ninguna palabra de la primera frase (bucle).

## Novedades del 17-nov-2026

### Vídeo real de fondo + tu voz — HECHO Y PROBADO (con clips y tomas simulados)
- Por pieza se elige **fondo** (vídeo real | gráfico) y **voz** (la tuya | Leo y Sofi). Por defecto: vídeo real + tu voz.
- Fondo: Pexels (`PEXELS_API_KEY` en `.env`) o clips propios en `assets/broll/`; filtro que excluye «GTA», «Rockstar»,
  «gameplay»…; créditos (autor, URL, licencia) en el manifiesto y en los textos. Sin clave ni clips → fondo gráfico y
  se explica el motivo en la revisión.
- Tu voz: grabación por escena desde el navegador (micrófono), con Escuchar y Repetir; cada toma va ligada al texto exacto.
  «Crear vídeo» solo aparece con todas las tomas válidas. Regrabar, cambiar el texto, el fondo o la voz anula la
  aprobación del vídeo (clave de render por versión).
- Aviso de contenido sintético según la voz (`exportar.py`); `upload.py` acepta `sintetico=`.
- Pruebas: `tests/test_broll_voz.py` (5) + corte 1 (8) = 13 en verde. Recorrido en navegador: tomas subidas por la
  misma ruta que el micrófono, vídeo creado y revisado.
- **No probado todavía:** descarga real de Pexels (falta la clave de Javier) y grabación real con micrófono (la hace Javier).
- Limitación: con tu voz, los tiempos de los subtítulos son proporcionales dentro de cada toma (aproximados).

### Rediseño del panel — fase 1A HECHA Y PROBADA (17-nov)
- Panel dividido en `radar/panel/` (base.css, app.css, radar.js, util.js, graficas.js, hoy.js, nav.js);
  `radar/dashboard.py` los une en un único `index.html` (sin compilación nueva; funciona sin internet y en Pages).
  Comprobado: con los mismos datos, la división dio un HTML idéntico byte a byte antes de cambiar la navegación.
- Barra lateral con el menú integrado (Inicio · Investigar · Mi canal · Crear · Sistema), rutas `#/grupo/seccion`
  con atrás/adelante, grupos y barra contraída recordados (solo preferencias en el navegador), menú móvil con Esc,
  velo y foco atrapado/restaurado. Secciones aún no construidas aparecen como «fase 1B/2/3», no son enlaces.
- Correspondencia de lo anterior: Radar de contenido → Investigar › Vídeos; Medios → Noticias y fuentes;
  Oportunidades → Temas y tendencias; Creadores → Creadores y canales; Briefing → tarjeta en Inicio › Hoy;
  Alertas y comunidad → Inicio › Alertas; Estudio → Crear › Fábrica de ideas + En producción; Episodios → Crear ›
  Episodios y archivos; nuevas: Sistema › Automatizaciones y ejecuciones, Sistema › Configuración (estado de datos y
  conexiones sin mostrar valores).
- Hoy: 3 gráficas SVG propias (7/30/90 días; tooltip; teclado ←/→/Inicio/Fin/Intro; toque abre detalle; detalle del
  día conservando periodo, métrica y series; leyenda para ocultar series; hoy vs ayer con «Sin comparación» y sin
  porcentajes cuando ayer es 0; huecos sombreados, nunca 0) + resumen operativo con enlaces.
  - Radar: selector de métrica (publicados | detectados | máx. vistas/hora), nunca dos unidades en un eje.
  - Mi canal: vacío explicado (no hay métricas reales); demo marcada en la base demo.
  - Producción: REAL en el Estudio (eventos de `data/estudio.db`, con aviso de reconstruidos); en la web pública
    se explica que es privada.
- Probado: `tests/test_series.py` (4) + 13 anteriores = 17 en verde; navegador en escritorio y móvil (375 px,
  sin scroll horizontal), consola sin errores, rutas, atrás/adelante, Esc, foco, leyendas, detalle, comparaciones
  sin NaN/Infinity, todas las vistas antiguas con su contenido.
- Limitación: abierto como archivo (vista previa `data:`) el navegador bloquea la memoria de preferencias; el panel
  funciona igual con los valores por defecto.

### Centro de investigación — fase 1B HECHA Y PROBADA (17-nov)
- Solo en el Estudio (privado, `data/estudio.db`; tablas referencias, investigaciones, inv_refs, notas). En la web
  pública cada sección muestra el aviso «funciona en el Estudio de tu Mac» y no hay controles que guarden nada.
- **Buscador** (`estudio/busqueda.py`): busca en lo YA recopilado (noticias, vídeos, creadores, briefings y tus
  guardados, notas e investigaciones), sin tildes, con filtros (tipo, periodo, fuente, idioma, tema, verificación),
  chips para quitarlos y coincidencias marcadas. Índice FTS5 en `data/busqueda.db` (se regenera solo; borrarlo no
  pierde nada). NO consulta internet: los botones «Google ↗ / YouTube ↗» abren otra pestaña y lo dicen.
- **Noticias y fuentes**: Últimas / Sin leer / Guardadas, por fuente y tema; marcar leída, guardar, nota, añadir a
  investigación. Se distingue extracto del medio y resumen generado.
- **Vídeos**: cada vídeo del explorador tiene Guardar, Nota y Añadir a investigación.
- **Biblioteca**: filtros, nota y etiquetas, archivar, eliminar (con confirmación y aviso de en cuántas investigaciones
  está), enlaces manuales. Se guarda una copia de lo que viste: si el Radar borra el original, la referencia sigue.
- **Mis investigaciones**: crear, estado, Resumen (qué sé / qué falta / conclusión), Fuentes (qué aporta, quitar sin
  borrar de la biblioteca), Notas (apunte, pregunta, idea, enfoque). Afirmaciones, Cronología y Dossier: fase 2.
- **Inicio › Continuar investigando**: investigaciones activas y lo guardado hace poco.
- Probado: `tests/test_investigacion.py` (4) + 17 anteriores = 21 en verde; navegador (Estudio aislado) en escritorio y
  móvil: buscar, guardar, crear investigación desde un resultado, leída/sin leer, acciones en 28/28 vídeos, resumen,
  notas, continuar. Corregido de paso: la miga de pan repetía la sección.
- Limitación: los avisos usan las ventanas del navegador (prompt/confirm); quedan bien pero son sencillas.

### Centro de investigación — fase 2A HECHA Y PROBADA (17-nov)
- **Afirmaciones** (`estudio/verificacion.py`): la unidad es la afirmación concreta. Evidencias a favor / en contra /
  solo repite (las que repiten nunca cuentan como independientes). 6 estados manuales, sin puntuación de «verdad».
  «Confirmado» exige una evidencia a favor independiente y una nota; «Contradicho», una evidencia en contra y una
  nota. Historial que solo se añade. Pestaña en cada investigación + **Investigar › Rumores y verificación**
  (filtros; «revisión antigua» a los 7 días).
- **Cronología**: tres fechas (ocurrió / publicado / detectado), nunca inventadas. Eventos automáticos al añadir una
  fuente, crear una afirmación, confirmarla o contradecirla y cambiar el estado de la investigación (se ocultan, no se
  borran); manuales editables. Pestaña + **Investigar › Cronología** con filtros. Las fuentes añadidas antes de la 2A
  no tienen evento (no se reconstruyen fechas que no se registraron).
- **Dossier** (`estudio/dossier.py`): generado por código, sin IA. Afirmaciones por estado con su etiqueta del guion
  (Confirmado→CONFIRMADO, Atribuida→REPORTADO, resto→RUMOR, Contradicho→no se afirma salvo «Verdad o bulo»),
  incertidumbres aparte, fuentes y cronología. Versiones congeladas, Copiar Markdown y Descargar .md.
  **Crear › Guiones y dossiers** lista los dossiers y sus piezas.
- **Paso a la Fábrica**: «Crear idea de vídeo» desde una versión del dossier; muestra antes lo que recibirá el guion.
  La pieza entra en la etapa Idea (no se aprueba ni publica nada) con investigación y dossier en la idea; no se duplica.
  `python -m fabrica.encargo <id>` imprime el dossier (etiquetas, fuentes, «NO AFIRMAR»). La tarjeta de la pieza
  enlaza a su investigación. El buscador también encuentra afirmaciones y dossiers.
- Probado: `tests/test_verificacion.py` (4) + 21 anteriores = 25 en verde; navegador (Estudio aislado) en escritorio y
  móvil sin scroll horizontal: crear afirmación, bloqueo de Confirmado sin evidencia, evidencia, confirmar,
  cronología, dossier, crear idea, pieza en En producción con su origen.

### Mi canal — fase 2B HECHA Y PROBADA (17-nov)
- Una sola fuente de verdad (`estudio/canal.py`, privado): `mis_videos` + `mediciones` (siempre ACUMULADAS desde la
  publicación; vacío ≠ 0; sin duplicados por vídeo y minuto; una bajada pide confirmación) + `medicion_log` (altas,
  correcciones y borrados). Al marcar una pieza como subida, el vídeo entra solo en Mis vídeos.
- Fórmulas en la cabecera de `estudio/canal.py`: vistas del día = diferencia entre mediciones, al día de la posterior
  («acumula N días», sin repartir); vistas a 48 h solo con medición entre 40 y 56 h (sin interpolar); índice a 48 h
  = ÷ mediana de las 20 piezas anteriores de la plataforma (si no, «historial insuficiente»); retención de grupo solo
  con duraciones a ±25 %; ingresos/costes no se muestran (no hay registro). Días en Europe/Madrid.
- **Mi canal › Estadísticas**: formulario rápido (TikTok/Shorts/YouTube, todo opcional, unidades, errores junto al
  campo), comparación 7/28 días con cobertura, gráfica diaria, desgloses por plataforma y formato, tabla ordenable
  con Corregir y Borrar. **Lo que más rinde** (tema, formato, serie, colaboración; «pocos datos» < 5; sin ganador),
  **Mis vídeos** (48 h e índice con su fórmula), **Colaboradores** (destacados y emergentes con criterio visible,
  posibles, guardados con estado y nota; no envía nada), **Sistema › Fuentes vigiladas** (pública).
- **Hoy › Mi canal** usa tus mediciones reales en el Estudio (la web pública sigue con la demo etiquetada).
  En producción: «Registrar métricas» junto al vídeo subido. Investigar › Creadores: «Guardar» como colaborador.
- Probado: `tests/test_canal.py` (9) + 25 anteriores = 34 en verde; navegador (Estudio aislado) en escritorio y móvil
  sin scroll horizontal.
- Limitación: TikTok y YouTube se registran a mano. Conectar YouTube Analytics es una integración aparte (pide OK).

### Fase 3 — HECHA Y PROBADA (17-nov)
- **Asistente en el chat (0 €)**: `/investigar <id> [pregunta]` (`.claude/commands/investigar.md`) lee
  `python -m estudio.asistente <id>` y responde citando [F1]/[A1]/[N1], separando datos, inferencias y propuestas; no
  busca fuera salvo petición expresa y no modifica nada. En cada investigación: «Preguntar en el chat» copia la orden.
- **Google News (externo, gratis)** en el Buscador (`estudio/externo.py`): solo con botón, aviso de que la consulta va
  a Google News, límite 1 cada 5 s y 30/hora, resultados marcados «externo» con medio y fecha; Guardar / Añadir a
  investigación / Crear vídeo de esto. YouTube sigue siendo solo un enlace.
- **Seguimiento** (`estudio/seguimiento.py`): consultas por investigación; novedades = lo que el Radar detectó después
  de tu última revisión. Pestaña «Seguimiento», Inicio › Continuar y Sistema › Automatizaciones. Se calcula con los
  datos del Radar de tu Mac (no avisa con el Mac apagado).
- **Crear › Revisión** (solo lo que espera tu decisión, con la misma tarjeta de pieza) y **Crear › Calendario**
  (`fecha_prevista`, mes con previstas, publicadas y lanzamiento; lista en móvil; «Programar…»; no publica nada).
- **«Crear vídeo de esto»** en noticias, vídeos, buscador, Google News y Temas: diálogo → pieza en etapa Idea con la
  fuente como señal. **Chips** de filtros en Vídeos. **Atajos**: g+h/b/n/i/r/p/c/e, «/» y «?» (nunca escribiendo).
- Probado: `tests/test_fase3.py` (4) + 34 = 38 en verde; navegador: Google News real (40 resultados), seguimiento,
  Revisión, Calendario (escritorio y móvil), diálogo, chips, atajos; consola sin errores.

### Versión de lanzamiento: web real y rediseño — HECHO (17-nov)
- **Web real**: la base del Radar cuenta como real si tiene ejecuciones o noticias (antes exigía vídeos). Datos
  descargados hoy: 719 noticias reales, 0 vídeos → aviso honesto «falta YOUTUBE_API_KEY en GitHub Secrets».
- **Modo lanzamiento**: cuenta atrás hasta el 19-nov; desde ese día «Día N» y, la primera semana, bloque en Hoy con
  las noticias y los vídeos que más crecen desde el lanzamiento.
- **Rediseño** (`radar/panel/marca.css`, va la última): identidad «Punto de Control» (noche + atardecer
  naranja→rosa→violeta, sin nada de Rockstar), Inter incrustada en el HTML (WOFF2 reducidos, 67 KB, licencia OFL
  en `radar/panel/fuentes/LICENCIA.txt`, sin CDN), iconos SVG propios, tarjetas, botones, cabecera con cristal,
  degradado bajo las líneas de las gráficas (solo en tramos con datos), h1 por vista. Contrastes AA medidos
  (texto secundario 4,9–7,8:1). Sin scroll horizontal en móvil en 6 vistas. Arreglado: el bloque negro de la
  gráfica de Estadísticas.
- **GitHub**: «Shorts diarios» y «Podcast diario» fallan porque GitHub tiene el código antiguo (sin `ia.modo`);
  las protecciones ya están en los commits locales: se arregla al hacer push (pendiente del OK de Javier).
- Probado: `tests/test_lanzamiento.py` (2) + 38 = 40 en verde.
- Pendiente: vídeos con gameplay propio y montaje profesional (propuesto como sesión aparte).

### Fábrica: estándar «video-viral» — HECHO (17-nov)
- Skill `.claude/skills/video-viral/SKILL.md` (gancho, ritmo, bucle, zonas seguras, frases prohibidas) y
  `.claude/settings.json` con los plugins oficiales (frontend-design, security-guidance). Los de la comunidad
  (Social Media Skills, Codesign, audit-suite, UI Design Review) ya están en la cuenta de Javier: no se registran
  fuentes de GitHub sin verificar.
- Estudio: rechaza (403) peticiones que no vengan de localhost (CSRF / DNS rebinding); `tests/test_servidor_origen.py`.
- Montaje (`fabrica/formatos.py`): el primer fotograma es SOLO gancho + etiqueta; la lista/tabla se revela fila a fila
  con la voz; cabecera por debajo de y=210 (marca, GTA 6 y etiqueta en una línea); subtítulos con 140 px a los lados;
  planos de ≤ 2,8 s con barra de progreso; fondo gráfico con zoom lento; b-roll con fundidos de 0,25 s, color
  uniforme y viñeta (`fabrica/broll.py`); render final CRF 18. Deja `<vídeo>.montaje.json` (fases, planos, cajas).
- Calidad (`fabrica/calidad.py`): 5 avisos nuevos (primer fotograma, cambio cada ≤ 3 s, silencios > 0,6 s, cajas fuera
  de zona segura, cierre en bucle). Salen en el Estudio y en `_revisar.md`; no bloquean.
- Guiones (`fabrica/guion.py`, `/guiones-del-dia`): avisos si la primera frase no es el gancho, si falta la pregunta
  abierta antes del segundo 3, si el final no es pregunta/bucle o si hay frases que delatan a la IA.
- `tools/demo_fabrica.py`: renderiza los 3 demos y saca fotogramas (comparación en `output/demo_fabrica/`).
- Probado: 44 pruebas en verde; demos antes/después revisados (0 s, 1,5 s y mitad); podcast demo.
- Sin cambiar el motor de vídeo (sigue ffmpeg) antes del 19.

### Gameplay propio como fondo — HECHO (17-nov)
- `assets/gameplay/` (fuera de git salvo el LEEME con cómo exportar de PS5 en 4K y nombrar los clips). Si hay clips,
  la Fábrica los usa primero (antes que Pexels y el gráfico), elige por nombre lo que pide la escena (`"broll"`) y
  no repite el mismo clip dos tramos seguidos. Los horizontales se recortan al centro a 1080×1920.
- Descripción: «Gameplay grabado por Punto de Control. Grand Theft Auto VI © Rockstar Games.». Regla de AGENTS.md
  actualizada: gameplay propio sí; tráilers, material de otros y logos de Rockstar no.
- `tests/test_gameplay.py` (4) → 48 pruebas en verde; podcast demo OK.

### Módulo streams, corte S0 — HECHO Y PROBADO con muestra sintética (18-nov)
- Decisión de Javier: **solo streamers con permiso (P1)**; `streams.permitir_cita: false`. AGENTS.md actualizado.
  Documentos: `docs/modulo-streams.md`, `docs/prompt-calidad-editorial.md` (aplicado), `docs/formato-videopodcast.md` (propuesto).
- `python -m fabrica.streams`: `--permiso canal P1 --prueba "…"`, `--streamers`, `--urls lista [--simular]`.
  Sin permiso no se descarga nada; vídeos de TikTok bloqueados; spoilers bloquean. yt-dlp + faster-whisper (local,
  palabras dudosas marcadas). Plantilla de guion con idea central, clasificación del material, 3 ganchos y
  puntuación 0–5 (heurística, no viralidad).
- Montaje L2: gancho (congelado + voz) → clip → giro (congelado, zoom ×1,35 y flecha) → clip → cierre; crédito
  «● EN DIRECTO · @canal en Twitch» todo el vídeo, marca discreta, subtítulos streamer amarillo / Leo-Sofía cian,
  −14 LUFS, CRF 18. Exporta a TikTok/ y YouTube Shorts/ con .mp4, .txt (crédito + aviso IA), .srt, portada y
  manifiesto (permiso, segundos usados, controles automáticos, estado «lista para revisión», nunca aprobado solo).
- Comando `/streams` con el flujo editorial completo.
- Probado: `tests/test_streams.py` (6); muestra sintética en `output/streams_muestra/` (NO demuestra calidad editorial
  con contenido real). Limitaciones: detector de música y de cinemáticas (S2) → revisión humana en `_revisar.md`;
  radar de clips de Twitch (S1) pendiente; sin streamers P1 todavía.

### Bloqueo de material de prueba y fuentes de GTA 6 — HECHO (18-nov)
- Origen de las barras de colores: la muestra técnica de S0 (`testsrc2` de ffmpeg en `tests/test_streams.py` y en mi
  script de muestra, con el canal ficticio «@streamer_de_prueba»). No llegó a la carpeta de publicación.
- `fabrica/streams.py`: en producción se BLOQUEA (con mensaje claro) cualquier clip de canal/permiso «de prueba» o un
  archivo local fuera de `assets/gameplay/` o `estudio/streams/entrada/`. `--prueba-tecnica` renderiza con marca de
  agua «PRUEBA TÉCNICA · NO PUBLICAR» en `output/pruebas_tecnicas/` y el manifiesto lo marca como no publicable.
- Política de Rockstar leída en su web (actualizada 10-ene-2025): tolera el uso de su material SIN ánimo de lucro y sin
  spoilers; puede retirar cuando quiera. Decisión de Javier: fondo de GTA 6 = solo su gameplay (desde el 19-nov);
  sin tráilers. AGENTS.md actualizado (monetizar ese material es decisión y riesgo de Javier).
- Probado: `tests/test_streams.py` (8, incluidas las de producción).

### Pendiente
- Videopódcast animado de Leo y Sofía: HECHO en los cortos (21-nov), ver abajo. Falta el vídeo largo horizontal.
- Lo que pide Javier en megaprompt 2.0 (choques en su cabecera) y conectar YouTube Analytics (con su OK).

### Documentos
- `README.md` sustituido por la versión de Javier, ampliada con Estudio, modo suscripción, fondo real y tu voz.
- `docs/megaprompt-2.0.md` guardado; sus choques con lo construido están en su cabecera (carpeta por pieza vs. por día,
  lista de estados, costes). Pendiente: la respuesta completa que pide su apartado 20.

## Corte 1 (H1 + H2) — criterios de aceptación del megaprompt §14

| Criterio | Estado | Cómo se comprobó |
|---|---|---|
| Con datos demo y sin claves: abrir el Estudio, elegir oportunidad, ver su guion, aprobar idea y guion, Crear y ver la etapa en curso | ✅ HECHO Y PROBADO | Recorrido a mano en el navegador (Estudio aislado, puerto 8091) + `tests.test_corte1` |
| MP4 vertical real con voz, subtítulos y etiqueta en pantalla | ✅ HECHO Y PROBADO | 1080×1920 comprobado con ffprobe; voz Edge real en el navegador, voz simulada en las pruebas |
| Aprobar vídeo → Exportar → `TikTok/` y `YouTube Shorts/` con `.txt`, `.srt` y manifiesto | ✅ HECHO Y PROBADO | Archivos en disco + sha256 releído («Disponible en el Mac (hash comprobado)») |
| Repetir Exportar no duplica nada | ✅ HECHO Y PROBADO | `test_2_exportar_dos_veces_no_duplica` |
| Editar el guion invalida la aprobación del vídeo (y la del guion) | ✅ HECHO Y PROBADO | `test_3_editar_guion_invalida_aprobaciones` |
| Fallo de voz o de render se reintenta sin perder el guion | ✅ HECHO Y PROBADO | `test_4_fallo_de_voz…` (proveedor de voz caído simulado) |

Además probado: crear no se duplica (`test_5`), sin guion o sin aprobar se bloquea con mensaje (`test_6`),
guion no válido explica todos los errores (`test_7`), exportación a carpeta sin permisos falla con mensaje y no dice
«Disponible» (`test_8`). Ejecutar: `python -m unittest tests.test_corte1 -v` (≈ 15 s, no toca tus datos).

## Qué hay (EXISTENTE VERIFICADO)
- **Estudio** (`python -m estudio`, puerto 8080; `--puerto 8090` si está ocupado): pestaña Estudio con
  piezas por etapas Brief → Guion → Montaje → Revisión → Exportación, siguiente paso explícito, ideas para hoy
  (kits del calendario, temas con hueco, alertas) e ideas a mano. Sin «score de viralidad» a la vista.
- **Estados separados** (`estudio/db.py`): editorial, producción por versión, aprobaciones idea/guion/vídeo con hash,
  exportación verificada, publicación con URL. Migración automática de las piezas anteriores («antes del flujo»).
- **Guion por escenas** (`fabrica/guion.py`, esquema del megaprompt §9): 3 ganchos, escenas leo/sofi con texto en
  pantalla, afirmaciones con etiqueta + fuente + fecha; validación que lista todos los errores; los guiones antiguos se
  convierten solos.
- **Formatos de arranque:** A (lista por país, última hora), B (verdad o bulo, GTA 5 frente a GTA 6), C (guía breve).
- **Cola de render** (`fabrica/cola.py`): un vídeo a la vez, idempotente, cancelación, reintentos (máx. 3),
  recuperación tras cerrar el Estudio, etapas visibles sin porcentajes. Caché de voces por frase.
- **Exportar** (`fabrica/exportar.py`): automático al pulsar «Aprobar vídeo» (21-nov; si falla, la aprobación se mantiene, avisa y queda el botón Exportar para reintentar); solo la versión aprobada; `.mp4 .txt .srt _portada.jpg .manifiesto.json`;
  idempotente; versión nueva = `_v2` sin pisar; «Marcar subido» pide la URL y mueve a `subidos/`.
- **Modo suscripción** (`ia.modo: suscripcion`): ninguna llamada de pago; `radar/llm.py` lo impide con un mensaje claro;
  podcast y Shorts automáticos se saltan con aviso. Guiones: `/guiones-del-dia` (`.claude/commands/`),
  `python -m fabrica.encargo [id]` y `--validar`. Ideas del día en `estudio/ideas/AAAA-MM-DD.json`.
- **Piezas reales hechas** (16-nov): «¿Juegas antes que México?» (hora por país) y «¿GTA 6 en PC el 19? → BULO»,
  en `~/Movies/Punto de Control/2026-11-16/` (04 y 05). Los 01–03 de esa carpeta son DEMO: no publicar.

## SIMULADO / DEMO
- Las ideas salen de `data/demo.db` (marcadas «demo») mientras `data/radar.db` no tenga vídeos: el Radar de GitHub
  no tiene todavía `YOUTUBE_API_KEY`.
- En las pruebas automáticas la voz es un tono generado (sin internet).

## PENDIENTE (siguientes cortes)
- Navegación Hoy · Radar · Biblioteca · Resultados (hoy todo vive en la pestaña Estudio del panel).
- Comentarios por momento del vídeo; diff entre versiones en la revisión.
- Variación obligatoria de color/disposición/ritmo (H9) y control de parecido con lo publicado en 7 días.
- Zona segura y «texto + voz desde el fotograma 1» se cumplen por diseño de las plantillas, no se miden aún.
- Vídeo largo de YouTube, 3 portadas, voz +10 % en TikTok.
- Corte 2 en adelante: historias, prioridad explicable, fuentes nuevas, resultados a 48 h.

## BLOQUEADO / depende de Javier
- `YOUTUBE_API_KEY` en GitHub Secrets (gratis) para que el Radar traiga vídeos reales.
- El puerto 8080 lo ocupa un `python -m http.server` lanzado desde Antigravity; Claude no tiene permiso para cerrarlo.

## Supuestos tomados
- `estudio/ideas/` y `estudio/guiones/` fuera de git (datos del día). `data/estudio.db` aparte de `radar.db`.
- Manda el megaprompt sobre plan-v2: Crear solo con idea + guion aprobados; sin «score» de viralidad visible.
- Los cortes son los del megaprompt (8), no los de principios-producto (6).
- `fabrica.producir` ya no exporta: solo fabrica para revisar (exportar es un paso aparte).

## Siguiente paso
Javier prueba el corte 1 (3 pasos en README) y decide: publicar las piezas del 18-19 nov con este flujo, o empezar el
corte 2 (historias y prioridad explicable).

## Sesión 21-nov-2026 — carpeta al aprobar, Leo y Sofi animados, formatos mapa y top
### HECHO
- «Aprobar vídeo» copia solo a `~/Movies/Punto de Control/<fecha>/` (si falla, sigue aprobado y avisa).
- Leo y Sofi rediseñados con aire GTA (`fabrica/personajes.py`) y animados en los cortos (`fabrica/presentadores.py`):
  boca al volumen real de la voz, parpadeo, miradas, reacciones del que escucha; franja y = 1030-1340.
  Solo con voz sintética (`fabrica.presentadores: animados` en config.yaml). OJO: `voz_por_defecto` sigue en «propia».
- Formatos nuevos: `mapa` (mapa ilustrativo propio de Leonida, `fabrica/mapa.py`, zoom y pin) y `top` (fichas #3→#1
  con foto y barras). Ejemplos en `examples/guion_demo_{mapa,top}.json`; muestras en `output/muestras/muestra_*.mp4`.
- 76 pruebas OK (`tests/test_presentadores.py` nuevo).
### Limitaciones
- La foto de cada ficha la elige la biblioteca por palabras: con pocos clips de motos/helicópteros puede salir un coche.
  Más gameplay propio etiquetado en `assets/gameplay/` lo arregla.
- El mapa NO es el del juego: contorno de Florida dibujado y posiciones aproximadas (se dice en pantalla).

## Sesión 22-nov-2026 — estilos «arena» y «cartel»
- HECHO: `fabrica/kit_corto.py` (subtítulos palabra a palabra, Leo y Sofi en pixel art, efectos y música
  sintetizados, codificación sin guardar fotogramas), `fabrica/arena.py` y `fabrica/cartel.py`; variantes `duelo` y
  `pistas`; el guion puede forzar `"estilo"`. 83 pruebas OK. Detalle en `docs/estilos-arena-cartel.md`.
- Limitaciones: los guiones demo son de ejemplo (no publicar); arena sale a -15,3 LUFS (dentro del margen de ±2).


## Megaprompt 3.0 «Estudio Total» — decisiones de Rico (26-nov-2026)
Documento: `docs/megaprompt-3.0.pdf` (manda sobre el traspaso; sustituye sus secciones 20–24).
Estado al empezar: `main` limpia, 13 commits sin subir, pyflakes sin errores, 83 pruebas en verde.

| # | Pregunta (§17) | Respuesta de Rico |
|---|---|---|
| 1 | ¿Orden economía → educación → Extremadura → infantil, con GTA en mantenimiento? | **Sí** (26-nov) |
| 2 | Nombre de cada canal | Economía: **Richonomy** · Extremadura: **Iberia Vibes** · Educación: pendiente · Infantil: pendiente (26-nov). Falta: si existen en YouTube y si hay Gmail por marca |

## F0 multicanal — HECHO Y PROBADO (8-dic-2026, rama `claude/project-thread-kahv56`, sin push)
Rico (8-dic): orden Richonomy → Iberia Vibes → educación/infantil → cuentos; quiere además un Radar de nichos
(qué temas de Shorts funcionan) que proponga shorts de calidad. «Glorieta» sigue sin definir.
- `config.yaml` = lo común; cada canal en `nichos/<id>/nicho.yaml` (gta, economia, educacion, extremadura, infantil,
  virales y glorieta apagados). `radar/config.py`: `cfg(nicho)`, `usar_nicho()`, `PC_NICHO`. GTA da lo mismo que antes.
- Estudio: selector de canal en la cabecera; cada pieza guarda su `nicho` y se fabrica/exporta con la marca, voces,
  formatos, textos, aviso legal y carpeta de su canal (Richonomy → `~/Movies/Richonomy`). Gameplay y material de
  Rockstar solo en GTA. Fuera de GTA aún no hay Radar: ideas a mano.
- Richonomy activo: formatos ultima_hora, verdad_bulo, top, guia; estilo impacto (pizarra pendiente); aviso
  «Contenido educativo. No es asesoramiento financiero.» en pantalla (3 s al principio y al final) y en los textos.
- Probado: 90 pruebas en verde, pyflakes, episodio demo de GTA, Estudio aislado en el navegador y un short técnico
  de muestra de Richonomy (IPC nov-2026 del INE) sin pasar por aprobaciones.
- Falta: Radar por canal y Radar de nichos; estilos pizarra/sereno/documental/cuento; personajes propios por canal;
  vídeo de fondo de economía (sin PEXELS_API_KEY sale fondo gráfico).

## Fases 1, 2 y piloto — HECHO Y PROBADO (8-dic-2026, «hazlo todo y súbelo»)
- Fase 1: `fabrica/cumplimiento.py` (riesgo por canal, frases prohibidas, consejos financieros, cifras con fuente en
  riesgo alto, `ai_disclosure` por vídeo, variedad), confirmación de etiqueta de IA y revisión reforzada al aprobar,
  etiqueta ESTIMACIÓN, 11 plantillas en `nichos/_plantillas/`.
- Fase 2: `estudio/director.py` + `Inicio › Hoy`: plan del día con puntuación desglosada, descartadas, semana.
- Piloto: `docs/piloto/PILOTO.md` (plan con 4 canales y 2 shorts de muestra: Richonomy IPC y Gemínidas).
- 99 pruebas en verde; pyflakes; episodio demo de GTA OK.
