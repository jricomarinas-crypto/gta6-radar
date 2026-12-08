# Fase piloto (8-dic-2026): plan del día con 4 temas y 2 shorts

## Plan del día del Director de contenido (`Inicio › Hoy`)
| Puntos | Canal | Idea | Riesgo | Fuente (fecha) |
|---|---|---|---|---|
| 92,0 | EDUCACIÓN | Gemínidas 2026: hasta 150 estrellas fugaces por hora | medio | IGN · Observatorio Astronómico Nacional (2026-12-08) |
| 84,5 | IBERIA VIBES | Por qué miles de grullas eligen Extremadura cada invierno | bajo | Junta de Extremadura · grulla común (2026-12-08) |
| 84,0 | RICHONOMY | La inflación baja al 4,1 %: qué significa para tus ahorros | alto | INE · IPC adelantado de noviembre (2026-11-27) |
| 59,3 | PUNTO DE CONTROL | GTA 6 en PC: qué ha confirmado Rockstar | medio | SPORT (2026-11-17) |
| 54,6 | PUNTO DE CONTROL | GTA 6: imágenes del clima dinámico | medio | MMOEXP (2026-11-17) |

Las ideas de GTA puntúan menos porque sus noticias tienen tres semanas (el Radar no trae datos nuevos sin
`YOUTUBE_API_KEY`) y no tienen ganchos preparados. Richonomy resta 10 puntos por ser de riesgo alto (finanzas).

## Shorts de muestra (pruebas técnicas, sin aprobar)
| Short | Canal | Duración | Calidad | Etiqueta de IA | Guion |
|---|---|---|---|---|---|
| IPC de noviembre | RICHONOMY | 29 s | OK (avisos: 2 silencios > 0,6 s; el cierre no hace bucle) | voz sintética | `docs/piloto/richonomy-ipc-noviembre.json` |
| Gemínidas 2026 | EDUCACIÓN | 31 s | OK (avisos: 1 caja de texto en zona que tapa TikTok; silencios) | voz sintética | `docs/piloto/educacion-geminidas.json` |

Los dos son 1080×1920, a −15,2 LUFS (objetivo −14 ±2), y cada cifra tiene fuente y fecha. El de Richonomy lleva el
aviso «Contenido educativo. No es asesoramiento financiero.» en pantalla y la etiqueta ESTIMACIÓN en el cálculo
«de 100 € a unos 104 €».

## Resumen en 10 líneas
1. El Estudio ya no depende de un tema: hay 11 plantillas y cada canal es una ficha.
2. El Director de contenido elige cada día entre los canales activos y enseña el desglose de cada puntuación.
3. El plan de hoy mezcla 4 canales. Sin fuente con URL y fecha, una idea no pasa.
4. Los controles son los mismos para todos los canales: nivel de riesgo, frases prohibidas, consejos financieros bloqueados y etiqueta de IA por vídeo.
5. En riesgo alto (Richonomy) y en el canal infantil, aprobar un vídeo exige confirmar la revisión humana.
6. El control de variedad avisa y propone otro ángulo. Bloquearlo es opcional (`variedad.bloquear`).
7. Los dos shorts piloto pasan el control de calidad, pero el fondo es gráfico porque no hay clave de Pexels.
8. GTA sale igual que antes: 99 pruebas en verde, pyflakes sin errores y el episodio de demo sin fallos.
9. Todavía no hay motor de guiones con nota de 1 a 10, ni Radar de nichos externo, ni aprendizaje a 7 y 30 días con métricas reales.
10. Educación e Iberia Vibes ya están activos. Infantil, virales, música y Glorieta siguen apagados.

## Decisiones para Rico
1. Nombre definitivo del canal de Educación.
2. ¿Pones `PEXELS_API_KEY` en `.env`? Sin vídeo real de fondo, todo parece «de plantilla».
3. ¿Modo de autonomía por canal? Hoy todos están en «Solo sugerir».
4. ¿Activamos «Tema libre» y «Música» (con Suno) como canales?

## Las 5 acciones siguientes
1. Motor de guiones (Fase 3): brief, 3 ganchos, nota de 1 a 10 con mínimo de 8 y variantes A/B.
2. Radar de nichos con fuentes oficiales y permitidas: ranking diario «sube ahora / consolidado / saturado».
3. Crear canales desde el Estudio con un formulario basado en las plantillas, sin editar archivos.
4. Pantalla «Estado» con semáforo de servicios y claves.
5. Aprendizaje a 7 y 30 días cuando haya métricas en Mi canal.

## Riesgos
- Sin Pexels ni material propio, los vídeos de temas nuevos son gráficos: riesgo de «contenido de plantilla».
- La agenda de cada canal se rellena al investigar. Sin investigación nueva, el plan se queda sin ideas.
- El Radar de GTA no trae vídeos sin `YOUTUBE_API_KEY`.
- Los modos «Preparar borrador» y «Producir completo» todavía son solo etiquetas: el guion lo escribe Claude en la sesión.
