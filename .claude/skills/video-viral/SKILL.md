---
name: video-viral
description: Estándar de calidad de los vídeos de Punto de Control (TikTok, YouTube Shorts y YouTube). Úsala siempre que escribas guiones (/guiones-del-dia), cambies la Fábrica (fabrica/formatos.py, calidad.py, exportar.py, broll.py), revises un vídeo antes de exportarlo o prepares sus textos de publicación.
---

# Vídeo viral de Punto de Control

Si algo de aquí choca con AGENTS.md, manda AGENTS.md. Ninguna regla de este archivo permite publicar sin el OK de Javier.

Para el detalle de cada tema, carga la skill correspondiente del plugin social-media-skills: `tiktok-script`,
`hook-writer`, `youtube-shorts`, `tiktok-video-publishing`, `captions-and-clipping` y `thumbnail-design`. Para las
portadas y miniaturas editables usa `codesign:video-thumbnail-template`.

## 1. Gancho (0–1 s)

El gancho se dispara a la vez por tres vías:
- **Voz:** la primera frase hablada es el gancho. Nada de «hola», «hoy os traigo» ni «en este vídeo».
- **Texto en pantalla:** el gancho en grande, como mucho 8 palabras, junto con la etiqueta (CONFIRMADO, REPORTADO,
  RUMOR u OPINIÓN).
- **Imagen:** el primer fotograma ya se mueve o cambia. Ni logo ni cabecera de presentación.

El primer fotograma enseña **solo** el gancho y la etiqueta. La tabla, la lista o el veredicto se revelan después,
al ritmo de la voz, para que haya un motivo para quedarse.

Hay que cumplir lo que se promete. Un gancho que el vídeo no paga hunde también el siguiente vídeo.

## 2. Retención

- **Ritmo:** un cambio visual cada 2–3 s como máximo (revelar una fila, zoom, cambio de plano o de fondo, resaltado).
- **Silencios:** ninguno de más de 0,4 s. Se recortan las pausas de las tomas de voz.
- **Pregunta abierta:** se plantea antes del segundo 3 y se responde al final (por ejemplo, «el último país te va a
  sorprender»).
- **Vídeos de más de 30 s:** un segundo gancho hacia la mitad.
- **Lo más fuerte primero,** pero se guarda una recompensa para el final.

### Leo y Sofi en pantalla
Con voz sintética, Leo (gorra cian con gafas de aviador, camisa abierta) y Sofi (melena, gafas de sol en la cabeza,
aros) salen animados en la franja y = 1030-1340, encima de los subtítulos: boca al ritmo de la voz, el que escucha
mira y reacciona (duda ante «?», sorpresa ante «!» o un veredicto, risa con «jaja»). No dejes contenido importante
en esa franja. Son personajes originales: nunca se parecen a Jason ni a Lucia.

