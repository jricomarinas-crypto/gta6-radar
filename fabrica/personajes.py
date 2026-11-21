"""Leo y Sofía: personajes 2D originales dibujados por código (sin recursos de terceros).

Cada fotograma se dibuja con: boca (0 cerrada · 1 entreabierta · 2 abierta · 3 «o»), ojos abiertos/cerrados, cejas
(neutra · sorpresa · duda), mirada (−1 izquierda … 1 derecha), pose (habla · escucha · señala · ríe) e inclinación
de cabeza. Se dibuja al doble de tamaño y se reduce para que los bordes salgan suaves.

Aire «GTA» (Vice City, años 80 y Florida) sin copiar a nadie: Leo lleva gorra con gafas de aviador encima, barba de
tres días, camisa abierta y cadena; Sofía, melena larga, gafas de sol en la cabeza, aros dorados y colgante.

Dos estilos para elegir:  «contorno» (trazo oscuro, tipo cómic)  ·  «plano» (sin contorno, sombras suaves).
"""
from __future__ import annotations

from functools import lru_cache

from PIL import Image, ImageDraw

ANCHO, ALTO = 360, 440          # tamaño final de cada personaje
K = 2                           # se dibuja al doble y se reduce
TINTA = (20, 16, 28, 255)
ORO = (246, 196, 64, 255)
CRISTAL = (32, 26, 48, 255)

PERSONAJES = {
    "leo": {"color": (25, 211, 218), "oscuro": (12, 120, 128), "piel": (233, 179, 138), "pelo": (52, 36, 30)},
    "sofia": {"color": (255, 61, 139), "oscuro": (160, 28, 84), "piel": (243, 198, 165), "pelo": (59, 34, 64)},
}


def _sombra(c, f=0.78):
    return tuple(int(v * f) for v in c[:3]) + (255,)


