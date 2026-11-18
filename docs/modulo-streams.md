# MÓDULO STREAMS — TikToks con lo que pasa en los directos de GTA 6

> Anexo al megaprompt y al plan v2. Decisión de Javier del 18-nov-2026.
> Para Claude Code: cópialo en `docs/modulo-streams.md`. Empieza por el corte **S0** (sección 11) antes que cualquier otro hito.
> Precedencia: reglas del proyecto > megaprompt > **este documento** > principios > plan-v2.

> **Decisión de Javier del 18-nov-2026 (en Claude Code): solo streamers con permiso (P1).**
> `streams.permitir_cita: false`. El nivel P2 (cita sin permiso) queda desactivado: no se usa ningún clip de un
> streamer que no haya dado su OK por escrito o que no esté en una campaña de clipping a la que Javier se haya unido.
> Donde este documento dice `permitir_cita: true`, manda esta decisión.

---

## 0. Qué cambia

**Decisión (18-nov-2026):** los vídeos de TikTok (y, de paso, YouTube Shorts) se hacen con momentos de los directos de GTA 6 en Twitch, YouTube Live y Kick, con una capa propia de Punto de Control encima.

- Sustituye a la **decisión 6** del megaprompt (opción A, sin gameplay) para este módulo.
- Sustituye, solo para los clips de directos que cumplan este documento, la regla «contenido 100 % propio» del plan v2 (regla 2 y «Regla de uso» de Fuentes).
- **No cambia:** nada se publica sin que Javier lo vea, cero spoilers, etiquetas CONFIRMADO / RUMOR en todo dato, aviso de IA activado.

**Por qué ahora.** GTA 6 se juega desde las 12:00 (hora de España) del 18-nov en Nueva Zelanda. En 30 minutos pasó de 2,5 millones de espectadores en Twitch y Streams Charts estima más de 5,3 millones en todas las plataformas (datos preliminares). Varios streamers españoles ya juegan con el truco de la región de Nueva Zelanda; los grandes abren esta tarde-noche, y Ciudad de México desbloquea hacia las 7:00 del 19 (hora de España). Esas horas son la mejor ventana del año para «mientras tú esperas, en los directos ya pasa esto».

---

## 1. Los tres riesgos que el módulo resuelve por diseño

| Riesgo | Qué pasa si se ignora | Cómo lo resuelve el módulo |
| --- | --- | --- |
| **Derechos del streamer** | Poder hacer un clip en Twitch no da permiso para resubirlo y ganar dinero con él. Reclamación o aviso de copyright en TikTok/YouTube | Niveles de permiso por streamer (sección 2) y botón Retirar |
| **Originalidad en TikTok** | Lo resubido sin edición creativa (y lo que lleva marca de agua de otra app) no sale en Para ti. Creator Rewards no paga clips copiados o con cambios mínimos | Capa propia obligatoria (sección 4) y control de proporción de material ajeno |
| **Rockstar y la música** | Rockstar retira spoilers (final, montajes de cinemáticas, grandes giros) también después del lanzamiento, y su permiso es para uso no comercial. Las radios del juego llevan canciones con licencia: TikTok ya cortó un directo de GTA 6 a DjMaRiiO por la música | Filtro de spoilers, nunca cinemáticas, detector de música (sección 7) |

> Nota: esto es diseño de producto, no asesoramiento legal. En España no existe el *fair use* estadounidense y el derecho de cita es más estrecho. El nivel P2 es un riesgo que asume Javier.

---

## 2. Niveles de permiso

Cada streamer tiene un nivel en la tabla `streamers`. La fábrica no descarga ni monta nada de un streamer sin nivel.

| Nivel | Quién | Qué puede montar la fábrica |
| --- | --- | --- |
| **P1 — Con permiso** | Streamer que dio el OK por escrito (DM o email, guardado como prueba) o que tiene una campaña de clipping a la que Javier se ha unido | Clips largos, compilaciones, piezas de 61+ s para Creator Rewards |
| **P2 — Cita comentada** | Cualquier otro streamer, solo si `streams.permitir_cita: true` | Máx. **20 s seguidos** de un clip y máx. **50 %** de la duración de la pieza. Capa propia completa. Crédito visible todo el vídeo |
| **P0 — Bloqueado** | Quien pidió que no se le clipee, o lista negra de Javier | Nada |

**Nunca, en ningún nivel:** resubir un clip tal cual, usar vídeos descargados de TikTok (llevan marca de agua), montar cinemáticas, enseñar el final o giros de la historia.

`permitir_cita` está en `true` por decisión de Javier del 18-nov. Se apaga con un cambio en `config.yaml` y entonces solo se usan streamers P1.

