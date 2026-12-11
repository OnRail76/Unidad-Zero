"""Render nativo y validación de restricciones para CPC, C64, MSX1 y ZX Spectrum."""
import numpy as np
from PIL import Image
import palettes as P
import sprites as S
from art import CODES, C

PLAT = {
    'cpc': dict(name='Amstrad CPC 64K', wide=True, W=160, H=200, bottom=32),
    'c64': dict(name='Commodore 64', wide=True, W=160, H=200, bottom=32),
    'msx': dict(name='MSX1', wide=False, W=256, H=192, bottom=24),
    'zx': dict(name='ZX Spectrum 48K', wide=False, W=256, H=192, bottom=24),
}
TOP = 24          # banda superior del HUD
PF_H = 144        # alto del área de juego en todas las máquinas

SPECIAL_FAM = {   # familias de efectos: (CPC hw, C64 indiv, MSX)
    'shot': (24, 7, 11), 'ebullet': (26, 1, 15), 'missile': (24, 7, 11), 'capP': (15, 8, 9), 'capS': (11, 14, 5),
}

# ------------------------------------------------------------------ fuente 3x5 del HUD
FONT = {
    '0': "111101101101111", '1': "010110010010111", '2': "111001111100111", '3': "111001011001111",
    '4': "101101111001001", '5': "111100111001111", '6': "111100111101111", '7': "111001010010010",
    '8': "111101111101111", '9': "111101111001111", 'A': "010101111101101", 'B': "110101110101110",
    'C': "011100100100011", 'D': "110101101101110", 'E': "111100110100111", 'F': "111100110100100",
    'G': "011100101101011", 'H': "101101111101101", 'I': "111010010010111", 'J': "001001001101010",
    'K': "101101110101101", 'L': "100100100100111", 'M': "101111111101101", 'N': "110101101101101",
    'O': "010101101101010", 'P': "111101111100100", 'Q': "010101101110011", 'R': "110101110101101",
    'S': "011100010001110", 'T': "111010010010010", 'U': "101101101101111", 'V': "101101101101010",
    'W': "101101111111101", 'X': "101101010101101", 'Y': "101101010010010", 'Z': "111001010100111",
    ' ': "000000000000000", '-': "000000111000000", ':': "000010000010000", '.': "000000000000010",
    '>': "100010001010100", '#': "111111111111111", '+': "000010111010000",
}


