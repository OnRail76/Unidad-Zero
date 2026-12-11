"""Rejillas semánticas de los actores.
Leyenda: . transparente  o contorno/sombra  m metal medio  l metal claro  w blanco/dientes
         a acento de familia  g ojo/visor (rojo; hueco en MSX/ZX)
H = 16x16 (MSX1, ZX)  ·  W = 12x16 en píxel ancho (CPC Mode 0, C64 multicolor)
"""


def mirror_halves(rows):
    return [r + r[::-1] for r in rows]


def pad(rows, w=16, h=16):
    rows = [r.ljust(w, '.')[:w] for r in rows]
    while len(rows) < h:
        rows.append('.' * w)
    return rows[:h]


def with_rows(base, changes):
    out = list(base)
    for i, r in changes.items():
        out[i] = r
    return out


H = {}
W = {}

PRIO = {'g': 7, 'w': 6, 'a': 5, 'l': 4, 'm': 3, 'o': 2, '.': 0}


def to_wide(rows):
    """16 columnas -> 12 de píxel ancho: cada grupo de 4 conserva bordes y funde el centro."""
    out = []
    for r in rows:
        n = []
        for k in range(0, len(r), 4):
            c = r[k:k + 4]
            mid = max(c[1], c[2], key=lambda ch: PRIO[ch])
            n += [c[0], mid, c[3]]
        out.append(''.join(n))
    return out


def serpent(phase, wide=False):
    """Serpiente procedural: cabeza fija y cuerpo grueso en onda con anillos."""
    import math
    rows = [list('.' * 16) for _ in range(16)]
    head = ["..lll", ".lllll", "lglllm", "lllllm", "wwlllm", ".llll"]
    for j, r in enumerate(head):
        for i, ch in enumerate(r):
            if ch != '.':
                rows[5 + j][i] = ch
    for x in range(5, 16):
        yc = 8 + 2.6 * math.sin((x - 5) / 10.0 * 2 * math.pi + phase)
        for y in range(int(round(yc - 1)), int(round(yc + 1)) + 1):
            if 0 <= y < 16:
                rows[y][x] = 'a' if (x % 3 == 0) else 'm'
    rows = [''.join(r) for r in rows]
    return to_wide(rows) if wide else rows


# ---------------------------------------------------------------- Unidad Zero (mira a la derecha)
ROBOT_BODY = [
    "................",
    ".....llllll.....",
    "....llllllll....",
    "....lllggggg....",
    "....llllllll....",
    "..mm..mllll.....",
    ".mmmm.mmlllmmmm.",
    ".mmmm.mmlllllllw",
    "..mm..mmlllmmmm.",
    "......mmllll....",
    "......mmmmmm....",
    ".....mmm..mmm...",
    "....mmm....mmm..",
    "...lll......lll.",
]
H['robot_body'] = pad(ROBOT_BODY)
# llama del propulsor: 3 fotogramas (larga, media, corta con chispas); 8x8, sale hacia abajo y atrás
# desde la tobera de la mochila. Origen de la llama = (x-4, y+9) del robot.
H['flame1'] = pad(["...aaaa.", "..aaaaa.", ".aaaaa..", "aaaaa...", "aaaa....", ".aa.....", "a.......", "........"], 8, 8)
H['flame2'] = pad(["...aaaa.", "..aaaa..", ".aaaa...", ".aa.....", "a.......", "........", "........", "........"], 8, 8)
H['flame3'] = pad(["...aaa..", "..aaa...", "..a.....", ".a..a...", "a.......", "........", "........", "........"], 8, 8)
FLAME_DX, FLAME_DY = -4, 9


def robot_with_flame(fl):
    """Cuerpo fijo (las piernas no se mueven) + llama dentro del sprite (CPC, C64, ZX)."""
    rows = [list(r) for r in H['robot_body']]
    f = H[fl]
    for y in range(8):
        for x in range(8):
            X, Y = x + FLAME_DX, y + FLAME_DY
            if f[y][x] != '.' and 0 <= X < 16 and 0 <= Y < 16 and rows[Y][X] == '.':
                rows[Y][X] = 'a'
    return [''.join(r) for r in rows]