---

## 3. Flujo de punta a punta

1. **Detectar** (cada 30 min del 18 al 22-nov; cada hora después)
   - **Twitch (API Helix, gratis):** `GET /helix/games?name=Grand Theft Auto VI` → `game_id`. Luego `GET /helix/clips?game_id=<id>&started_at=<ahora − 6 h>&first=100`, paginando. Campos útiles: `view_count`, `language`, `broadcaster_name`, `created_at`, `duration`, `vod_offset`, `title`. Basta un token de aplicación (*client credentials*).
   - **YouTube Live:** `search` con `eventType=live`, `q="GTA 6"`, `relevanceLanguage=es`, dentro del límite diario de búsquedas del plan.
   - **Kick, TikTok Live y lo demás:** Javier pega el enlace en la **Bandeja**.
2. **Puntuar** cada clip:
   - vistas por hora desde que se creó, divididas por el tamaño habitual del canal (un canal pequeño con muchas vistas = momento que tira solo);
   - bonus por idioma `es` (los clips en inglés valen con subtítulos y voz en español, con menos peso);
   - bonus si el streamer es P1; frescura (< 6 h sube);
   - penalización por duplicado: mismo streamer y `vod_offset` a menos de 60 s de otro clip ya elegido;
   - el riesgo (spoiler, música, permiso) se aplica como en el score del plan v2.
3. **Filtrar:** permisos (sección 2), spoilers y música (sección 7).
4. **Descargar** solo los clips que pasan el filtro y que Javier ha elegido, con `yt-dlp`, a `estudio/streams/raw/` (fuera de la carpeta de exportación). Se guarda URL, streamer, fecha y nivel de permiso.
5. **Entender:** transcripción local con `faster-whisper` y marcas de tiempo por palabra. Se busca el pico de reacción (subida brusca de volumen de voz) para recortar la entrada y la salida.
6. **Guion de la capa propia** (modo suscripción: lo escribe Claude Code en la sesión): gancho, contexto, giro y pregunta final, en el esquema JSON del megaprompt con un campo nuevo `clips: [{clip_id, desde_s, hasta_s, layout}]`.
7. **Montar en vertical** con uno de los 3 layouts (sección 5).
8. **Control de calidad** (sección 9).
9. **Exportar** a `TikTok/` y `YouTube Shorts/`. El `.txt` incluye el crédito y el enlace al canal del streamer. El `manifiesto.json` registra el clip original, los segundos usados y el nivel de permiso.

---

## 4. Capa propia obligatoria

Es lo que convierte un clip ajeno en un vídeo de Punto de Control y lo que TikTok necesita ver para no tratarlo como resubida.

- **0–2 s — gancho propio:** voz de Leo o Sofi y texto grande, antes o encima del clip. Ej.: «En México aún faltan 16 horas. En Nueva Zelanda ya están haciendo esto».
- **Crédito fijo todo el vídeo:** «🔴 EN DIRECTO · @streamer en Twitch», arriba y legible, más la mención en el texto del post.
- **El giro a mitad:** congelar la imagen, hacer zoom, señalar con una flecha y explicar en 3–6 s qué ha pasado o por qué importa. Mínimo un giro por pieza.
- **Subtítulos palabra a palabra** de lo que dice el streamer y de Leo/Sofi, en dos colores distintos.
- **Cierre propio:** pregunta para comentarios («¿Tú harías lo mismo?»).
- **Etiqueta en pantalla** si se afirma algo del juego (CONFIRMADO / REPORTADO / RUMOR / OPINIÓN).
- Marca de Punto de Control discreta en una esquina.

---

## 5. Layouts verticales (16:9 → 9:16)

| Layout | Cómo se ve | Cuándo |
| --- | --- | --- |
| **L1 — Cámara arriba** | La cara del streamer en el tercio superior, el juego en los dos tercios inferiores | El streamer tiene facecam. Se detecta con `mediapipe` en los primeros fotogramas y el recorte se guarda en su ficha para reutilizarlo |
| **L2 — Fondo desenfocado** | El clip 16:9 entero en el centro, el mismo clip ampliado y desenfocado de fondo, título arriba y subtítulos abajo | No hay facecam o se necesita ver toda la pantalla. **Es el layout del corte S0** |
| **L3 — Zoom a la acción** | Recorte 9:16 centrado en lo que pasa | Detalles, físicas, cosas pequeñas |

Filtro de ffmpeg para L2:

```
[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:2[bg];
[0:v]scale=1080:-2[fg];
[bg][fg]overlay=(W-w)/2:(H-h)/2
```

