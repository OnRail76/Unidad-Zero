"""Paletas reales de las cuatro máquinas y asignaciones semánticas de Unidad Zero."""

# ---------------- Amstrad CPC: 27 colores hardware (firmware 0-26) ----------------
CPC_HW = {
    0: ("Negro", (0, 0, 0)), 1: ("Azul", (0, 0, 128)), 2: ("Azul vivo", (0, 0, 255)),
    3: ("Rojo", (128, 0, 0)), 4: ("Magenta", (128, 0, 128)), 5: ("Malva", (128, 0, 255)),
    6: ("Rojo vivo", (255, 0, 0)), 7: ("Púrpura", (255, 0, 128)), 8: ("Magenta vivo", (255, 0, 255)),
    9: ("Verde", (0, 128, 0)), 10: ("Cian", (0, 128, 128)), 11: ("Azul cielo", (0, 128, 255)),
    12: ("Amarillo", (128, 128, 0)), 13: ("Blanco", (128, 128, 128)), 14: ("Azul pastel", (128, 128, 255)),
    15: ("Naranja", (255, 128, 0)), 16: ("Rosa", (255, 128, 128)), 17: ("Magenta pastel", (255, 128, 255)),
    18: ("Verde vivo", (0, 255, 0)), 19: ("Verde mar", (0, 255, 128)), 20: ("Cian vivo", (0, 255, 255)),
    21: ("Lima", (128, 255, 0)), 22: ("Verde pastel", (128, 255, 128)), 23: ("Cian pastel", (128, 255, 255)),
    24: ("Amarillo vivo", (255, 255, 0)), 25: ("Amarillo pastel", (255, 255, 128)), 26: ("Blanco vivo", (255, 255, 255)),
}
# Plumas 0-11 fijas en todo el juego (actores, HUD, peligros); 12-15 se cargan por fase (escenario + librea del jefe).
CPC_FIXED_PENS = [0, 1, 13, 23, 26, 6, 15, 8, 24, 11, 18, 20]
CPC_PHASE_PENS = {  # 4 tintas por fase: oscuro, medio, claro, acento
    1: [10, 14, 22, 25],      # ciudad: cian, azul pastel, verde pastel, amarillo pastel
    2: [9, 21, 19, 17],       # flores: verde, lima, verde mar, magenta pastel
    3: [3, 12, 16, 25],       # volcán: rojo, amarillo, rosa, amarillo pastel
    4: [2, 14, 5, 25],        # nexo: azul vivo, azul pastel, malva, amarillo pastel
    5: [4, 14, 25, 16],       # trono: magenta, azul pastel, amarillo pastel, rosa
}

# ---------------- Commodore 64 (paleta Pepto) ----------------
C64 = {
    0: ("Negro", (0, 0, 0)), 1: ("Blanco", (255, 255, 255)), 2: ("Rojo", (104, 55, 43)),
    3: ("Cian", (112, 164, 178)), 4: ("Púrpura", (111, 61, 134)), 5: ("Verde", (88, 141, 67)),
    6: ("Azul", (53, 40, 121)), 7: ("Amarillo", (184, 199, 111)), 8: ("Naranja", (111, 79, 37)),
    9: ("Marrón", (67, 57, 0)), 10: ("Rojo claro", (154, 103, 89)), 11: ("Gris oscuro", (68, 68, 68)),
    12: ("Gris", (108, 108, 108)), 13: ("Verde claro", (154, 210, 132)), 14: ("Azul claro", (108, 94, 181)),
    15: ("Gris claro", (149, 149, 149)),
}
C64_SPR_MC0 = 12   # $D025 compartido: sombra (gris medio)
C64_SPR_MC1 = 1    # $D026 compartido: blindaje claro (blanco)
C64_CHR_BG = 0      # $D021
C64_CHR_MC1 = 11    # $D022
C64_CHR_MC2 = 12    # $D023  (por fase puede cambiar, ver C64_PHASE)
C64_PHASE = {  # ($D022, $D023, local claro, local acento, local peligro) — los locales deben ser 0-7
    1: (11, 12, 3, 7, 2),
    2: (9, 5, 7, 4, 2),
    3: (11, 9, 2, 7, 7),
    4: (6, 14, 3, 7, 1),
    5: (11, 12, 1, 7, 2),
}

# ---------------- MSX1 TMS9918A ----------------
MSX = {
    1: ("Negro", (0, 0, 0)), 2: ("Verde medio", (33, 200, 66)), 3: ("Verde claro", (94, 220, 120)),
    4: ("Azul oscuro", (84, 85, 237)), 5: ("Azul claro", (125, 118, 252)), 6: ("Rojo oscuro", (212, 82, 77)),
    7: ("Cian", (66, 235, 245)), 8: ("Rojo medio", (252, 85, 84)), 9: ("Rojo claro", (255, 121, 120)),
    10: ("Amarillo oscuro", (212, 193, 84)), 11: ("Amarillo claro", (230, 206, 128)), 12: ("Verde oscuro", (33, 176, 59)),
    13: ("Magenta", (201, 91, 186)), 14: ("Gris", (204, 204, 204)), 15: ("Blanco", (255, 255, 255)),
}
MSX_PHASE = {  # oscuro, medio, claro, acento, peligro
    1: (4, 5, 14, 11, 9),
    2: (12, 2, 3, 13, 9),
    3: (6, 8, 9, 11, 10),
    4: (4, 5, 7, 11, 13),
    5: (4, 14, 15, 10, 9),
}

# ---------------- ZX Spectrum ----------------
ZX = {
    0: ("Negro", (0, 0, 0)), 1: ("Azul", (0, 0, 215)), 2: ("Rojo", (215, 0, 0)), 3: ("Magenta", (215, 0, 215)),
    4: ("Verde", (0, 215, 0)), 5: ("Cian", (0, 215, 215)), 6: ("Amarillo", (215, 215, 0)), 7: ("Blanco", (215, 215, 215)),
}
ZX_BRIGHT = {k: (n + " brillante", tuple(255 if c else 0 for c in rgb)) for k, (n, rgb) in ZX.items()}
ZX_PHASE_INK = {1: 5, 2: 4, 3: 6, 4: 5, 5: 7}    # tinta única del área de juego por fase (BRIGHT 1)
ZX_ACCENT_INK = 2                                 # rojo: núcleos y ojo de Titanio Alfa


def zx_rgb(ink, bright=True):
    return (ZX_BRIGHT if bright else ZX)[ink][1]


# ---------------- Color semántico por familia de actor ----------------
# Clave: id de actor -> color de acento en cada máquina
FAMILY = {
    #              CPC hw, C64 indiv., MSX sprite, nombre del acento
    "robot":     (20, 10, 15, "visor rojo / propulsor"),
    "bat":       (8, 14, 7, "alas"),
    "wasp":      (24, 7, 11, "abdomen"),
    "wolf":      (11, 3, 5, "lomo"),
    "scorpion":  (6, 2, 9, "aguijón"),
    "serpent":   (18, 13, 3, "anillos"),
    "lion":      (15, 8, 10, "melena"),
    "flower":    (8, 4, 13, "pétalos"),
}
