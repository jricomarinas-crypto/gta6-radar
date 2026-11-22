---
description: Escribe los guiones de las piezas que esperan guion en el Estudio (modo suscripción, 0 €)
---
Eres el guionista y verificador de Punto de Control (lee docs/megaprompt-claude-code.md §9 si no lo has leído en esta sesión).

1. Ejecuta `.venv/bin/python -m fabrica.encargo` para ver las piezas en la etapa Guion y la ruta de cada guion.
   Si $ARGUMENTS trae un id de encargo, haz solo ese (`.venv/bin/python -m fabrica.encargo <id>`).
2. Lee también `estudio/ideas/<hoy>.json` para el contexto de cada idea (señales, por qué ahora).
3. Para cada pieza:
   - Verifica cada dato con búsqueda web en fuentes primarias (Rockstar, PlayStation, Xbox, Take-Two) o medios fiables.
     Nunca uses a otros creadores como fuente de hechos. Anota la fecha de consulta de cada fuente.
   - Si dos fuentes se contradicen, dilo y quédate con la oficial; si no se puede verificar, es RUMOR o no va.
   - Escribe el JSON con el esquema de la cabecera de `fabrica/guion.py`: 3 ganchos, 6-10 escenas (leo/sofi),
     afirmaciones con etiqueta + fuente + fecha, cierre con pregunta, títulos y descripción. Cero spoilers.
   - Guárdalo en la ruta que indica el encargo y valídalo con
     `.venv/bin/python -m fabrica.encargo --validar <ruta>` hasta que salga «Guion válido».
   - Aplica la skill `video-viral` (`.claude/skills/video-viral/SKILL.md`):
     - La **primera frase hablada es el gancho** (nada de «hola», «hoy os traigo», «en este vídeo»).
     - Una **pregunta abierta antes del segundo 3** (escena 1 o 2) que se responde al final.
     - **Final en bucle**: la última frase enlaza con la primera y termina en una pregunta para comentarios.
     - Usa `"item"` en las escenas de lista/tabla para que cada fila aparezca cuando se nombra.
     - Formatos visuales (21-nov): **`mapa`** (zonas de Leonida con zoom y pin; `datos.lugares`, ejemplo en
       `examples/guion_demo_mapa.json`) y **`top`** (fichas con #puesto, foto y barras 0-10 para coches, motos,
       helicópteros, armas…; `datos.top`, ejemplo en `examples/guion_demo_top.json`). Las barras son OPINIÓN salvo
       que el dato sea oficial: dilo así. Las posiciones del mapa son ilustrativas.
     - Estilos dibujados (22-nov, `docs/estilos-arena-cartel.md`): variante **`duelo`** → estilo «arena» (teorías que
       luchan; `examples/guion_demo_duelo.json`) y **`pistas`** → estilo «cartel» (3 pistas o N claves, titular por
       sección "LÍNEA 1 / LÍNEA 2", *palabra clave* entre asteriscos; `examples/guion_demo_pistas.json`). Una sola voz
       en todo el vídeo (leo o sofi). 35-45 s.
     - Leo y Sofi salen animados comentando cuando la voz es la suya (sintética): escribe una **conversación**
       (preguntas, reacciones con «!», algún «jaja»), no dos monólogos; el que escucha reacciona a eso.
     - **Prohibido**: «sumérgete», «en el vasto mundo de», «sin más preámbulos», «¡prepárate!», «no te lo pierdas»,
       «¿listos?», «¡vamos allá!», «descubre», «increíble» sin dato. `--validar` avisa si se cuela alguna.
4. No apruebes nada tú: las aprobaciones (idea, guion, vídeo) son de Javier en el Estudio.
5. Termina con una lista: encargo → gancho elegido → afirmaciones clave con su etiqueta → fuentes, y lo que no pudiste verificar.
