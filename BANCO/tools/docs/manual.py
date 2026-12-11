#!/usr/bin/env python3
"""Unidad Zero v1.0 - instrucciones ilustradas (PDF A4). Primera página: la carátula completa."""
import sys, os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle,
                                PageBreak, NextPageTemplate, KeepTogether)
from PIL import Image as PImage

COVER = sys.argv[1]
OUT = sys.argv[2]
SH = 'build/docs/shots/'
IM = 'build/docs/img/'
W, H = A4
RED = colors.HexColor('#D7261E')
YEL = colors.HexColor('#F4D21F')
INK = colors.HexColor('#16161C')
GREY = colors.HexColor('#5A5A66')

st = {
    'h1': ParagraphStyle('h1', fontName='Helvetica-BoldOblique', fontSize=22, leading=26, textColor=RED, spaceAfter=6, spaceBefore=4),
    'h2': ParagraphStyle('h2', fontName='Helvetica-Bold', fontSize=13, leading=16, textColor=INK, spaceAfter=4, spaceBefore=8),
    'p': ParagraphStyle('p', fontName='Helvetica', fontSize=10.5, leading=14.5, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=6),
    'pc': ParagraphStyle('pc', fontName='Helvetica', fontSize=10.5, leading=14.5, textColor=INK, alignment=TA_CENTER, spaceAfter=6),
    'cap': ParagraphStyle('cap', fontName='Helvetica-Oblique', fontSize=8.5, leading=11, textColor=GREY, alignment=TA_CENTER),
    'cell': ParagraphStyle('cell', fontName='Helvetica', fontSize=9.5, leading=12.5, textColor=INK),
    'cellb': ParagraphStyle('cellb', fontName='Helvetica-Bold', fontSize=9.5, leading=12.5, textColor=INK),
    'big': ParagraphStyle('big', fontName='Helvetica-BoldOblique', fontSize=30, leading=34, textColor=RED, alignment=TA_CENTER),
}


def P(t, s='p'):
    return Paragraph(t, st[s])


def img(path, width, crop=None, resize=None):
    im = PImage.open(path).convert('RGB')
    if crop: im = im.crop(crop)
    if resize: im = im.resize(resize, PImage.NEAREST)
    tmp = 'build/docs/_' + os.path.basename(path).replace('.png', '') + ('_c' if crop else '') + '.png'
    im.save(tmp)
    h = width * im.height / im.width
    return Image(tmp, width=width, height=h)


def shot(m, name, width):
    """Captura de cada máquina con la proporción de su pantalla."""
    p = SH + f'{m}_{name}.png'
    if m == 'c64':
        return img(p, width, crop=(64, 70, 704, 470))
    if m == 'cpc':
        return img(p, width, resize=(512, 384))
    return img(p, width)


def cover(c, doc):
    c.setFillColor(colors.black)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    im = PImage.open(COVER)
    r = min(W / im.width, H / im.height)
    w, h = im.width * r, im.height * r
    c.drawImage(COVER, (W - w) / 2, (H - h) / 2, w, h)


def body(c, doc):
    c.saveState()
    c.setFillColor(INK)
    c.rect(0, H - 14 * mm, W, 14 * mm, fill=1, stroke=0)
    c.setFillColor(RED)
    c.rect(0, H - 15.5 * mm, W, 1.5 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont('Helvetica-BoldOblique', 13)
    c.drawString(15 * mm, H - 9.5 * mm, 'UNIDAD ZERO')
    c.setFillColor(YEL)
    c.setFont('Helvetica-Bold', 9)
    c.drawRightString(W - 15 * mm, H - 9.3 * mm, 'INSTRUCCIONES  ·  v1.0')
    c.setFillColor(GREY)
    c.setFont('Helvetica', 8)
    c.drawString(15 * mm, 9 * mm, '© 2026 Tony C. Ware')
    c.drawRightString(W - 15 * mm, 9 * mm, str(doc.page))
    c.restoreState()


def table(rows, widths, head=True, bold_first=False):
    data = [[P(x, 'cellb' if (head and i == 0) or (bold_first and j == 0) else 'cell') if isinstance(x, str) else x
             for j, x in enumerate(r)] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths)
    s = [('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#BBBBC4')),
         ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]
    if head:
        s += [('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ECECF2'))]
    t.setStyle(TableStyle(s))
    return t