@lru_cache(maxsize=4096)
def dibujar(quien: str, estilo: str = "contorno", boca: int = 0, ojos: bool = True, cejas: str = "neutra",
            mirada: float = 0.0, pose: str = "escucha", inclinacion: float = 0.0) -> Image.Image:
    p = PERSONAJES[quien]
    W, H = ANCHO * K, ALTO * K
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = 12 if estilo == "contorno" else 0
    out = TINTA if lw else None
    cx, cy, r = W // 2, 340, 210

    def elipse(box, fill, ancho=lw):
        d.ellipse(box, fill=fill, outline=out if ancho else None, width=ancho)

    # --- cuerpo (sudadera con capucha del color del personaje)
    cuerpo = (cx - 250, 600, cx + 250, H + 120)
    d.rounded_rectangle(cuerpo, 150, fill=p["color"] + (255,), outline=out, width=lw)
    if estilo == "plano":
        d.rounded_rectangle((cx - 250, 760, cx + 250, H + 120), 150, fill=_sombra(p["color"], 0.86))
    if quien == "leo":   # camisa abierta: camiseta blanca en el escote, solapas oscuras y cadena dorada
        d.polygon([(cx - 95, 604), (cx, 770), (cx + 95, 604)], fill=(245, 245, 240, 255), outline=out, width=lw)
        for sx in (-1, 1):
            d.polygon([(cx + sx * 95, 604), (cx + sx * 10, 780), (cx + sx * 150, 640)], fill=p["oscuro"] + (255,),
                      outline=out, width=lw)
        for k in range(5):  # flores de la camisa
            fx, fy = cx + (-200, -150, 160, 205, -60)[k], (700, 830, 720, 840, 860)[k]
            d.ellipse((fx - 18, fy - 18, fx + 18, fy + 18), fill=(255, 255, 255, 170))
        d.arc((cx - 80, 560, cx + 80, 720), 25, 155, fill=ORO, width=12)
    else:                # top con escote redondo y colgante
        d.chord((cx - 110, 540, cx + 110, 700), 0, 180, fill=p["piel"] + (255,), outline=out, width=lw)
        d.arc((cx - 80, 560, cx + 80, 690), 20, 160, fill=ORO, width=7)
        d.polygon([(cx, 690), (cx - 16, 716), (cx, 742), (cx + 16, 716)], fill=ORO, outline=out, width=max(lw // 2, 0))
    # brazo para señalar o gesticular
    if pose == "senala":
        brazo = [(cx + 170, 700), (cx + 270, 570), (cx + 290, 480)]
        d.line(brazo, fill=TINTA if lw else _sombra(p["color"]), width=70 + (lw * 2 if lw else 0), joint="curve")
        d.line(brazo, fill=p["color"] + (255,), width=70, joint="curve")
        d.rounded_rectangle((cx + 276, 350, cx + 320, 450), 20, fill=p["piel"] + (255,), outline=out, width=lw)
        elipse((cx + 245, 415, cx + 345, 510), p["piel"] + (255,))
    elif pose == "habla":
        brazo = [(cx - 170, 720), (cx - 250, 620), (cx - 230, 560)]
        d.line(brazo, fill=TINTA if lw else _sombra(p["color"]), width=70 + (lw * 2 if lw else 0), joint="curve")
        d.line(brazo, fill=p["color"] + (255,), width=70, joint="curve")
        elipse((cx - 280, 500, cx - 190, 590), p["piel"] + (255,))

    # --- cabeza (en capa aparte para poder inclinarla)
    cab = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c = ImageDraw.Draw(cab)

    def e2(box, fill, ancho=lw):
        c.ellipse(box, fill=fill, outline=out if ancho else None, width=ancho)

    if quien == "sofia":  # melena larga por detrás, hasta los hombros
        c.rounded_rectangle((cx - r - 34, cy - 120, cx + r + 34, cy + r + 110), 120, fill=p["pelo"] + (255,),
                            outline=out, width=lw)
    e2((cx - r, cy - r, cx + r, cy + r), p["piel"] + (255,))
    if estilo == "plano":
        c.chord((cx - r, cy - r, cx + r, cy + r), 35, 145, fill=_sombra(p["piel"], 0.95))  # sombra suave bajo la barbilla
    # pelo / gorra
    if quien == "leo":
        # gorra: la copa termina en la frente (y = cy − 95) y la visera sale hacia delante desde ahí
        c.chord((cx - r - 6, cy - r - 40, cx + r + 6, cy - 150 + r), 180, 360, fill=p["color"] + (255,), outline=out, width=lw)
        c.rounded_rectangle((cx - 30, cy - 112, cx + r + 95, cy - 80), 16, fill=p["oscuro"] + (255,), outline=out, width=lw)
        e2((cx - 22, cy - r - 36, cx + 22, cy - r + 8), p["oscuro"] + (255,))
    else:
        c.chord((cx - r - 8, cy - r - 12, cx + r + 8, cy + r * 0.3), 180, 360, fill=p["pelo"] + (255,), outline=out, width=lw)
        c.pieslice((cx - r - 8, cy - r + 10, cx + 10, cy + 40), 180, 270, fill=p["pelo"] + (255,))
        e2((cx - 160, cy + 40, cx - 100, cy + 90), (255, 140, 160, 120), 0)   # coloretes
        e2((cx + 100, cy + 40, cx + 160, cy + 90), (255, 140, 160, 120), 0)
    if quien == "leo":
        # barba de tres días
        barba = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(barba).chord((cx - r + 18, cy - 10, cx + r - 18, cy + r - 2), 15, 165, fill=(110, 70, 50, 60))
        cara = Image.new("L", (W, H), 0)
        ImageDraw.Draw(cara).ellipse((cx - r + 8, cy - r + 8, cx + r - 8, cy + r - 8), fill=255)
        cab.alpha_composite(Image.composite(barba, Image.new("RGBA", (W, H), (0, 0, 0, 0)), cara))
        # gafas de aviador apoyadas en la gorra
        for sx in (-1, 1):
            c.rounded_rectangle((cx + sx * 70 - 52, cy - 200, cx + sx * 70 + 52, cy - 140), 26, fill=CRISTAL,
                                outline=ORO, width=7)
            c.line((cx + sx * 70 - 30, cy - 188, cx + sx * 70 - 6, cy - 168), fill=(255, 255, 255, 160), width=6)
        c.line((cx - 18, cy - 178, cx + 18, cy - 178), fill=ORO, width=7)
    else:
        # gafas de sol en la cabeza y aros dorados
        for sx in (-1, 1):
            c.ellipse((cx + sx * 75 - 56, cy - 232, cx + sx * 75 + 56, cy - 172), fill=(120, 60, 110, 255), outline=p["color"] + (255,), width=8)
        c.line((cx - 20, cy - 205, cx + 20, cy - 205), fill=p["color"] + (255,), width=8)
        for sx in (-1, 1):
            c.ellipse((cx + sx * (r - 6) - 30, cy + 70, cx + sx * (r - 6) + 30, cy + 140), outline=ORO, width=9)
    # ojos
    ex, ey = 78, cy + 10
    ojo_r = (34, 40) if estilo == "contorno" else (40, 48)
    for sx in (-1, 1):
        ox = cx + sx * ex
        if ojos and pose != "rie":
            e2((ox - ojo_r[0], ey - ojo_r[1], ox + ojo_r[0], ey + ojo_r[1]), (255, 255, 255, 255), 6 if lw else 0)
            px = ox + int(mirada * 14)
            c.ellipse((px - 17, ey - 15, px + 17, ey + 19), fill=TINTA)
            c.ellipse((px - 4, ey - 8, px + 6, ey + 2), fill=(255, 255, 255, 255))
        else:  # cerrados (parpadeo) o felices al reír
            if pose == "rie":
                c.arc((ox - 34, ey - 20, ox + 34, ey + 34), 200, 340, fill=TINTA, width=10)
            else:
                c.line((ox - 32, ey + 6, ox + 32, ey + 6), fill=TINTA, width=10)
        # cejas
        alto = {"neutra": 0, "sorpresa": -26, "duda": -26 if sx == 1 else 0}.get(cejas, 0)
        ang = 8 if cejas == "duda" and sx == -1 else 0
        c.line((ox - 36, ey - 66 + alto + ang * sx, ox + 36, ey - 66 + alto - ang * sx), fill=TINTA, width=12)
    # boca
    mx, my = cx, cy + 118
    oscuro_boca = (60, 18, 34, 255)
    if pose == "rie":
        boca = max(boca, 2)
    if boca == 0:
        c.arc((mx - 46, my - 34, mx + 46, my + 18), 20, 160, fill=(200, 40, 90, 255) if quien == "sofia" else TINTA,
              width=12 if quien == "sofia" else 10)
    elif boca == 1:
        c.ellipse((mx - 34, my - 12, mx + 34, my + 16), fill=oscuro_boca, outline=TINTA, width=6)
    elif boca == 2:
        c.chord((mx - 50, my - 36, mx + 50, my + 44), 0, 180, fill=oscuro_boca, outline=TINTA, width=8)
        c.chord((mx - 26, my + 6, mx + 26, my + 40), 180, 360, fill=(240, 110, 130, 255))
    else:
        c.ellipse((mx - 22, my - 22, mx + 22, my + 26), fill=oscuro_boca, outline=TINTA, width=6)
    if inclinacion:
        cab = cab.rotate(inclinacion, resample=Image.BICUBIC, center=(cx, cy + r))
    img.alpha_composite(cab)
    return img.resize((ANCHO, ALTO), Image.LANCZOS)