La variación obligatoria del plan v2 sigue: el color del crédito, la posición del título y el ritmo de los congelados cambian entre piezas.

---

## 6. Formatos de directos

| # | Formato | Cuándo | Gancho tipo | Duración |
| --- | --- | --- | --- | --- |
| S1 | **Mientras tú esperas** | Hasta el desbloqueo en Latinoamérica (19-nov, ~7:00 hora de España) | «En [país] aún faltan X horas. En los directos ya pasa esto» | 20–35 s |
| S2 | **La reacción del día** | Siempre | «[Streamer] no se lo esperaba» + el momento | 20–35 s |
| S3 | **El detalle que nadie vio** | Siempre | «Mira la esquina de la pantalla» + congelado y zoom | 25–40 s |
| S4 | **Top 5 de los directos de hoy** | Cada noche | «El número 1 tiene 2 millones de personas mirando» | 61–75 s (Creator Rewards). Con streamers P2: máx. 7 s por momento |
| S5 | **¿Bug o realismo?** | Primer fin de semana | Leo y Sofi discuten un fallo o una física rara | 25–40 s |
| S6 | **Lo que en GTA 5 era imposible** | Primera semana | «13 años esperando para esto» + gráfico propio de GTA 5 | 25–45 s |

Prioridad del 18 y 19-nov: **S1 y S2**. Desde el 20-nov: S2, S3 y S4.

---

## 7. Música, spoilers y retirada

**Música de las radios.**
- Se separa el audio del clip con **Demucs** (`htdemucs`, gratis, funciona en Apple silicon) en voz y acompañamiento.
- Si la energía del acompañamiento supera el umbral en el tramo usado, se usa solo la pista de voz (la reacción del streamer) y se añade música sin copyright con *ducking*.
- Si la pista de voz contiene canto, la pieza va marcada en `_revisar.md` como «había música: escucha el audio antes de subir».

**Spoilers.**
- Descarte automático si el título del clip o la transcripción contienen palabras de `streams.palabras_spoiler`.
- Nunca cinemáticas: si el clip es una cinemática (sin HUD, bandas negras detectadas con `ffmpeg cropdetect`, o diálogo continuo sin control del jugador), se descarta o se marca para Javier.
- Preferencia por juego libre: conducción, persecuciones, NPC, físicas, reacciones.

**Retirada.**
- Botón **Retirar** en la ficha del streamer: pasa a P0, borra sus clips de la carpeta y crea una tarea para que Javier borre lo publicado.
- Regla: si un streamer lo pide, se retira el mismo día, sin discutir.

---

## 8. Datos nuevos

```sql
CREATE TABLE streamers (
  id TEXT PRIMARY KEY, plataforma TEXT, nombre TEXT, url TEXT, idioma TEXT,
  permiso TEXT CHECK (permiso IN ('P0','P1','P2')),
  prueba_permiso TEXT,            -- enlace o captura del OK
  facecam_recorte TEXT,           -- "x,y,w,h" para el layout L1
  notas TEXT, actualizado_en TEXT);
CREATE TABLE clips_stream (
  id TEXT PRIMARY KEY, plataforma TEXT, url TEXT, streamer_id TEXT, titulo TEXT,
  idioma TEXT, vistas INTEGER, creado_en TEXT, duracion REAL, vod_offset INTEGER,
  score REAL, riesgo_spoiler REAL, musica INTEGER, estado TEXT, ruta_raw TEXT, visto_en TEXT);
CREATE TABLE pieza_fuentes (
  pieza_id TEXT, clip_id TEXT, desde_s REAL, hasta_s REAL,
  PRIMARY KEY (pieza_id, clip_id, desde_s));
```

`pieza_fuentes` permite comprobar las reglas de 20 s seguidos y 50 % de cada pieza.

---

## 9. Configuración y claves

```yaml
streams:
  activo: true
  plataformas: ["twitch", "youtube", "bandeja"]
  idiomas: ["es", "en"]          # es primero
  ventana_horas: 6
  frecuencia_min: 30             # 60 a partir del 23-nov
  permitir_cita: true            # false = solo streamers P1
  cita_max_segundos_seguidos: 20
  cita_max_proporcion: 0.5
  layouts: ["camara-arriba", "desenfoque", "zoom"]
  detector_musica: true
  palabras_spoiler: ["final", "ending", "spoiler", "muere", "muerte de", "créditos", "última misión", "epílogo"]
```

Claves nuevas en `.env` (nunca en el código ni en el chat): `TWITCH_CLIENT_ID` y `TWITCH_CLIENT_SECRET`, que se crean gratis en la consola de desarrolladores de Twitch.