def grid(cells, cols, width, pad=4):
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    for r in rows:
        while len(r) < cols: r.append('')
    t = Table(rows, colWidths=[width / cols] * cols)
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                           ('LEFTPADDING', (0, 0), (-1, -1), pad), ('RIGHTPADDING', (0, 0), (-1, -1), pad)]))
    return t


def fig(flow, caption):
    return [flow, P(caption, 'cap')]


TW = W - 30 * mm
story = [NextPageTemplate('body'), PageBreak()]

# ---------------------------------------------------------------- la misión
story += [P('LA ÚLTIMA MISIÓN', 'h1'),
          P('Titanio Alfa, un león de guerra cibernético, se ha hecho con el Nexo V y con el trono de Sov XII. '
            'Sov XII paga una recompensa a quien lo derribe. Solo uno acepta el encargo: <b>Unidad Zero</b>, '
            'robot cazarrecompensas, con su propulsor a la espalda y dos cañones que disparan hacia delante y hacia atrás.'),
          P('Cinco fases separan a Unidad Zero del trono: la ciudad en ruinas, las flores carnívoras, el interior '
            'del volcán, el pasillo del Nexo y la sala del trono. Al final de las cuatro primeras espera una Centinela, '
            'la nave núcleo de Sov XII tomada por Titanio, cada vez mejor armada (Mk I a Mk IV). En la quinta, el propio Titanio Alfa.'),
          Spacer(1, 4)]
story += fig(grid([shot('c64', 'title', TW / 2 - 8), shot('c64', 'ph1', TW / 2 - 8)], 2, TW), 'Commodore 64: título y fase 1.')
story += [Spacer(1, 6), P('CONTENIDO', 'h2'),
          table([['', ''],
                 ['Cargar el juego', 'MSX1, ZX Spectrum 48K, Amstrad CPC 6128 y Commodore 64'],
                 ['Controles', 'mover, disparar a la derecha y a la izquierda, pausa'],
                 ['El marcador', 'puntos, récord, vidas, arma, fase, escudo y misil'],
                 ['Armas y cápsulas', 'P, S, los tres niveles del arma y el misil'],
                 ['Enemigos', 'siete familias, quién dispara y cuánto vale cada una'],
                 ['Las cinco fases', 'y sus peligros'],
                 ['Los jefes', 'cómo se derriba a una Centinela y a Titanio Alfa'],
                 ['Las cuatro versiones', 'y su música'],
                 ['Créditos', '']], [45 * mm, TW - 45 * mm], head=False, bold_first=True),
          PageBreak()]

# ---------------------------------------------------------------- cargar
story += [P('CARGAR EL JUEGO', 'h1'),
          table([['Máquina', 'Fichero', 'Cómo se carga'],
                 ['MSX1 (16 KB de RAM o más)', 'UNIDADZERO.ROM', 'Cartucho de 32 KB: en un cartucho flash o en un emulador (openMSX, blueMSX) como ROM sin mapper. Arranca solo al encender.'],
                 ['ZX Spectrum 48K', 'UNIDADZERO.TAP', 'LOAD "" y ENTER (en el 128K, desde el modo 48 BASIC o con el cargador). Arranca solo.'],
                 ['Amstrad CPC 6128', 'UNIDADZERO_CPC.dsk', 'RUN"UZ" y ENTER. Necesita los 128 KB del 6128. También hay una instantánea .sna para emuladores.'],
                 ['Commodore 64 (PAL)', 'UNIDADZERO_C64.d64', 'LOAD"*",8 y RUN. Un solo fichero de 44 KB. También como .prg suelto.']],
                [36 * mm, 38 * mm, TW - 74 * mm]),
          Spacer(1, 8),
          P('Al cargar aparece el título con el récord en rojo. Izquierda o derecha cambian la dificultad '
            '(<b>Normal</b> o <b>Experto</b>) y el disparo empieza la partida.'),
          Spacer(1, 4)]
story += fig(grid([shot('msx', 'title', TW / 4 - 6), shot('zx', 'title', TW / 4 - 6), shot('cpc', 'title', TW / 4 - 6),
                   img(SH + 'c64_title.png', TW / 4 - 6, crop=(64, 0, 704, 544))], 4, TW, 3),
             'El título en MSX1, ZX Spectrum, Amstrad CPC y Commodore 64.')
