"""Tema oscuro de la documentación, en armonía con el Scripture Timeline.

Los documentos llegan exportados de Google Docs con colores pensados para una
hoja blanca: texto negro o gris, enlaces azules, celdas y resaltados claros.
Este módulo no quita ese formato: lo traduce a un fondo oscuro.

- Texto neutro (negro, grises): pasa a los tonos de tinta del timeline. Lo que
  era más oscuro queda más claro; los grises tenues siguen siendo más tenues.
- Texto de color (enlaces, títulos, rojos, verdes…): conserva su tono y solo se
  aclara hasta tener contraste AA (4.5:1) contra el fondo.
- Fondos blancos: desaparecen. Fondos claros (celdas, resaltados): se vuelven
  un tinte oscuro del mismo tono, sobre el que el texto claro se lee.
- Fondos oscuros que ya traía el documento: se quedan; su texto claro también.
- Bordes de tablas: líneas tenues del mismo estilo que el timeline.

Solo se tocan los atributos style y los bloques <style>; el texto y los scripts
no se modifican.
"""

from __future__ import annotations

import colorsys
import re

# Colores del tema oscuro del timeline (scripture-timeline/src/styles/tokens.css).
FONDO = (0x10, 0x12, 0x16)
FONDO_ALTO = "#191d24"
FONDO_BAJO = "#0a0b0e"
TINTA = (0xEC, 0xE5, 0xD8)
TINTA_2 = (0xB9, 0xB0, 0x9F)
TINTA_3 = (0x85, 0x7D, 0x6F)
ACENTO = "#d4ae5c"

CONTRASTE_MIN = 4.5
# Cuánto del color original queda en un fondo claro al oscurecerlo.
MEZCLA_TINTE = 0.13
# El fondo de celda más claro posible (blanco mezclado): referencia de contraste.
FONDO_TINTE_MAX = tuple(f + (255 - f) * MEZCLA_TINTE for f in FONDO)

MARCA = "ud-tema-oscuro"

CSS = f"""<style class="{MARCA}">
html {{
  color-scheme: dark;
  min-height: 100%;
  background-color: #101216;
  background-image: radial-gradient(120% 95% at 50% 42%, {FONDO_ALTO} 0%, #101216 52%, {FONDO_BAJO} 100%);
  background-attachment: fixed;
}}
body {{ background: transparent !important; color: #ece5d8; padding-top: 64px !important; }}
/* Ancho del documento. Google Docs exporta cada documento con el ancho de una
   hoja de papel en el style del body, por eso se veían angostos y pegados a
   la izquierda. El !important es necesario para ganarle a ese style en línea.
   No quitar ni corregir en los HTML: se regeneran desde Drive.
   El calc conserva 8 px de margen por lado en pantallas chicas, porque algunos
   documentos no traen margen propio. */
body {{
  box-sizing: border-box;
  max-width: min(1200px, calc(100% - 16px)) !important;
  margin-left: auto !important;
  margin-right: auto !important;
}}
body::after {{
  content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 1; opacity: .055;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 .5 0 0 0 0 .45 0 0 0 0 .38 0 0 0 1 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
}}
::selection {{ background: rgba(212, 174, 92, .35); color: #fff; }}
hr {{ border-color: rgba(236, 229, 216, .18); }}
/* Ícono «↗ Docs» de las ligas dobles de los índices. inline-block evita que
   herede el subrayado de la liga de al lado. */
a.ud-docs {{
  display: inline-block; margin-left: .4em; padding: .05em .5em; vertical-align: .08em;
  border: 1px solid rgba(236, 229, 216, .18); border-radius: 999px;
  font: 600 .68em/1.4 "Segoe UI", system-ui, sans-serif; letter-spacing: .02em;
  color: #a2998a !important; text-decoration: none !important; white-space: nowrap;
}}
a.ud-docs:hover, a.ud-docs:focus-visible {{ color: {ACENTO} !important; border-color: {ACENTO}; }}
.ud-nav-vault nav-vault {{
  --nv-fondo: rgba(22, 25, 31, .74);
  --nv-fondo-menu: #181b21;
  --nv-fondo-hover: rgba(236, 229, 216, .08);
  --nv-borde: rgba(236, 229, 216, .11);
  --nv-texto: #b9b09f;
  --nv-tenue: #857d6f;
  --nv-acento: {ACENTO};
  --nv-acento-suave: rgba(212, 174, 92, .16);
  --nv-radio: 999px;
  --nv-desenfoque: blur(16px) saturate(1.25);
}}
</style>"""

