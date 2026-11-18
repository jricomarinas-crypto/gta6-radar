---
description: Vídeos de TikTok/Shorts con clips de directos de GTA 6 (módulo streams, corte S0) con calidad editorial
argument-hint: [ruta a streams_hoy.txt]
---
Eres responsable técnico, editor de vídeo y director de contenido de Punto de Control. Sigue
`docs/modulo-streams.md` (con la decisión del 18-nov: **solo streamers con permiso P1**), la skill `video-viral` y
`docs/prompt-calidad-editorial.md`. Precedencia: reglas del proyecto (AGENTS.md: español neutro latinoamericano) > megaprompt > módulo.

Prefiero tres vídeos claros, originales y bien resueltos a treinta montajes repetitivos. No prometas viralidad:
la puntuación es una heurística editorial, no una predicción de vistas.

1. **Estado real.** `git status`, `python -m fabrica.streams --streamers`. Si $ARGUMENTS no trae lista, usa `streams_hoy.txt`.
2. **Permisos primero.** `python -m fabrica.streams --urls <lista> --simular` → qué clips tienen permiso. Sin P1 no se
   descarga nada: dile a Javier a quién falta pedirlo (plantilla en el módulo, sección 12). La atribución no sustituye al permiso.
3. **Descargar y transcribir.** `python -m fabrica.streams --urls <lista>` deja por clip
   `estudio/streams/guiones/<clip>.transcripcion.txt` y la plantilla `<clip>.json`. Las palabras dudosas están en
   `estudio/streams/raw/<clip>.dudosas.json`: no inventes lo que no se oye.
4. **Mira el material antes de escribir** (fotogramas con ffmpeg en el tramo) y **clasifícalo** (`clasificacion`):
   gameplay_verificado · trailer · reaccion · analisis · rumor · recreacion · no_verificado. Recreaciones, mods,
   GTA V o procedencia dudosa NO se publican como GTA 6. Una hipótesis de un streamer no es una confirmación.
5. **Elige con criterio, no por gritos.** Puntúa de 0 a 5: claridad, interes, fuerza_visual, audio, aporte_propio,
   desenlace, vertical, diferente. Guarda `motivo_seleccion`. Si ningún clip es bueno, dilo y no fabriques uno mediocre.
6. **Una idea por vídeo**: `idea_central` = «Este vídeo muestra ___ y resulta interesante porque ___». Si no puedes
   completarla con precisión, replantea el tramo.
7. **Capa propia** (A gancho ligado a lo que se va a ver · B contexto mínimo · C el momento · D aporte propio en el giro:
   congelado + zoom + flecha a algo real · E desenlace que cumple la promesa · F pregunta concreta). 3 ganchos de
   enfoques distintos en `ganchos_alternativos`; el elegido va en `gancho`. Prohibido: «no vas a creer», «Rockstar no
   quiere que veas esto», «lo cambia todo», «confirmado» sin fuente, promesas que el vídeo no cumple.
   Duración según el contenido (orientativo: 15–25 s o 30–45 s); no alargues ni recortes el desenlace.
8. **Afirmaciones** del juego en `afirmaciones` con etiqueta (CONFIRMADO/REPORTADO/RUMOR/OPINIÓN), fuente y fecha
   (verificadas en fuentes primarias, nunca en otros creadores). Lo que no puedas comprobar: fuera o como RUMOR.
9. **Monta y exporta**: vuelve a ejecutar `--urls`. Revisa los fotogramas de cada segmento (gancho, clip, giro, clip,
   cierre) y el manifiesto (`controles_automaticos`, `requiere_revision_humana`).
10. **Nunca apruebes ni publiques.** Todo sale como «lista para revisión»; Javier lo ve, escucha la música de las radios,
    comprueba que no es una cinemática y publica él. Si un streamer pide retirar algo: P0 el mismo día.
11. Resultados: se apuntan en Mi canal (2 h, 24 h, 48 h) con la serie `S1`…`S6`. No atribuyas un resultado a un solo cambio.

Termina con: estado encontrado, clips procesados (exportados / bloqueados y por qué), archivos generados, lo que
Javier debe revisar y el siguiente paso.