story += [PageBreak()]

# ---------------------------------------------------------------- controles
story += [P('CONTROLES', 'h1'),
          P('Unidad Zero mira al último lado que se pulsa, pero eso no cambia hacia dónde salen los tiros: '
            '<b>cada botón dispara siempre hacia su lado</b>. Con los dos a la vez, las ráfagas se alternan.'),
          table([['', 'Mover', 'Disparo a la derecha', 'Disparo a la izquierda', 'Pausa'],
                 ['MSX1', 'cursores o joystick', 'ESPACIO o botón 1', 'M o botón 2', 'ESC'],
                 ['ZX Spectrum', 'Q A O P o Kempston', 'ESPACIO o fuego', 'M', 'H'],
                 ['Amstrad CPC', 'Q A O P, cursores o joystick', 'ESPACIO o botón 1', 'M o botón 2', 'H o ESC'],
                 ['Commodore 64', 'joystick (puerto 2) o Q A O P', 'botón o ESPACIO', 'segundo botón o M', 'H']],
                [27 * mm, 42 * mm, 36 * mm, 36 * mm, TW - 141 * mm], bold_first=True),
          Spacer(1, 10), P('EL MARCADOR', 'h2'),
          P('Arriba, los puntos (<b>1UP</b>) y el récord (<b>HI</b>). Abajo, las <b>VIDAS</b> que quedan, el nivel del '
            '<b>ARMA</b> (1 a 3) y la <b>FASE</b>. Una <b>S</b> al lado quiere decir que el escudo está puesto, y una <b>M</b> que '
            'el misil está listo.')]
story += fig(shot('cpc', 'ph2', TW * 0.62), 'Amstrad CPC, fase 2: el marcador arriba y abajo, el área de juego en medio.')
story += [Spacer(1, 6), P('VIDAS Y DIFICULTAD', 'h2'),
          P('Se empieza con 3 vidas y se gana una más a los <b>20.000</b> y a los <b>60.000</b> puntos (hasta 5). Tras perder '
            'una vida, Unidad Zero reaparece parpadeando unos instantes en los que nada le hace daño, y las balas enemigas '
            'desaparecen. En <b>Experto</b> los jefes aguantan más y atacan más a menudo.'),
          PageBreak()]

# ---------------------------------------------------------------- armas
story += [P('ARMAS Y CÁPSULAS', 'h1'),
          P('Algunos enemigos llevan una cápsula: al derribarlos queda flotando y hay que recogerla. Salen en este orden: '
            '<b>P, S, P, P, P</b>.'),
          table([['', 'Cápsula', 'Qué hace'],
                 [img(IM + 'x_capP.png', 14 * mm), '<b>P</b> (potencia)', 'Sube el arma un nivel. Con el arma al máximo, la siguiente P da el misil.'],
                 [img(IM + 'x_capS.png', 14 * mm), '<b>S</b> (escudo)', 'Aguanta un impacto: el golpe se lleva el escudo y no la vida.']],
                [20 * mm, 32 * mm, TW - 52 * mm]),
          Spacer(1, 8),
          table([['Arma', 'Ráfaga'],
                 ['1', 'Un trazo fino.'],
                 ['2', 'Dos trazos finos, uno encima del otro.'],
                 ['3', 'Dos trazos gruesos: hacen el doble de daño.'],
                 ['Misil (M)', 'Sale con cada ráfaga, hacia delante o hacia atrás según el botón, uno a la vez. Cae en diagonal, '
                               'recorre el suelo y los tejados, sube escalones y revienta contra las paredes o al tocar un enemigo '
                               '(2 de daño). Ideal para las torretas de suelo.']],
                [26 * mm, TW - 26 * mm], bold_first=True),
          Spacer(1, 6),
          P('Al perder una vida, el arma baja un nivel (nunca de 1) y, si deja de estar al máximo, se pierde el misil.'),
          P('Los disparos de Unidad Zero atraviesan el chorro de los géiseres del volcán, pero no las paredes.')]
story += [PageBreak()]

# ---------------------------------------------------------------- enemigos
story += [P('ENEMIGOS', 'h1'),
          P('Siete familias pueblan el Nexo V. Las que disparan apuntan a Unidad Zero cuando están en la zona central de la pantalla.')]