RE_HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
RE_DECL = re.compile(
    r"(?<![\w-])(color|background-color|background|border(?:-(?:top|right|bottom|left))?-color)"
    r"(\s*:\s*)([^;\"}]*)",
    re.I,
)
RE_STYLE_ATTR = re.compile(r'(\sstyle=")([^"]*)(")', re.I)
RE_STYLE_BLOCK = re.compile(r"(<style[^>]*>)(.*?)(</style>)", re.I | re.S)


def _rgb(hexa: str) -> tuple[int, int, int]:
    if len(hexa) == 3:
        hexa = "".join(c * 2 for c in hexa)
    return int(hexa[0:2], 16), int(hexa[2:4], 16), int(hexa[4:6], 16)


def _hex(rgb) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(c))) for c in rgb)


def _luminancia(rgb) -> float:
    def canal(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (canal(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b) -> float:
    la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _mezcla(a, b, t: float):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _aclarar(rgb, referencia):
    """Sube la luz (mismo tono y saturación) hasta el contraste mínimo."""
    h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
    nuevo = rgb
    while contraste(nuevo, referencia) < CONTRASTE_MIN and l < 0.97:
        l = min(0.97, l + 0.02)
        nuevo = tuple(c * 255 for c in colorsys.hls_to_rgb(h, l, s))
    return nuevo


def color_texto(hexa: str) -> str:
    rgb = _rgb(hexa)
    _, l, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
    if s < 0.12 or l < 0.06:
        if l >= 0.85:
            return "#" + hexa  # ya era texto claro (iba sobre un fondo oscuro)
        t = l / 0.85
        if t <= 0.47:
            nuevo = _mezcla(TINTA, TINTA_2, t / 0.47)
        else:
            nuevo = _mezcla(TINTA_2, TINTA_3, (t - 0.47) / 0.53)
    else:
        nuevo = rgb  # con color: conserva el tono
    # Se mide contra el fondo de celda más claro, no contra el de la página, para
    # que el texto se lea también dentro de tablas y resaltados.
    return _hex(_aclarar(nuevo, FONDO_TINTE_MAX))


def color_fondo(hexa: str) -> str:
    rgb = _rgb(hexa)
    if min(rgb) >= 250:
        return "transparent"
    h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
    if l > 0.7:
        # Fondo claro (celda, resaltado): tinte oscuro del mismo tono.
        return _hex(_mezcla(FONDO, rgb, MEZCLA_TINTE))
    if l > 0.3:
        # Fondo intermedio: se oscurece para que el texto claro se lea.
        return _hex(tuple(c * 255 for c in colorsys.hls_to_rgb(h, 0.22, s)))
    return _hex(rgb)


def color_borde(hexa: str) -> str:
    _, l, _ = colorsys.rgb_to_hls(*(c / 255 for c in _rgb(hexa)))
    return "#57524a" if l < 0.3 else "#3a3833"


def _traducir_declaraciones(css: str) -> str:
    def decl(m: re.Match) -> str:
        prop, sep, valor = m.group(1), m.group(2), m.group(3)
        p = prop.lower()
        if p == "color":
            f = color_texto
        elif p.startswith("background"):
            f = color_fondo
        else:
            f = color_borde
        return prop + sep + RE_HEX.sub(lambda h: f(h.group(1)), valor)

    return RE_DECL.sub(decl, css)


def aplicar(documento: str) -> str:
    """Devuelve el documento con el tema oscuro. Idempotente."""
    if MARCA in documento:
        return documento
    documento = RE_STYLE_BLOCK.sub(
        lambda m: m.group(1) + _traducir_declaraciones(m.group(2)) + m.group(3), documento
    )
    documento = RE_STYLE_ATTR.sub(
        lambda m: m.group(1) + _traducir_declaraciones(m.group(2)) + m.group(3), documento
    )
    # La hoja del tema va al final del <head> para ganar a las del export.
    i = documento.lower().find("</head>")
    if i == -1:
        return CSS + documento
    return documento[:i] + CSS + documento[i:]
