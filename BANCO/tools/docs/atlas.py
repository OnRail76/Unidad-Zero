#!/usr/bin/env python3
"""Unidad Zero v1.0 - Atlas gráfico (PDF A4 apaisado): paletas, sprites, juegos de caracteres,
arte de los jefes y pantallas de las cuatro máquinas."""
import sys
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from PIL import Image as PImage

OUT = sys.argv[1]
COVER = sys.argv[2]
SH = 'build/docs/shots/'
IM = 'build/docs/img/'
W, H = landscape(A4)
RED = colors.HexColor('#D7261E'); YEL = colors.HexColor('#F4D21F'); INK = colors.HexColor('#16161C'); GREY = colors.HexColor('#5A5A66')
st = {'h1': ParagraphStyle('h1', fontName='Helvetica-BoldOblique', fontSize=20, leading=24, textColor=RED, spaceAfter=4),
      'h2': ParagraphStyle('h2', fontName='Helvetica-Bold', fontSize=11.5, leading=14, textColor=INK, spaceAfter=3, spaceBefore=6),
      'p': ParagraphStyle('p', fontName='Helvetica', fontSize=9.5, leading=13, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=4),
      'cap': ParagraphStyle('cap', fontName='Helvetica-Oblique', fontSize=8, leading=10, textColor=GREY, alignment=TA_CENTER),
      'big': ParagraphStyle('big', fontName='Helvetica-BoldOblique', fontSize=40, leading=46, textColor=RED, alignment=TA_CENTER),
      'sub': ParagraphStyle('sub', fontName='Helvetica-Bold', fontSize=14, leading=18, textColor=INK, alignment=TA_CENTER)}
P = lambda t, s='p': Paragraph(t, st[s])
TW = W - 24 * mm
N = [0]


def img(path, width=None, height=None, crop=None, resize=None):
    """Imagen escalada a lo ancho, o al alto, sin pasar de ninguno de los dos si se dan ambos."""
    im = PImage.open(path).convert('RGB')
    if crop: im = im.crop(crop)
    if resize: im = im.resize(resize, PImage.NEAREST)
    N[0] += 1
    if path.endswith('.jpg') and not crop and not resize:
        r = im.height / im.width
        if width is None: width = height / r
        elif height is not None and width * r > height: width = height / r
        return Image(path, width=width, height=width * r)
    tmp = 'build/docs/_a%d.png' % N[0]
    im.save(tmp)
    r = im.height / im.width
    if width is None:
        width = height / r
    elif height is not None and width * r > height:
        width = height / r
    return Image(tmp, width=width, height=width * r)


def shot(m, n, w):
    p = SH + f'{m}_{n}.png'
    if m == 'c64': return img(p, w, crop=(64, 70, 704, 470))
    if m == 'cpc': return img(p, w, resize=(512, 384))
    return img(p, w)


def grid(cells, cols, width, caps=None):
    rows = []
    for i in range(0, len(cells), cols):
        r = cells[i:i + cols]; r += [''] * (cols - len(r)); rows.append(r)
        if caps:
            c = [P(x, 'cap') for x in caps[i:i + cols]]; c += [''] * (cols - len(c)); rows.append(c)
    t = Table(rows, colWidths=[width / cols] * cols)
    t.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                           ('TOPPADDING', (0, 0), (-1, -1), 1), ('BOTTOMPADDING', (0, 0), (-1, -1), 1)]))
    return t