fam_rows = [['', 'Familia', 'Dónde', 'Puntos', 'Ataque']]
FAM = [('bat', 'Murciélago', 'fases 1 y 5', '100', 'Vuela en arco. No dispara.'),
       ('wasp', 'Avispa', 'fases 2 y 3', '100', 'Zigzaguea y dispara.'),
       ('wolf', 'Lobo', 'fases 1 y 4', '250', 'Cruza la pantalla en línea recta. No dispara.'),
       ('scorpion', 'Escorpión', 'fases 1, 3, 4 y 5', '250', 'En el suelo; dispara.'),
       ('serpent', 'Serpiente', 'fases 2 y 3', '250', 'Ondula y dispara.'),
       ('lion', 'León menor', 'fases 4 y 5', '500', 'Ruge y lanza un abanico de 3 balas.'),
       ('flower', 'Flor-torreta', 'fase 2', '500', 'Clavada en el suelo; se abre y dispara.')]
for k, n, d, pts, a in FAM:
    fam_rows.append([img(IM + f'fam_{k}.png', 16 * mm), f'<b>{n}</b>', d, pts, a])
story += [table(fam_rows, [22 * mm, 30 * mm, 32 * mm, 16 * mm, TW - 100 * mm]), Spacer(1, 8),
          P('Destruir una compuerta de una Centinela vale 200 puntos. Las balas enemigas no se pueden destruir: hay que esquivarlas.')]
story += fig(img(IM + 'spr_c64.png', TW * 0.85), 'Los sprites en Commodore 64: Unidad Zero, las siete familias con sus dos fotogramas, '
             'la bala enemiga, las cápsulas, el misil y la ráfaga.')
story += [PageBreak()]

# ---------------------------------------------------------------- fases
story += [P('LAS CINCO FASES', 'h1')]
PH = [('1', 'CIUDAD EN RUINAS', 'Rascacielos derruidos bajo un techo de vigas. Murciélagos en el aire, lobos y escorpiones abajo.', 'c64'),
      ('2', 'FLORES CARNÍVORAS', 'Lianas que cuelgan y flores-torreta clavadas en el suelo. Avispas y serpientes.', 'cpc'),
      ('3', 'INTERIOR DE VOLCÁN', 'Estalactitas, rocas y géiseres que avisan antes de soltar el chorro: el chorro activo mata.', 'msx'),
      ('4', 'PASILLO DEL NEXO', 'Un corredor estrecho de pared a pared. Lobos, leones menores y escorpiones.', 'zx'),
      ('5', 'TRONO DE SOV XII', 'Calaveras y columnas. Leones, murciélagos y escorpiones hasta la sala de Titanio Alfa.', 'c64')]
rows = []
for n, name, txt, m in PH:
    rows.append([shot(m, 'ph' + n, 58 * mm), [P(f'<b>FASE {n} · {name}</b>', 'h2'), P(txt),
                                             P({'c64': '(Commodore 64)', 'cpc': '(Amstrad CPC)', 'msx': '(MSX1)', 'zx': '(ZX Spectrum)'}[m], 'cap')]])
t = Table(rows, colWidths=[64 * mm, TW - 64 * mm])
t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('BOTTOMPADDING', (0, 0), (-1, -1), 2), ('TOPPADDING', (0, 0), (-1, -1), 2)]))
story += [t, PageBreak()]

# ---------------------------------------------------------------- jefes
story += [P('LOS JEFES', 'h1'),
          P('Al final de cada fase el scroll se para en una sala negra con dos líneas, arriba y abajo. El jefe espera pegado al borde derecho.'),
          P('CENTINELA Mk I · II · III · IV', 'h2'),
          P('La nave núcleo sube y baja para alinear su canal con Unidad Zero y dispara lanzas desde arriba y desde abajo. '
            'Dentro del canal hay <b>compuertas</b> (2, 3, 4 y 4 según el Mk) que se destruyen a tiros, una detrás de otra, '
            'empezando por la de fuera. Sin compuertas queda el <b>núcleo</b>: solo recibe daño cuando está abierto (rojo vivo). '
            'El casco absorbe los disparos. Destella en blanco con cada impacto. Cada Mk lleva su librea: '
            'amarilla, púrpura, verde y cian.')]