def text_mask(txt):
    """Devuelve una máscara (5 x 4*len) con el texto en la fuente 3x5."""
    m = np.zeros((5, 4 * len(txt)), bool)
    for i, ch in enumerate(txt.upper()):
        g = FONT.get(ch, FONT[' '])
        for k, b in enumerate(g):
            if b == '1':
                m[k // 3, i * 4 + k % 3] = True
    return m


# ------------------------------------------------------------------ utilidades de color
def rgb_of(plat, col):
    if plat == 'cpc':
        return P.CPC_HW[col][1]
    if plat == 'c64':
        return P.C64[col][1]
    if plat == 'msx':
        return P.MSX[col][1]
    return P.zx_rgb(col)


def fam_cols(fam):
    if fam in P.FAMILY:
        f = P.FAMILY[fam]
        return f[0], f[1], f[2]
    return SPECIAL_FAM[fam]


def grid_for(plat, key):
    return (S.W if PLAT[plat]['wide'] else S.H)[key]


# ------------------------------------------------------------------ sprites
def ring(g):
    """Anillo exterior (8-vecinos) alrededor de la forma, dentro de la rejilla."""
    h, w = len(g), len(g[0])
    out = set()
    for y in range(h):
        for x in range(w):
            if g[y][x] != '.':
                continue
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if (dx or dy) and 0 <= yy < h and 0 <= xx < w and g[yy][xx] != '.':
                        if abs(dx) + abs(dy) == 1 or PLAT_RING8:
                            out.add((x, y))
    return out


PLAT_RING8 = False


def sprite_pixels(plat, key, fam):
    """Lista de (x, y, color) del sprite; en ZX (x, y, 'ink'/'mask')."""
    g = grid_for(plat, key)
    cpc, c64, msx = fam_cols(fam)
    actor = key.endswith(('_a', '_b'))
    rg = ring(g) if actor else set()
    out = []
    for (x, y) in rg:
        if plat == 'cpc':
            out.append((x, y, 1))
        elif plat == 'zx':
            out.append((x, y, 'mask'))
    for y, row in enumerate(g):
        for x, ch in enumerate(row):
            if ch == '.':
                continue
            if plat == 'cpc':
                col = {'o': 1, 'm': 13, 'l': 23, 'w': 26, 'g': 6, 'a': cpc}[ch]
                out.append((x, y, col))
            elif plat == 'c64':
                col = {'o': P.C64_SPR_MC1 if key.startswith('cap') else P.C64_SPR_MC0, 'm': P.C64_SPR_MC0, 'l': P.C64_SPR_MC1,
                       'w': P.C64_SPR_MC1, 'g': c64, 'a': c64}[ch]
                out.append((x, y, col))
            elif plat == 'msx':
                if ch in 'mlwa':
                    out.append((x, y, msx))
            else:
                out.append((x, y, 'ink' if ch in 'mlwa' else 'mask'))
    return out


def sprite_image(plat, key, fam, scale=8, bg=(10, 12, 20), zx_ink=7):
    """Imagen ampliada del sprite con la proporción de píxel correcta (ancho 2:1 en CPC/C64)."""
    g = grid_for(plat, key)
    h, w = len(g), len(g[0])
    sx = scale * (2 if PLAT[plat]['wide'] else 1)
    im = Image.new('RGB', (w * sx, h * scale), bg)
    px = Image.new('RGB', (w, h), bg)
    for x, y, col in sprite_pixels(plat, key, fam):
        if plat == 'zx':
            px.putpixel((x, y), P.zx_rgb(zx_ink) if col == 'ink' else (0, 0, 0))
        else:
            px.putpixel((x, y), rgb_of(plat, col))
    return px.resize((w * sx, h * scale), Image.NEAREST)


def validate_sprite(plat, key, fam):
    """Comprueba las reglas de hardware de un sprite individual."""
    g = grid_for(plat, key)
    pix = sprite_pixels(plat, key, fam)
    cols = sorted(set(c for _, _, c in pix))
    h, w = len(g), len(g[0])
    if plat == 'c64':
        _, indiv, _ = fam_cols(fam)
        ok = set(cols) <= {P.C64_SPR_MC0, P.C64_SPR_MC1, indiv} and w <= 12 and h <= 21
        return ok, f"{len(cols)} colores ({', '.join(P.C64[c][0] for c in cols)}); {w}x{h} ≤ 12x21"
    if plat == 'msx':
        ok = len(cols) <= 1 and w <= 16 and h <= 16
        return ok, f"1 color ({P.MSX[cols[0]][0]}); patrón {w}x{h}"
    if plat == 'zx':
        return w <= 16 and h <= 16, f"1 bit + máscara; {w}x{h}"
    ok = all(c in P.CPC_FIXED_PENS for c in cols)
    return ok, f"{len(cols)} plumas fijas; {w}x{h} Mode 0"


def sprite_bytes(plat, key):
    """Bytes por fotograma según el formato de cada máquina."""
    g = grid_for(plat, key)
    h, w = len(g), len(g[0])
    if plat == 'cpc':      # Mode 0: 2 px/byte, 2 alineaciones, máscara por tabla (pluma 0)
        return (w // 2 + 1) * h * 2
    if plat == 'c64':
        return 64
    if plat == 'msx':
        return 32 if w > 8 else 8
    shifts = 4 if key.startswith('robot') else 2   # ZX: jugador 4 desplazamientos, enemigos 2
    return ((w + 7) // 8 + 1) * h * 2 * shifts


# ------------------------------------------------------------------ escena
class Scene:
    def __init__(self, plat, phase):
        self.plat, self.phase = plat, phase
        p = PLAT[plat]
        self.W, self.H = p['W'], p['H']
        self.bg = np.zeros((PF_H, self.W), np.uint8)      # semántico (escenario)
        self.boss = np.zeros((PF_H, self.W), np.uint8)    # semántico (jefe, 0 = vacío)
        self.sprites = []                                  # (key, fam, x, y) en píxeles nativos del área de juego
        self.shots = []                                    # (key, x, y)
        self.hud_top = ''
        self.hud_bot = ''
        self.report = {}

    # coordenadas lógicas (256x144) -> nativas
    def X(self, lx):
        return int(round(lx * self.W / 256.0))

    def set_bg(self, arr):
        self.bg = arr.copy()

    def put_boss(self, arr, lx, ly):
        x0, y0 = self.X(lx), int(ly)
        h, w = arr.shape
        if self.plat in ('c64', 'msx', 'zx'):
            x0 -= x0 % (4 if self.plat == 'c64' else 8)
            y0 -= y0 % 8
        region = self.boss[y0:y0 + h, x0:x0 + w]
        a = arr[:region.shape[0], :region.shape[1]]
        mask = a != 0
        region[mask] = a[mask]
        # el cielo bajo el jefe queda tapado
        self.bg[y0:y0 + h, x0:x0 + w][mask] = 0

    def add_sprite(self, key, fam, lx, ly):
        self.sprites.append((key, fam, self.X(lx), int(ly)))

    def add_shot(self, key, lx, ly):
        x = self.X(lx)
        if self.plat in ('c64', 'msx', 'zx'):   # disparos del jugador alineados a celda
            x -= x % (4 if self.plat == 'c64' else 8)
        self.shots.append((key, x, int(ly)))

    # ------------------------------------------------------------------
    def render(self):
        return getattr(self, '_render_' + self.plat)()

    def _merge_semantic(self):
        """Escenario + jefe + disparos del jugador en una capa semántica (lo que va en tiles/bitmap)."""
        sem = self.bg.copy()
        bossmask = self.boss != 0
        sem[bossmask] = self.boss[bossmask]
        src = np.zeros_like(sem)               # 0 escenario, 1 jefe, 2 disparo
        src[bossmask] = 1
        wide = PLAT[self.plat]['wide']
        for key, x, y in self.shots:
            g = (S.W if wide else S.H)[key]
            for j, row in enumerate(g):
                for i, ch in enumerate(row):
                    if ch != '.' and 0 <= y + j < PF_H and 0 <= x + i < self.W:
                        sem[y + j, x + i] = C[ch]
                        src[y + j, x + i] = 2
        return sem, src

    def _hud(self, img, colmap):
        """Dibuja el HUD con la fuente 3x5 (cada punto = 1 píxel ancho / 2 píxeles estrechos)."""
        xs = 1 if PLAT[self.plat]['wide'] else 2
        for txt, y0, col in ((self.hud_top, 9, colmap['top']), (self.hud_bot, TOP + PF_H + 9, colmap['bot'])):
            m = text_mask(txt)
            for (j, i) in zip(*np.nonzero(m)):
                for k in range(xs):
                    x = 4 * xs + i * xs + k
                    if x < self.W:
                        img[y0 + j, x] = col

    # ---------------------------------------------------------------- CPC
    def _render_cpc(self):
        ph = P.CPC_PHASE_PENS[self.phase]
        sem, src = self._merge_semantic()
        bgmap = {'.': 0, 's': 13, 'k': ph[0], 'o': 1, 'm': ph[1], 'l': ph[2], 'w': 26, 'a': ph[3], 'h': 15, 'g': 6}
        bossmap = {'.': 0, 's': 13, 'k': 0, 'o': 1, 'm': 13, 'l': 23, 'w': 26, 'a': 15 if self.phase == 5 else ph[3], 'h': 24 if self.phase == 5 else 15, 'g': 6}
        shotmap = {'w': 26, 'a': 24}
        img = np.zeros((self.H, self.W), np.int16)
        pf = np.zeros((PF_H, self.W), np.int16)
        for y in range(PF_H):
            for x in range(self.W):
                ch = CODES[sem[y, x]]
                pf[y, x] = (bgmap, bossmap, shotmap)[src[y, x]].get(ch, 0)
        for key, fam, x, y in self.sprites:
            for i, j, col in sprite_pixels('cpc', key, fam):
                if 0 <= y + j < PF_H and 0 <= x + i < self.W:
                    pf[y + j, x + i] = col
        img[TOP:TOP + PF_H] = pf
        self._hud(img, {'top': 26, 'bot': 24})
        used = sorted(set(np.unique(img).tolist()))
        allowed = set(P.CPC_FIXED_PENS) | set(ph)
        self.report = {
            'Colores en pantalla': f"{len(used)} de 16 plumas",
            'Paleta': 'OK' if len(used) <= 16 and set(used) <= allowed else 'FALLA',
            'Plumas fijas / de fase': f"{len(P.CPC_FIXED_PENS)} fijas + {len(ph)} de fase",
        }
        self.ok = len(used) <= 16 and set(used) <= allowed
        return self._to_rgb(img)

    # ---------------------------------------------------------------- C64
    def _render_c64(self):
        d022, d023, lcl, lacc, lhaz = P.C64_PHASE[self.phase]
        sem, src = self._merge_semantic()
        pf = np.zeros((PF_H, self.W), np.int16)
        prio = {'g': 6, 'h': 5, 'a': 4, 'w': 3, 'l': 2}
        bad = 0
        for cy in range(0, PF_H, 8):
            for cx in range(0, self.W, 4):
                cell = sem[cy:cy + 8, cx:cx + 4]
                cs = src[cy:cy + 8, cx:cx + 4]
                want = {}
                for (j, i), v in np.ndenumerate(cell):
                    ch = CODES[v]
                    if ch in prio:
                        if cs[j, i] == 2:
                            col = 7 if ch == 'a' else 1
                        elif cs[j, i] == 1:
                            col = {'l': 1, 'w': 1, 'a': lacc, 'h': lhaz, 'g': 2}[ch]
                        else:
                            col = {'l': lcl, 'w': 1, 'a': lacc, 'h': lhaz, 'g': 2}[ch]
                        want[col] = want.get(col, 0) + prio[ch] * 10 + 1
                local = max(want, key=want.get) if want else lcl
                for (j, i), v in np.ndenumerate(cell):
                    ch = CODES[v]
                    if ch == '.':
                        c = P.C64_CHR_BG
                    elif ch in 'sko':
                        c = d022
                    elif ch == 'm':
                        c = d023
                    else:
                        if cs[j, i] == 2:
                            col = 7 if ch == 'a' else 1
                        elif cs[j, i] == 1:
                            col = {'l': 1, 'w': 1, 'a': lacc, 'h': lhaz, 'g': 2}[ch]
                        else:
                            col = {'l': lcl, 'w': 1, 'a': lacc, 'h': lhaz, 'g': 2}[ch]
                        c = local if col == local else d023
                    pf[cy + j, cx + i] = c
                colors = set(np.unique(pf[cy:cy + 8, cx:cx + 4]).tolist())
                if not colors <= {P.C64_CHR_BG, d022, d023, local} or local > 7:
                    bad += 1
        for key, fam, x, y in self.sprites:
            for i, j, col in sprite_pixels('c64', key, fam):
                if 0 <= y + j < PF_H and 0 <= x + i < self.W:
                    pf[y + j, x + i] = col
        img = np.zeros((self.H, self.W), np.int16)
        img[TOP:TOP + PF_H] = pf
        self._hud(img, {'top': 1, 'bot': 7})
        nspr = len(self.sprites)
        self.report = {
            'Celdas 4x8 fuera de norma': f"{bad} de {PF_H // 8 * self.W // 4}",
            'Sprites hardware en escena': f"{nspr} de 8",
            'Colores por celda': f"fondo + $D022 {P.C64[d022][0]} + $D023 {P.C64[d023][0]} + 1 local (0-7)",
        }
        self.ok = bad == 0 and nspr <= 8
        return self._to_rgb(img)

    # ---------------------------------------------------------------- MSX1
    def _render_msx(self):
        dk, md, lt, acc, haz = P.MSX_PHASE[self.phase]
        sem, src = self._merge_semantic()
        bgmap = {'.': 1, 's': 14, 'k': dk, 'o': 1, 'm': md, 'l': lt, 'w': 15, 'a': acc, 'h': haz, 'g': 8}
        bossmap = {'.': 1, 's': 14, 'k': 1, 'o': 1, 'm': 14, 'l': 15, 'w': 15, 'a': acc, 'h': haz, 'g': 8}
        shotmap = {'w': 11, 'a': 10}
        weight = {'.': 1, 's': 1, 'k': 1, 'o': 1, 'm': 2, 'l': 3, 'w': 3, 'a': 4, 'h': 5, 'g': 6}
        pf = np.zeros((PF_H, self.W), np.int16)
        fixed = 0
        for y in range(PF_H):
            for x0 in range(0, self.W, 8):
                seg = []
                score = {}
                for x in range(x0, x0 + 8):
                    ch = CODES[sem[y, x]]
                    col = (bgmap, bossmap, shotmap)[src[y, x]].get(ch, 1)
                    seg.append(col)
                    score[col] = score.get(col, 0) + weight[ch]
                if len(score) > 2:
                    fixed += 1
                    keep = sorted(score, key=score.get, reverse=True)[:2]
                    def near(c):
                        r = np.array(rgb_of('msx', c))
                        return min(keep, key=lambda k: np.sum((np.array(rgb_of('msx', k)) - r) ** 2))
                    seg = [c if c in keep else near(c) for c in seg]
                pf[y, x0:x0 + 8] = seg
        bgonly = pf.copy()
        line = np.zeros(PF_H, int)
        for key, fam, x, y in self.sprites:
            line[max(0, y):min(PF_H, y + 16)] += 1
            for i, j, col in sprite_pixels('msx', key, fam):
                if 0 <= y + j < PF_H and 0 <= x + i < self.W:
                    pf[y + j, x + i] = col
        bad = 0
        for y in range(PF_H):
            for x0 in range(0, self.W, 8):
                if len(set(bgonly[y, x0:x0 + 8].tolist())) > 2:
                    bad += 1
        img = np.ones((self.H, self.W), np.int16)
        img[TOP:TOP + PF_H] = pf
        self._hud(img, {'top': 15, 'bot': 11})
        self.report = {
            'Filas 8x1 de Screen 2 fuera de norma': f"{bad}",
            'Filas corregidas por el conversor': f"{fixed}",
            'Sprites en la peor línea': f"{line.max()} de 4",
            'Sprites en escena': f"{len(self.sprites)} de 32",
        }
        self.ok = bad == 0 and line.max() <= 4
        return self._to_rgb(img)

    # ---------------------------------------------------------------- ZX Spectrum
    def _render_zx(self):
        ink = P.ZX_PHASE_INK[self.phase]
        sem, src = self._merge_semantic()
        bits = np.zeros((PF_H, self.W), bool)
        for (y, x), v in np.ndenumerate(sem):
            ch = CODES[v]
            if ch in 'lwhgs':
                bits[y, x] = True
            elif ch == 'a':
                bits[y, x] = x % 2 == 0
            elif ch == 'm':
                bits[y, x] = (x + y) % 2 == 0
            elif ch == 'k':
                bits[y, x] = (x % 4 == 0) and (y % 4 == 0)
        attr = np.full((PF_H // 8, self.W // 8), ink, np.int16)
        for cy in range(PF_H // 8):
            for cx in range(self.W // 8):
                blk = sem[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8]
                if np.any(blk == C['g']):
                    attr[cy, cx] = P.ZX_ACCENT_INK
                    bits[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8] = np.isin(blk, [C['g'], C['w']])
        clash = 0
        for key, fam, x, y in self.sprites:
            touched = set()
            for i, j, kind in sprite_pixels('zx', key, fam):
                if 0 <= y + j < PF_H and 0 <= x + i < self.W:
                    bits[y + j, x + i] = kind == 'ink'
                    touched.add(((y + j) // 8, (x + i) // 8))
            if fam != 'ebullet' and any(attr[c] != ink for c in touched):
                clash += 1
        img = np.zeros((self.H, self.W), np.int16)
        pf = np.zeros((PF_H, self.W), np.int16)
        for cy in range(PF_H // 8):
            for cx in range(self.W // 8):
                blk = bits[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8]
                pf[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8] = np.where(blk, attr[cy, cx], 0)
        img[TOP:TOP + PF_H] = pf
        self._hud(img, {'top': 7, 'bot': 6})
        self.report = {
            'Colores por celda 8x8': '2 (tinta + papel negro)',
            'Tinta de la fase': f"{P.ZX[ink][0]} brillante",
            'Sprites sobre celdas de otro color': f"{clash}",
        }
        self.ok = True
        return self._to_rgb(img)

    def _to_rgb(self, img):
        lut = {}
        out = np.zeros(img.shape + (3,), np.uint8)
        for c in np.unique(img):
            lut[c] = rgb_of(self.plat, int(c))
            out[img == c] = lut[c]
        return Image.fromarray(out, 'RGB')


def display(img, plat, yscale=3):
    """Amplía con píxel 2:1 en CPC/C64 y cuadrado en MSX/ZX."""
    xs = yscale * (2 if PLAT[plat]['wide'] else 1)
    return img.resize((img.width * xs, img.height * yscale), Image.NEAREST)