Herramientas nuevas en `tools/instalar_estudio.sh`: `yt-dlp`, `faster-whisper`, `demucs`, `mediapipe`.

---

## 10. Control de calidad (se suma al del megaprompt)

| Comprobación | Regla |
| --- | --- |
| Permiso | El streamer tiene nivel P1 o P2 (con `permitir_cita: true`), registrado en el manifiesto |
| Proporción | En P2: ningún tramo ajeno de más de 20 s seguidos y como máximo el 50 % de la pieza |
| Capa propia | Gancho propio en 0–2 s, al menos un congelado con explicación y cierre propio |
| Crédito | Visible durante todo el vídeo y presente en el `.txt` |
| Marcas de agua | Ninguna de TikTok ni de otras apps |
| Música | Sin acompañamiento detectado, o marcada para revisión en `_revisar.md` |
| Spoilers | Ninguna palabra de la lista; no es una cinemática |

Si una pieza falla en permiso, proporción o spoilers, no se exporta: aparece en rojo con el motivo.

---

## 11. Cortes de implementación

- [ ] **S0 — Hoy (1–2 h).** `python -m fabrica.streams --urls streams_hoy.txt`: lee URLs de clips, descarga, transcribe, monta con el layout L2, añade gancho y cierre con voz de Leo o Sofi, subtítulos palabra a palabra y crédito, y exporta a `TikTok/` y `YouTube Shorts/` de la carpeta del día. Los guiones de la capa propia los escribe Claude Code en la sesión. *Prueba:* con 3 URLs salen 3 MP4 verticales con su `.txt` en la carpeta de hoy.
- [ ] **S1 — Radar de directos.** Ingesta de clips de Twitch por API, score y pestaña **Directos** en el Estudio con el top de clips y el botón Crear. *Prueba:* el top se actualiza solo cada 30 min y Crear fabrica la pieza.
- [ ] **S2 — Seguridad.** Tabla de streamers con niveles, botón Retirar, layout L1 con detección de cámara, detector de música y filtro de spoilers. *Prueba:* un clip con música sale con solo la voz y una palabra de spoiler bloquea el clip.
- [ ] **S3 — Formatos.** S1–S6, compilación de 61+ s y aprendizaje por streamer y formato (qué streamers y qué tipo de momento dan más vistas). *Prueba:* el informe del lunes dice qué streamers y formatos funcionan mejor.

El resto de hitos del plan v2 (H3–H10) se retoma después de S2.

---

## 12. Qué hacer hoy mientras se construye S0

- [ ] Twitch → categoría **Grand Theft Auto VI** → idioma **Español** → pestaña **Clips** → últimas 24 h. Copiar los 5–10 más vistos en `streams_hoy.txt`, uno por línea.
- [ ] Elegir juego libre y reacciones; saltar cinemáticas y misiones de historia.
- [ ] Enviar 3–5 mensajes de permiso a streamers medianos en español (plantilla abajo). Los grandes casi nunca contestan; los medianos suelen agradecerlo.
- [ ] Mirar si hay campañas de clipping de GTA 6 abiertas (Content Rewards en Whop): pagan por vistas y el permiso viene incluido.
- [ ] Publicar primero el formato **S1** antes de las 7:00 del 19-nov (hora de España).

**Mensaje para pedir permiso** (DM de Twitch, X o Instagram):

> Hola, [nombre]. Llevo Punto de Control, un canal en español sobre GTA 6. ¿Me das permiso para subir clips cortos de tus directos de GTA 6 a TikTok y YouTube Shorts? Siempre con tu nombre en pantalla, enlace a tu canal y sin spoilers. Si algún día quieres que quite algo, lo quito ese mismo día. ¡Gracias y buen directo!

---

## 13. Dinero

- **Creator Rewards de TikTok:** solo paga piezas de 61+ s con aportación propia clara. Los clips poco editados no cobran. Por eso S4 y la capa propia.
- **Campañas de clipping:** el 14-nov había dos campañas de GTA en Content Rewards (una de música a 0,70 $ por 1.000 vistas y una de un streamer de roleplay a 1,50 $). Se revisan a diario esta semana: es dinero desde el primer vídeo y con permiso.
- **YouTube:** el material de GTA en vídeos monetizados queda fuera del permiso no comercial de Rockstar. Los Shorts con clips se suben, pero el vídeo largo monetizado sigue con material propio.

---

## 14. Cómo pedírselo a Claude Code

> «Lee `docs/megaprompt-claude-code.md` y `docs/modulo-streams.md`. Implementa el corte S0 ahora. Pruébalo con las URLs de `streams_hoy.txt` y enséñame los vídeos.»