story += fig(grid([shot('c64', 'boss1', TW / 2 - 8), shot('zx', 'boss1', TW / 2 - 8)], 2, TW), 'Centinela Mk I en Commodore 64 y en ZX Spectrum.')
story += [P('TITANIO ALFA', 'h2'),
          P('El león de guerra ocupa la pared derecha del trono. Su <b>ojo</b> se abre y se cierra: solo abierto recibe daño. '
            'Cuando <b>ruge</b>, la boca se pone roja, y después suelta una <b>llamarada</b> amarilla y un abanico de balas. Dos '
            '<b>emisores</b>, arriba y abajo de la melena, disparan por su cuenta hasta que se destruyen (el de abajo solo se '
            'alcanza por la fila más baja). Cuanto más herido, más deprisa abre el ojo.')]
story += fig(grid([shot('c64', 'boss5', TW / 3 - 8), shot('cpc', 'boss5', TW / 3 - 8), shot('msx', 'boss5', TW / 3 - 8)], 3, TW),
             'Titanio Alfa en Commodore 64, Amstrad CPC y MSX1.')
story += [PageBreak()]

# ---------------------------------------------------------------- versiones
story += [P('LAS CUATRO VERSIONES', 'h1'),
          P('Las cuatro comparten el mismo juego: las mismas fases columna a columna, las mismas oleadas y los mismos jefes. '
            'Cambia cómo lo muestra y lo hace sonar cada máquina.'),
          table([['', 'Pantalla', 'Sonido'],
                 ['MSX1', 'Screen 2, sprites por hardware, scroll de 8 en 8 píxeles.', 'BSO PSG de Tony (fases, fase 5, jefes y jingles).'],
                 ['ZX Spectrum 48K', 'Atributos por fila, sprites por software, scroll fino.', 'Beeper: jingles y efectos troceados.'],
                 ['Amstrad CPC 6128', 'Modo 0 a 16 colores, doble pantalla sin parpadeo, scroll por hardware. Jefes coloreados.', 'La BSO del MSX en el PSG del CPC.'],
                 ['Commodore 64', 'Caracteres multicolor, scroll pixel a pixel, sprites por hardware multiplexados. Jefes coloreados.', 'BSO SID original de Tony: un tema por fase, jefe y jingles; efectos en la tercera voz.']],
                [30 * mm, 80 * mm, TW - 110 * mm], bold_first=True),
          Spacer(1, 8)]
story += fig(grid([shot('msx', 'ph3', TW / 2 - 8), shot('zx', 'ph3', TW / 2 - 8), shot('cpc', 'ph3', TW / 2 - 8), shot('c64', 'ph3', TW / 2 - 8)], 2, TW),
             'La fase 3 en MSX1, ZX Spectrum, Amstrad CPC y Commodore 64.')
story += [PageBreak()]

# ---------------------------------------------------------------- música y créditos
story += [P('MÚSICA DEL COMMODORE 64', 'h1'),
          table([['Momento', 'Tema'],
                 ['Título', 'Unidad Zero - Title'], ['Fase 1', 'Star Interceptor'], ['Fase 2', 'Nebula Frontier'],
                 ['Fase 3', 'Orbital Siege'], ['Fase 4', 'Machine Uprising'], ['Fase 5', 'Final Assault'],
                 ['Jefes', 'Boss - Red Alert'], ['Fase superada', 'Stage Clear'], ['Game over', 'Game Over'],
                 ['Victoria', 'Final Victory']], [45 * mm, TW - 45 * mm], bold_first=True),
          Spacer(1, 16), P('CRÉDITOS', 'h1'),
          P('<b>Unidad Zero</b>, v1.0', 'pc'),
          P('Diseño, gráficos y música: <b>Tony C. Ware</b>', 'pc'),
          P('MSX1 · ZX Spectrum 48K · Amstrad CPC 6128 · Commodore 64', 'pc'),
          Spacer(1, 10), P('© 2026 TONY C. WARE', 'big')]

doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=22 * mm, bottomMargin=16 * mm,
                      title='Unidad Zero - Instrucciones', author='Tony C. Ware', subject='Unidad Zero v1.0')
fr = Frame(15 * mm, 16 * mm, TW, H - 38 * mm, id='f')
doc.addPageTemplates([PageTemplate('cover', frames=[Frame(0, 0, W, H, id='c')], onPage=cover),
                      PageTemplate('body', frames=[fr], onPage=body)])
doc.build([Spacer(1, 1)] + story)
print('ok', OUT)
