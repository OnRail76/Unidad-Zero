# UNIDAD ZERO · v1.0

© 2026 Tony C. Ware

Arcade de scroll horizontal para **MSX1, ZX Spectrum 48K, Amstrad CPC 6128 y Commodore 64**, hecho sobre un único banco de trabajo. Todas las versiones comparten el núcleo del juego, el formato neutro de gráficos y las mismas fases, oleadas y jefes.

## Qué hay en este paquete

| Carpeta | Contenido |
|---|---|
| `JUEGO/` | Los cuatro juegos listos para cargar (ver tabla de abajo). |
| `DOCUMENTACION/` | `UnidadZero_Instrucciones.pdf` (instrucciones ilustradas, con la carátula de portada), `UnidadZero_Atlas.pdf` (atlas gráfico de las cuatro máquinas) y `Caratula.png`. |
| `BANCO/` | El banco de trabajo completo: fuentes, formato neutro, bandas sonoras originales, herramientas, emuladores de pruebas, generadores de datos y de la documentación, y los LEEME técnicos de cada máquina. |

## Cargar

| Máquina | Fichero | Cómo |
|---|---|---|
| MSX1 | `JUEGO/MSX1/UNIDADZERO.ROM` | Cartucho de 32 KB sin mapper (openMSX, blueMSX, flash). |
| ZX Spectrum 48K | `JUEGO/ZX_Spectrum/UNIDADZERO.TAP` | `LOAD ""` |
| Amstrad CPC 6128 | `JUEGO/Amstrad_CPC/UNIDADZERO_CPC.dsk` | `RUN"UZ"` (necesita 128 KB). Para emuladores, también `UNIDADZERO_CPC.sna`. |
| Commodore 64 (PAL) | `JUEGO/Commodore_64/UNIDADZERO_C64.d64` | `LOAD"*",8` y `RUN`. Para emuladores, también `UNIDADZERO_C64.prg`. |

## Música

| Máquina | Música |
|---|---|
| MSX1 | La BSO PSG de Tony (`BANCO/neutral/msx_bso/`). |
| Amstrad CPC | La misma BSO, en el PSG del CPC. |
| Commodore 64 | La BSO SID original de Tony, V2.0, con un tema por fase (`BANCO/neutral/c64_bso/`). |
| ZX Spectrum | Jingles y efectos de beeper. |

## Compilar desde el banco

```
cd BANCO
cc -O2 -o tools/msxemu tools/msxemu.c
cc -O2 -o tools/zxemu tools/zxemu.c
cc -O2 -o tools/cpcemu tools/cpcemu.c
cc -O2 -o tools/c64emu tools/c64emu.c
python3 tools/build.py        # MSX1    -> build/UNIDADZERO.ROM
python3 tools/zxmake.py       # Spectrum -> build/UNIDADZERO.TAP
python3 tools/cpcmake.py      # CPC 6128 -> build/UNIDADZERO_CPC.dsk / .sna
python3 tools/c64make.py      # C64      -> build/UNIDADZERO_C64.d64 / .prg
sh tools/docs/hacer_docs.sh ../DOCUMENTACION/Caratula.png   # instrucciones y atlas en PDF
```

Compilar desde cero da exactamente los mismos ficheros que los de `JUEGO/`.

| LEEME técnico | Qué cuenta |
|---|---|
| `LEEME.md` | MSX1, el núcleo común y las reglas comunes. |
| `LEEME_ZX.md` | Spectrum. |
| `LEEME_CPC.md` | CPC. |
| `LEEME_C64.md` | C64: el traductor de Z80 a 6502, el comparador paso a paso con el núcleo, el multiplexor y la BSO SID. |

## Estado

- **Comprobado en los emuladores de pruebas del banco:** las cuatro versiones juegan de principio a fin (título, cinco fases, jefes, victoria y game over).
- **Sin probar en máquinas reales.**
- **Sin escuchar:** la música solo se ha comprobado como escrituras de registros, no se ha oído.