H['robot_a'] = robot_with_flame('flame1')
H['robot_b'] = robot_with_flame('flame3')
H['robot_c'] = robot_with_flame('flame2')

# ---------------------------------------------------------------- Murciélago (simétrico)
H['bat_a'] = pad(mirror_halves([
    "........", "........", "........",
    "a.......",
    "aa....l.",
    "aaa..lll",
    "aaaaalgl",
    "aaaaalll",
    ".a.aalll",
    "....a.ll",
    "......l.",
]))
H['bat_b'] = pad(mirror_halves([
    "........",
    "a.......",
    ".a......",
    ".aa.....",
    "..aa..l.",
    "..aaalll",
    "...aalgl",
    "....alll",
    ".....lll",
    "......ll",
    "......l.",
]))

# ---------------------------------------------------------------- Avispa (mira a la izquierda)
H['wasp_a'] = pad([
    "................", "................",
    "......lll.lll...",
    ".....lllllllll..",
    "......lll.lll...",
    ".mmm..mmmmmmm...",
    "mmgmmmaaoaaoaam.",
    "mmmmmmaaoaaoaamw",
    ".mmm..aaoaaoaam.",
    "..m.m..mmmmm....",
    ".......m.m.m....",
])
H['wasp_b'] = with_rows(H['wasp_a'], {2: "................", 3: "........llll....",
                                      4: ".......llllll..."})

# ---------------------------------------------------------------- Lobo
H['wolf_a'] = pad([
    "................", "................", "................",
    "..l.l...........",
    ".llll..aaaaaa.mm",
    "lglllmmmmmmmmmm.",
    "lllllmmmmmmmmmm.",
    "wwollmmmmmmmmm..",
    "..lllmmmmmmmm...",
    "...mm..mmm.mm...",
    "..mm....mm..mm..",
    ".mm......m...mm.",
])
H['wolf_b'] = with_rows(H['wolf_a'], {9: "...mm.mmm..mm...", 10: "....mmm...mm....",
                                      11: "....mm....mm...."})

# ---------------------------------------------------------------- Escorpión
H['scorpion_a'] = pad([
    "................",
    ".........llll...",
    "........ll..ll..",
    ".......aa....ll.",
    ".......a.....ll.",
    ".............ll.",
    "............ll..",
    "aaa.......lll...",
    "...ammmmmmmmm...",
    "aaa.mgmmmmmmm...",
    "....mmmmmmmm....",
    "...m.m.m.m.m....",
    "..m.m.m.m.m.....",
])
H['scorpion_b'] = with_rows(H['scorpion_a'], {7: ".aa.......lll...", 8: "a..ammmmmmmmm...",
                                              9: ".aa.mgmmmmmmm...", 11: "....m.m.m.m.m...",
                                              12: "...m.m.m.m.m...."})

# ---------------------------------------------------------------- Serpiente
H['serpent_a'] = serpent(0.0)
H['serpent_b'] = serpent(3.14159)

# ---------------------------------------------------------------- León menor
H['lion_a'] = pad([
    "................",
    "................",
    "..aaaa..........",
    ".aaaaaa.........",
    "aalllaaammmmmm.l",
    "lglllaammmmmmmll",
    "llllaammmmmmmm..",
    "wwolaammmmmmmm..",
    "llllaa.mmmmmmm..",
    ".aaaa..mm..mm...",
    "......mm....mm..",
    ".....mm......mm.",
])
H['lion_b'] = with_rows(H['lion_a'], {9: ".aaaa..mm.mm....", 10: "......mmmmm.....",
                                      11: ".....mm...mm...."})

# ---------------------------------------------------------------- Flor-torreta (A reposo, B aviso de mordida)
H['flower_a'] = pad(mirror_halves([
    "......aa",
    "....aaoa",
    "...aaaaa",
    "..aaoall",
    ".aoallll",
    ".aalllgg",
    ".aalllgg",
    ".aaallll",
    "..aoaall",
    "...aaoaa",
    "....aaaa",
    ".......m",
    "..ll...m",
    "...lll.m",
    "....llmm",
    "......mm",
]))
H['flower_b'] = pad(mirror_halves([
    ".a......",
    "aaa...aa",
    "aaaa.aaa",
    ".aa.wwww",
    "..awoooo",
    ".aawoogg",
    ".aawoogg",
    "..awoooo",
    ".aa.wwww",
    "aaaa.aaa",
    "aaa...aa",
    ".a.....m",
    "..ll...m",
    "...lll.m",
    "....llmm",
    "......mm",
]))