### Formatos visuales
`mapa` (zoom de una zona de Leonida a otra, con pin) y `top` (fichas #3 → #1 con foto y barras que se llenan) son
los más parecidos a lo que funciona en TikTok de GTA (mapas, rankings de vehículos, «qué harías»). Úsalos cuando el
tema lo permita; una ficha o un lugar por escena con `item`.

## 3. Cierre en bucle

- La última frase enlaza con la primera, de modo que el vídeo se repite sin que se note el corte.
- Sin despedida de «suscríbete» ni pantalla final. La llamada a la acción es una pregunta para los comentarios
  (por ejemplo, «¿a qué hora juegas tú?»).

## 4. Subtítulos

- Entre 2 y 4 palabras por bloque, en mayúsculas, con la palabra clave en color.
- Sincronizados con la voz y legibles con el móvil a un brazo de distancia.
- Siempre dentro de la zona segura (punto 5).
- Se revisa la ortografía y los nombres antes de exportar.

## 5. Zonas seguras (lienzo de 1080×1920)

Ahí no va nada importante, ni texto ni etiqueta:

| Borde | Margen libre | Qué lo tapa |
|---|---|---|
| Arriba | 210 px | Pestañas de TikTok |
| Abajo | 480 px | Descripción, usuario y música |
| Derecha | 140 px | Botones |
| Izquierda | 60 px | — |

Ahora mismo la cabecera de `formatos.py` está en y=80 (nombre) y y=150 (etiquetas), dentro de la franja superior.
La etiqueta CONFIRMADO/RUMOR no puede quedar tapada: hay que bajarla.

## 6. Duración

Los rangos están en `config.yaml` → `fabrica.duraciones`.
- **TikTok:** 25–45 s. Si buscas las Recompensas para creadores, 61–75 s.
- **Shorts:** 25–60 s. Lo mejor es menos de 30 s para que lo vean entero, o 50–60 s para sumar más visualizaciones.

## 7. Que no parezca hecho por IA

- **Voz:** la de Javier por defecto. Frases habladas, cortas, con muletillas naturales. Nada de tono de redacción.
- **Frases prohibidas:** «sumérgete», «en el vasto mundo de», «sin más preámbulos», «¡prepárate!»,
  «no te lo pierdas», «¿listos?», «¡vamos allá!», «descubre», «increíble» sin dato.
- **Plantillas:** se alternan formatos, colores de barra y fondos. Dos vídeos seguidos no pueden ser iguales.
- **Fondo:** vídeo real con licencia y créditos, como Pexels o clips propios. Nada de imágenes generadas que
  parezcan reales.
- **Datos:** concretos y con fuente (hora, país, precio). Lo genérico es lo que delata a la IA.

## 8. Originalidad y normas

- **Cuentas de TikTok:** cada cuenta recibe un archivo distinto (otro gancho, orden, fondo o montaje). Nunca el
  mismo archivo en dos cuentas.
- **Material ajeno:** nada de vídeo, audio, imágenes ni logos de Rockstar o de otros creadores. Sin spoilers.
- **Etiqueta de IA:** si la voz es sintética (Leo y Sofi), se marca como contenido generado por IA en TikTok y
  YouTube. `exportar.py` ya lo indica en los textos.
- **Etiquetas de veracidad:** CONFIRMADO, REPORTADO, RUMOR y OPINIÓN, como en AGENTS.md. Un RUMOR lo dice también
  la voz.

## 9. Exportación

- **Vídeo:** H.264, 1080×1920, 30 fps, CRF 18 en el render final. Las plataformas recomprimen, así que conviene que
  el original llegue con buena calidad.
- **Audio:** AAC 48 kHz a 192 kbps, −14 LUFS y pico real de −1,5 dB.
- **Portada:** titular legible a 200 px de ancho, etiqueta visible y sin elementos dentro de las zonas tapadas.

## 10. Control de calidad antes de exportar

Ya lo comprueba `fabrica/calidad.py`:
- tamaño 1080×1920
- duración
- volumen (LUFS)
- gancho
- etiqueta
- fuente con enlace
- que un RUMOR lo diga la voz

Falta añadirlo a `calidad.py`:
- [ ] El primer fotograma contiene el gancho (el texto de `guion.gancho`) y no la tabla completa.
- [ ] Hay un cambio visual cada 3 s como máximo, medido sobre los cambios de fotograma o con `scdet` de ffmpeg.
- [ ] No hay silencios de más de 0,6 s (`silencedetect`).
- [ ] Ninguna caja de texto invade las zonas seguras del punto 5.
- [ ] La última línea del guion conecta con la primera (bucle) y termina en una pregunta o en una recompensa.

Igual que ahora, un fallo no bloquea la pieza: se marca en rojo en el Estudio y en `_revisar.md`, y decide Javier.

## 11. Textos de publicación

**TikTok:**
- La palabra clave va en la primera línea, por ejemplo «GTA 6 hora de lanzamiento en México».
- Entre 3 y 5 hashtags relevantes, con #GTA6 primero.
- Comentarios, dúos y stitch activados.

**Shorts:**
- Título de 60 caracteres como mucho, con la palabra clave al principio.
- Descripción con las fuentes.
