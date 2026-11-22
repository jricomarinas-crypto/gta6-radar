# Estilos «arena» y «cartel» (22-nov-2026)

Inspirados en dos vídeos de referencia que pasó Javier. No se copia nada del creador (mascota, nombres, textos,
marca de agua, @, cierre de TikTok) ni se usa material de Rockstar fuera del oficial que ya se usaba.

| | arena (`fabrica/arena.py`) | cartel (`fabrica/cartel.py`) |
| --- | --- | --- |
| Variante del guion | `duelo` (datos.teorias) | `pistas` (datos.pistas) |
| Fondo | claro / arena / playa con neón, en pixel | oscuro con resplandor naranja, crema, naranja en el giro |
| Ritmo | cambio cada 1,5-3 s | secciones de 4-8 s con titular fijo; se mueve el panel |
| Subtítulos | palabra a palabra, 1-3 palabras, mono en píldora oscura, a ~62 % de altura | arriba, 2-5 palabras, *clave* en naranja |
| Narrador | Leo o Sofi en pixel art abajo a la izquierda (celebra al ganar) | pequeño abajo a la derecha; grande con remate en el gancho |
| Sonido | chiptune -24 dB, pop, tic, sello, golpe, fanfarria | electrónica suave -22 dB, whoosh, tecleo, ding, golpe; respiro de 0,5 s antes del resultado |
| Cierre | logo Punto de Control + «Síguenos», sin voz | logo, sin voz |

Escenas: el guion puede marcarlas con `"visual"`; si no, se deducen por orden.
- arena: cementerio → multiplica (×2→×100) → formato → ronda (item) … → ganador → cta.
- cartel: gancho → consecuencia → giro (número gigante) → pista (item; widget lista | linea | buscador) … → resultado → cta.

Ejemplos: `examples/guion_demo_duelo.json` y `examples/guion_demo_pistas.json`. Muestras: `output/muestras/muestra_{duelo,pistas}.mp4`.
Todo se dibuja en el Mac con Pillow y numpy, y la música y los efectos se sintetizan aquí: no hay derechos de terceros.