def deco(c, doc):
    c.saveState()
    c.setFillColor(INK); c.rect(0, H - 12 * mm, W, 12 * mm, fill=1, stroke=0)
    c.setFillColor(RED); c.rect(0, H - 13.2 * mm, W, 1.2 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont('Helvetica-BoldOblique', 12); c.drawString(12 * mm, H - 8 * mm, 'UNIDAD ZERO')
    c.setFillColor(YEL); c.setFont('Helvetica-Bold', 8.5); c.drawRightString(W - 12 * mm, H - 8 * mm, 'ATLAS GRÁFICO  ·  v1.0')
    c.setFillColor(GREY); c.setFont('Helvetica', 7.5); c.drawString(12 * mm, 7 * mm, '© 2026 Tony C. Ware')
    c.drawRightString(W - 12 * mm, 7 * mm, str(doc.page))
    c.restoreState()


S = [Spacer(1, 4 * mm), grid([img(COVER, height=118 * mm)], 1, TW), Spacer(1, 5 * mm), P('ATLAS GRÁFICO', 'big'),
     P('Paletas, sprites, caracteres, jefes y pantallas de MSX1, ZX Spectrum 48K, Amstrad CPC 6128 y Commodore 64', 'sub'),
     PageBreak(),
     P('FORMATO NEUTRO Y PALETAS', 'h1'),
     P('Todo el arte sale de un único formato neutro (<i>neutral/</i> del banco): sprites y escenarios descritos con colores '
       'semánticos (contorno, oscuro, medio, claro, acento, peligro, blanco) que cada máquina traduce a su paleta real. '
       'Los dos jefes son dibujos de 1 bit de Tony; cada versión les pone el color encima.')]
rows = []
PW = 150 * mm
for name, f, txt in (('MSX1 (TMS9918A, 15 colores)', 'pal_msx', 'Screen 2: dos colores por fila de 8 píxeles; sprites de un color.'),
                     ('ZX Spectrum 48K (8 colores, 2 brillos)', 'pal_zx', 'Una tinta por fila del área de juego según la fase; rojo para núcleos y ojo.'),
                     ('Amstrad CPC (27 colores)', 'pal_cpc', 'Modo 0: plumas 0-11 fijas (actores, textos) y 12-15 por fase o por zona del jefe.'),
                     ('Commodore 64 (16 colores)', 'pal_c64', 'Caracteres multicolor: fondo, $D022 y $D023 por fase y un color propio; sprites con $D025 gris, $D026 blanco y el color de la familia.')):
    rows.append([P('<b>%s</b>' % name), img(IM + f + '.png', PW, height=9 * mm), P(txt)])
t = Table(rows, colWidths=[52 * mm, PW + 4 * mm, TW - 56 * mm - PW])
t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LINEBELOW', (0, 0), (-1, -1), 0.3, colors.HexColor('#CCCCCC'))]))
S += [t, Spacer(1, 4), P('ARTE DE 1 BIT DE LOS JEFES', 'h2'),
      grid([img(IM + 'arte_core_112x56_1bit.png', 105 * mm), img(IM + 'arte_leon_112x112_1bit.png', height=60 * mm)], 2, TW,
           ['Núcleo de la Centinela (112×56)', 'Titanio Alfa (112×112)']), PageBreak()]
MACH = [('msx', 'MSX1', 'Sprites de 16×16 de un color (cuatro por línea, con rotación de prioridad). El robot y su llama son dos sprites.'),
        ('zx', 'ZX SPECTRUM 48K', 'Sprites por software con máscara, en la tinta de la fila; scroll fino por software.'),
        ('cpc', 'AMSTRAD CPC 6128', 'Sprites por software en modo 0 (píxel doble de ancho), con contorno oscuro; doble pantalla.'),
        ('c64', 'COMMODORE 64', 'Sprites multicolor por hardware (12×21 píxeles dobles), multiplexados en los sprites 2-7.')]
for m, name, txt in MACH:
    S += [P(name, 'h1'), P(txt),
          grid([shot(m, n, TW / 4 - 6) for n in ('title', 'ph1', 'ph2', 'ph3', 'ph4', 'ph5', 'boss1', 'boss5')], 4, TW,
               ['Título', 'Fase 1', 'Fase 2', 'Fase 3', 'Fase 4', 'Fase 5', 'Centinela Mk I', 'Titanio Alfa']),
          PageBreak(), P(name + ' · SPRITES', 'h1'),
          P('Unidad Zero (tres poses), las siete familias con sus dos fotogramas, la bala enemiga, las cápsulas P y S, el misil y la ráfaga, '
            'con los colores y la proporción de píxel de la máquina.'),
          grid([img(IM + 'spr_%s.png' % m, TW, height=125 * mm)], 1, TW)]
    if m == 'msx':
        S += [PageBreak(), P('MSX1 · TILES DE LAS FASES', 'h1'),
              grid([img(IM + 'msx_tiles_ph%d.png' % ph, TW / 3 - 10) for ph in range(1, 6)], 3, TW, ['Fase %d' % ph for ph in range(1, 6)])]
    if m == 'c64':
        S += [PageBreak(), P('COMMODORE 64 · CARACTERES', 'h1'),
              P('Comunes (estrellas, ráfagas y fuente, en alta resolución) y los de cada fase en multicolor, con sus colores.'),
              grid([img(IM + 'c64_tiles_common.png', TW / 3 - 10)] + [img(IM + 'c64_tiles_ph%d.png' % ph, TW / 3 - 10) for ph in range(1, 6)], 3, TW,
                   ['Comunes 0-63'] + ['Fase %d' % ph for ph in range(1, 6)]),
              PageBreak(), P('COMMODORE 64 · JEFES', 'h1'),
              P('El dibujo de 1 bit convertido a caracteres multicolor: la densidad del tramado se vuelve una rampa de tonos por zona. '
                'Los caracteres de cada zona (núcleo, compuertas, ojo, boca, emisores) cambian de color con el estado del jefe.'),
              grid([img(IM + 'c64_tiles_cen.png', TW / 2 - 10), img(IM + 'c64_tiles_tit.png', TW / 2 - 10, height=120 * mm)], 2, TW,
                   ['Centinela (librea del Mk I)', 'Titanio Alfa'])]
    S += [PageBreak()]
S = S[:-1]
doc = BaseDocTemplate(OUT, pagesize=(W, H), leftMargin=12 * mm, rightMargin=12 * mm, topMargin=18 * mm, bottomMargin=12 * mm,
                      title='Unidad Zero - Atlas gráfico', author='Tony C. Ware')
doc.addPageTemplates([PageTemplate('p', frames=[Frame(12 * mm, 12 * mm, TW, H - 30 * mm, id='f')], onPage=deco)])
doc.build(S)
print('ok', OUT)
