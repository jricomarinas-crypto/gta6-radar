# Calidad editorial de los vídeos de directos (prompt de Javier, 18-nov-2026)

> Resumen fiel del prompt que pegó Javier. Lo aplica el comando `/streams` y el código de `fabrica/streams.py`.
> Choque resuelto: el prompt pide «español de España», pero AGENTS.md (manda) dice **español neutro latinoamericano**.

## Objetivo
No «meter todos los vídeos de GTA 6», sino encontrar los mejores momentos entre **fuentes autorizadas**, convertirlos en
piezas originales y descartar lo que no tenga calidad. Optimizar para que el inicio dé una razón real para seguir mirando,
el contenido cumpla la promesa, la edición ayude a entender, Punto de Control aporte algo propio, la procedencia sea
trazable y los resultados permitan aprender. No prometer viralidad ni inventar métricas.

## Reglas (y dónde están implementadas)
| Regla | Implementación |
|---|---|
| Fuentes con permiso documentado; la atribución no sustituye al permiso; sin permiso → bloqueada | Tabla `streamers` (P0/P1/P2), `comprobar_permiso`, `--simular` |
| Nunca vídeos de TikTok (marca de agua), ni quitar marcas, ni suplantar a nadie | `metadatos` bloquea tiktok.com |
| Clasificar el material: gameplay verificado, tráiler, reacción, análisis, rumor, recreación/mod, sin verificar | Campo `clasificacion`; recreación y sin verificar no se publican |
| Elegir por criterio, no por volumen o gritos: 8 criterios de 0 a 5 | Campo `puntuacion`, `nota_editorial()` (heurística, no probabilidad) |
| Si no hay candidatos buenos, decirlo | Comando `/streams`, paso 5 |
| Una idea por vídeo: «Este vídeo muestra ___ y resulta interesante porque ___» | Campo `idea_central` obligatorio |
| Capa propia real: gancho, contexto, momento, aporte propio, desenlace, cierre | Montaje: gancho → clip → giro (congelado+zoom+flecha) → clip → cierre |
| 3 ganchos de enfoques distintos; prohibidos los cebos («no vas a creer», «Rockstar no quiere…», «lo cambia todo», «comenta para que no te pase») | `ganchos_alternativos`, `GANCHOS_PROHIBIDOS` |
| Afirmaciones verificables con fuente; hipótesis de un streamer ≠ confirmación | Campo `afirmaciones` con etiqueta, fuente y fecha |
| Vertical 1080×1920 sin perder la acción (L2 conserva el encuadre completo) | Layout L2 |
| Subtítulos sincronizados, sin inventar palabras inaudibles, con las dudosas marcadas | faster-whisper con marcas por palabra; `<clip>.dudosas.json`; `.srt` editable |
| Audio: voz entendible, sin música no autorizada | −14 LUFS; música de radios → revisión humana (detector en S2) |
| Texto de publicación sin hashtags de relleno ni cebos; crédito según la fuente | `.txt` con crédito, enlace y aviso de IA |
| Manifiesto: fuente, intervalos, creador, permiso, transformaciones, controles, avisos, prueba o publicable | `.manifiesto.json` |
| Control de calidad automático + lista humana; el sistema no se aprueba solo | `controles_tecnicos` (imagen, audio, negros, silencios); estado «lista para revisión»; `_revisar.md` |
| Medir con métricas reales (manual o CSV), sin atribuir un resultado a un solo cambio | Mi canal › Estadísticas (series S1–S6) |
| Pruebas sin servicios externos; muestra sintética etiquetada que no demuestra calidad editorial | `tests/test_streams.py`, `--simular` |

## Pendiente (no implementado todavía)
- Detección automática de candidatos en Twitch (S1) y detector de música/cinemáticas (S2).
- Variantes A/B emparejadas en el manifiesto y comprobación de duplicados contra el catálogo publicado.