for _k in list(H):
    W[_k] = to_wide(H[_k])
for _k in ('flame1', 'flame2', 'flame3'):
    W[_k] = to_wide(H[_k])
W['serpent_a'] = serpent(0.0, True)
W['serpent_b'] = serpent(3.14159, True)

# ---------------------------------------------------------------- Proyectiles y cápsulas (8x8 H, 4x8 W)
H['shot1'] = pad(["........", "........", "........", "wwwwwww.", "........", "........", "........", "........"], 8, 8)
H['shot2'] = pad(["........", "wwwwwww.", "........", "........", "........", "wwwwwww.", "........", "........"], 8, 8)
H['shot3'] = pad(["aaaaaaa.", "wwwwwwww", "aaaaaaa.", "........", "aaaaaaa.", "wwwwwwww", "aaaaaaa.", "........"], 8, 8)
H['ebullet'] = pad(["........", "..ww....", ".wwww...", ".wwww...", "..ww....", "........", "........", "........"], 8, 8)
for k in ('P', 'S'):
    pass
W['shot1'] = pad(["....", "....", "....", "www.", "....", "....", "....", "...."], 4, 8)
W['shot2'] = pad(["....", "www.", "....", "....", "....", "www.", "....", "...."], 4, 8)
W['shot3'] = pad(["aaa.", "wwww", "aaa.", "....", "aaa.", "wwww", "aaa.", "...."], 4, 8)
W['ebullet'] = pad(["....", ".w..", "www.", "www.", ".w..", "....", "....", "...."], 4, 8)


LET = {'P': ["ooo", "o.o", "ooo", "o..", "o.."], 'S': ["ooo", "o..", "ooo", "..o", "ooo"]}
for _L, _g in LET.items():
    _h = [".aaaaaa."] + ["aa" + r.replace('.', 'a') + "aaa" for r in _g] + ["aaaaaaaa", ".aaaaaa."]
    _w = [".aaaa."] + ["a" + r.replace('.', 'a') + "aa" for r in _g] + ["aaaaaa", ".aaaa."]
    H['cap' + _L] = _h
    W['cap' + _L] = _w

# misil (arma al máximo): plano (recorre superficies) y en diagonal (cayendo)
H['misF'] = pad(["........", "........", "aa......", "aawwww..", "aawwwwww", "aawwww..", "........", "........"], 8, 8)
H['misD'] = pad(["aa......", "aaw.....", "..ww....", "...ww...", "....www.", ".....ww.", "......w.", "........"], 8, 8)
W['misF'] = pad(["......", "......", "a.....", "awwww.", "awwwww", "awwww.", "......", "......"], 6, 8)
W['misD'] = pad(["a.....", "aw....", ".ww...", "..ww..", "...ww.", "....w.", "......", "......"], 6, 8)

ACTORS = ['robot', 'bat', 'wasp', 'wolf', 'scorpion', 'serpent', 'lion', 'flower']
NAMES = {'robot': 'Unidad Zero', 'bat': 'Murciélago', 'wasp': 'Avispa', 'wolf': 'Lobo',
         'scorpion': 'Escorpión', 'serpent': 'Serpiente', 'lion': 'León menor', 'flower': 'Flor-torreta'}

if __name__ == '__main__':
    for d, wd in ((H, 16), (W, 12)):
        for k, rows in d.items():
            exp = 8 if k.startswith(('shot', 'eb', 'cap', 'mis', 'flame')) else 16
            expw = (8 if d is H else (6 if k.startswith(('cap', 'mis', 'flame')) else 4)) if k.startswith(('shot', 'eb', 'cap', 'mis', 'flame')) else wd
            assert len(rows) == exp, (k, len(rows))
            for r in rows:
                assert len(r) == expw, (k, r, len(r))
                assert set(r) <= set('.omlwag'), (k, r)
    print('ok', len(H), len(W))
