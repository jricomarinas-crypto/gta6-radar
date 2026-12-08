# Fase 0 — Auditoría del estado actual (8-dic-2026)

Auditoría sin cambios de código. Revisa lo construido, incluidos los 3 commits multicanal de hoy, frente a las reglas
duras del prompt maestro de Rico. Rama local `claude/project-thread-kahv56`, 16 commits sin subir a GitHub.

## Resumen en 10 líneas
1. Hay 16 commits solo en el Mac (13 de antes y 3 de hoy), sin push. GitHub Actions sigue con la versión antigua.
2. La configuración ya funciona por canal (`nichos/<id>/nicho.yaml`) y GTA sale idéntico: lo comprueban una prueba y el episodio de demo.
3. Con el selector de canal del Estudio, cada pieza se fabrica y se exporta con la marca y la carpeta de su canal.
4. Richonomy está activo y el resto de canales apagados. Glorieta no está definida.
5. Rockstar y el gameplay de GTA solo entran en GTA, y el código lo controla.
6. Hay 90 pruebas en verde y pyflakes no da errores. `.claude/launch.json` sigue fuera de git y los planos del tráiler siguen como estaban.
7. **No cumple:** no hay un campo `ai_disclosure` por vídeo. Hoy solo se guarda `voz` (propia/sintética) y el aviso es un texto.
8. **No cumple:** no existe ningún control de variedad. Nada impide sacar piezas seguidas con el mismo formato y estilo.
9. **Cumple a medias:** Richonomy tiene aviso legal en pantalla y en el texto, pero las «frases prohibidas» del canal (hazte rico, sin riesgo…) solo se muestran y no se bloquean. Tampoco hay comprobaciones legales de finanzas.
10. **Cumple a medias:** el canal infantil está apagado y sin plataformas, así que no se puede crear nada. Aun así, no hay ni revisión humana obligatoria ni comprobaciones COPPA en el código.

## Reglas duras: estado
| Regla | Estado | Dónde |
|---|---|---|
| Sin push sin permiso | OK (16 commits locales) | git |
| launch.json fuera de git | OK | `.gitignore` no lo ignora; simplemente no se añade |
| Planos del tráiler se mantienen | OK, sin tocar | `fabrica/biblioteca.py` |
| pyflakes y pruebas en verde | OK (90) | `tests/` |
| GTA idéntico | OK | `tests/test_nichos.py`, episodio demo |
| Subidas en privado | OK en GTA (`privacidad: private`); Richonomy no tiene subida todavía | `nichos/gta/nicho.yaml` |
| Toda cifra con fuente y fecha | OK para las afirmaciones del guion (la validación lo exige); los cálculos derivados no tienen etiqueta propia | `fabrica/guion.py` |
| Rockstar solo en GTA | OK | `usar_gameplay`, `material_oficial` |
| Claves solo en variables de entorno | OK (no hay `.env`; nombres de secretos, nunca valores) | `radar/config.py` |
| `ai_disclosure` por vídeo | **FALTA** | `estudio/db.py`, `fabrica/exportar.py` |
| Richonomy solo educativo, sin consejos ni «experto» | **A MEDIAS**: hay aviso, pero no se bloquean frases ni consejos; los narradores sintéticos se llaman «Narrador/Narradora» (no se presentan como expertos) | `nichos/economia/nicho.yaml` |
| Control de variedad | **FALTA** | — |
| Infantil con revisión humana obligatoria | **A MEDIAS**: apagado y bloqueado, sin flujo de revisión | `estudio/servidor.py` |

## Otras cosas que no encajan
- Las reglas que imprime `fabrica/encargo.py` siguen siendo de GTA («leo y sofi», «español neutro latinoamericano»), también para Richonomy, que es es-ES.
- En el guion de muestra de Richonomy etiqueté como CONFIRMADO el cálculo «de 100 € a unos 104 €». Es una deducción del dato del INE, no un dato publicado: haría falta la etiqueta ESTIMACIÓN.
- Las voces del guion se siguen llamando `leo`/`sofi` en todos los canales. En Richonomy suenan como Narrador y Narradora.
- Sin `PEXELS_API_KEY`, Richonomy sale con fondo gráfico liso. Corre el riesgo de parecer «contenido de plantilla» ante YouTube.
- El Radar, la Investigación y Mi canal siguen siendo solo de GTA aunque elijas otro canal.

## Decisiones para Rico
1. ¿Subo los 16 commits a GitHub? Hasta entonces, el Radar horario usa la versión vieja.
2. ¿Creamos la etiqueta ESTIMACIÓN para cálculos propios en Richonomy?
3. Para `ai_disclosure`, propongo estos valores: `ninguno` (voz tuya y vídeo real), `voz_sintetica`, `imagen_sintetica` y `voz_e_imagen_sintetica`. ¿Te valen?
4. Control de variedad: propongo avisar con 2 piezas seguidas del mismo formato y estilo en un canal, y bloquear a la 3.ª. ¿Te parece bien?
5. ¿Qué es Glorieta?

## Las 5 acciones siguientes (Fase 1, cimientos)
1. Campo `ai_disclosure` por versión de vídeo, calculado solo (voz y fondo), en la exportación y en el manifiesto.
2. Control de variedad por canal en el Estudio (aviso y bloqueo), con pruebas.
3. Bloquear en la validación del guion las frases prohibidas de cada canal y los consejos personalizados en Richonomy.
4. Reglas del encargo por canal (idioma, voces y etiquetas) y etiqueta ESTIMACIÓN si Rico la aprueba.
5. Revisión humana obligatoria registrada para el canal infantil antes de exportar, aunque siga apagado.

## Riesgos
- **Monetización:** fondos lisos y formatos repetidos pueden caer en «contenido genérico o de plantilla» (política de YouTube de julio de 2026).
- **Legal (finanzas):** sin bloqueo automático, un guion podría colar un consejo personalizado. Hoy depende de que yo lo escriba bien.
- **Desfase con GitHub:** 16 commits sin subir. Si el Mac falla, se pierden.
- **Infantil:** sin revisión ni comprobaciones COPPA en el código, activarlo hoy sería un error.
- **Cuota de YouTube:** el Radar de nichos (Fase 2) gastará búsquedas. Hay que repartir las 100 al día o usar RSS.
