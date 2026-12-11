# Unidad Zero · Commodore 64 (PAL) · v1.0

2026 Tony C. Ware

Versión para C64 hecha sobre el mismo banco que MSX1, Spectrum y CPC. El núcleo del juego (`src/core/`) está en Z80. Para el C64 **no se ha reescrito a mano**: se traduce automáticamente a 6502 y cada paso de juego se comprueba contra el original (ver «Núcleo traducido»).

## Ficheros

| Ruta | Contenido |
|---|---|
| `build/UNIDADZERO_C64.prg` | El juego: `LOAD"*",8` (o `LOAD"UNIDAD ZERO",8`) y `RUN`. Un solo fichero de 44 KB, sin cargador. |
| `build/UNIDADZERO_C64.d64` | Disco 1541 con ese fichero. |
| `build/galeria_c64.png` | Capturas del emulador de pruebas: título, las cinco fases, Centinela Mk II y Titanio Alfa. |
| `src/c64/c64_main.s65` | Capa del C64: arranque, interrupciones de raster, multiplexor de sprites, scroll, pantalla, marcador, mandos, título y victoria. |
| `src/c64/c64_sound.s65` | Paso del PSG virtual al SID. |
| `src/c64/z80rt.s65`, `src/c64/core_mano.s65` | Apoyo del núcleo traducido (registros del Z80 en página cero, LDIR) y la única rutina escrita a mano (`add_score`, por el DAA). |
| `tools/z80to6502.py` | Traductor de Z80 a 6502: sirve para cualquier otra máquina 6502 del banco. |
| `tools/c64core.py` | Traduce el núcleo, la lista de sprites del MSX (`build_sat`) y su reproductor de música. |
| `tools/c64oracle.py`, `src/test/` | Comparación paso a paso del núcleo Z80 con el traducido. |
| `tools/uz_data_c64.py`, `tools/uz_sid.py` | Datos del C64: caracteres, colores, sprites, jefes, textos; la BSO con frecuencias del SID. |
| `tools/asm6502.py`, `tools/c64make.py`, `tools/mkd64.py` | Ensamblador 6502 (misma sintaxis que el de Z80 del banco), construcción del PRG y del D64. |
| `tools/c64emu.c`, `tools/c64test.py` | Emulador de pruebas: 6502 con tiempos, VIC-II por líneas con sprites y raster, CIA y registro del SID. |

## Controles

- **Mover:** joystick en el puerto 2, o Q A O P.
- **Disparar a la derecha:** botón del joystick o ESPACIO.
- **Disparar a la izquierda:** segundo botón (mandos de dos botones, por POTX) o M.
- **Pausa:** H.
- **Dificultad:** izquierda o derecha en el título.

Con un joystick de un solo botón, el disparo a la izquierda va por la M.

## Pantalla

- **Modo de caracteres multicolor.** Cada tile de 8×8 del banco es un carácter: fondo negro, dos colores de la fase ($D022 y $D023, según la paleta de C64 del formato neutro) y uno propio por carácter. Los textos, las estrellas y los disparos van en alta resolución.
- **Disposición:** área de juego en las filas 3-20 y columnas 4-35, como en MSX; marcador en las filas 1 y 22. Récord del título en rojo y «© 2026 TONY C. WARE».
- **Scroll fino pixel a pixel con el hardware.** El registro $D016 se cambia por raster solo en las filas del área de juego, así que el marcador no se mueve. Cada 8 píxeles se reescribe el área entera (caracteres y color) por detrás del haz: así nunca se ve a medias, sin necesidad de doble pantalla.
- **Bordes:** los sprites 0 y 1, negros y ampliados, tapan la columna que entra y la que sale. Así los bordes del área quedan limpios.
- **Mensajes enteros:** mientras se ve un mensaje («CIUDAD EN RUINAS», «GAME OVER»…), el scroll fino se queda a mitad y el área avanza de 8 en 8. No se parte ninguna fila de pantalla, así que las letras salen siempre enteras.
- **Cambios de registro con margen:** el del final del área va al principio de la fila 21, que está vacía, con 8 líneas de margen antes del marcador. La reescritura del área solo empieza si da tiempo de sobra a acabarla antes del cuadro siguiente.
- **Jefes coloreados como en el CPC,** sobre la silueta de tu dibujo:
  - Centinela con la librea de cada Mk (amarilla, púrpura, verde, cian).
  - Titanio Alfa con la melena amarilla y naranja y la cara cian.
  - Los estados (núcleo abierto, destello al recibir daño, rugido, llamarada, emisores destruidos) cambian el color de su zona.
- **Géiseres de la fase 3:** se encienden y se apagan cambiando sus caracteres.

## Sprites

- **Sin parpadeo.** Los actores van en sprites multicolor por hardware, con el color de cada familia. Los sprites 2-7 se reparten entre todos los actores ordenados por línea (multiplexor por interrupciones de raster).
- **Tiempos del multiplexor:** cada sprite se escribe 8 líneas antes de su primera línea, primero Y y X. Un sprite no se reutiliza hasta 31 líneas después del anterior, cuando este ya ha acabado. Solo sobra un actor si hay más de seis en la misma franja.
- **Lista de sprites escrita a mano en 6502,** directamente desde los actores del núcleo: jugador, llama, enemigos, balas, cápsula, explosiones, misil y chispa del jefe.
- **Robot:** cuerpo y llama, como en MSX.
- **Actores anclados al suelo:** siguen el scroll fino.

## Música y efectos

- **BSO SID original de Tony (V2.0, `neutral/c64_bso/`):** los SID, los WAV, el banco de integración, su generador y sus notas, tal cual.
- **Qué suena en cada momento** (según su `MAPA_DE_MUSICA.md`):

| Momento | Tema | |
|---|---|---|
| Título | Unidad Zero - Title | una vez |
| Fase 1 | Star Interceptor | en bucle |
| Fase 2 | Nebula Frontier | en bucle |
| Fase 3 | Orbital Siege | en bucle |
| Fase 4 | Machine Uprising | en bucle |
| Fase 5 | Final Assault | en bucle |
| Jefes | Boss - Red Alert | en bucle |
| Fase superada (1-4) | Stage Clear | una vez |
| Game over | Game Over | una vez |
| Victoria | Final Victory | una vez |

- **Datos:** se usan sus flujos PAL (`Integracion/PAL/track_XX.bin`, escrituras de registros del SID por cuadro), sin tocar una nota. `tools/uz_sid.py` los vuelve a comprimir con referencias anidadas, de 34,5 KB a 14,8 KB, y comprueba que al descomprimir salen exactamente los mismos registros.
- **Reproductor:** escrito a mano en `c64_sound.s65`; un cuadro por interrupción.
- **Efectos:** van en la voz 3, como pide su README. Mientras suena un efecto, lo que la música manda a la voz 3 se guarda sin tocar el SID; al acabar, la voz vuelve con su último estado. Los efectos son los del MSX pasados al SID.
- **Comprobado en el emulador de pruebas:**
  - las voces 1 y 2 coinciden cuadro a cuadro con su flujo (el título entero y 1.289 cuadros de la fase 4, con la vuelta del bucle);
  - la voz 3 solo cambia en los cuadros del efecto y luego vuelve a la música.

## Núcleo traducido (tools/z80to6502.py)

- **Registros:** los del Z80 viven en página cero (cada par sirve de puntero para `(zp),y`); A es el acumulador.
- **Banderas:** el acarreo se lleva con su sentido en cada punto, porque tras `cp` o `sub` el del 6502 va al revés. Un análisis de vida de A y de las banderas decide qué hay que guardar.
- **Comprobación:** `tools/c64oracle.py` juega a la vez el núcleo Z80 (en el emulador del CPC) y el traducido (en el del C64), con los mismos mandos pseudoaleatorios. Compara la RAM del núcleo tras cada paso.
- **Resultado:** iguales en todas las fases, con y sin invulnerabilidad, con jefes que caen y fases superadas. Son unos 50.000 pasos.

## Memoria

| Zona | Uso |
|---|---|
| 0002h-000Fh | Registros del Z80 traducido; 0010h-0019h, la capa. |
| 0801h-B64Eh | Programa: núcleo traducido, capa, datos y la BSO comprimida. |
| E000h-EDE1h | RAM del juego (la del banco y la de la capa), bajo el KERNAL. |
| C000h | Pantalla (banco 3 del VIC). |
| C800h | Caracteres: 0-63 comunes, 64-127 la fase, 128-254 el jefe. |
| D000h | Sprites, bajo la E/S. |

## Velocidad (emulador de pruebas, 1000 cuadros por fase)

- **Lógica:** a 50 pasos por segundo en las fases 1, 4 y 5, y al 96-98 % en la 2 y la 3. Si el dibujo se retrasa, la vuelta siguiente hace más pasos.
- **Scroll fino:** va a 50 imágenes por segundo, con la lógica.
- **Posiciones de los sprites:** se recalculan una vez cada 1,6-2 cuadros en las fases 1, 4 y 5 y cada 2,5-2,9 en la 2 y la 3 (17-31 por segundo).
- **Siguiente paso posible:** acelerar a mano las rutinas que más tardan (`bullets_update`, `enemies_update`, `ring_copy`), con el mismo comparador.

## Comprobado y pendiente

- **Comprobado en el emulador de pruebas:**
  - cada sprite programado empieza en su línea (el emulador registra cada arranque y se compara con la lista);
  - título, las cinco fases y los jefes;
  - victoria y vuelta al título;
  - game over;
  - música y efectos, en los registros del SID;
  - el reproductor da cuadro a cuadro los mismos registros que en MSX;
  - el área de juego sin desgarros al reescribirse.
- **Sin probar:**
  - en un C64 real o en VICE: el emulador de pruebas simplifica el VIC (sin ROM, tiempos de sprites aproximados);
  - el sonido de verdad: solo se han revisado los registros.
- **Acercamiento:** los disparos y el robot chocan con el escenario según su posición de 8 en 8 píxeles. Con el scroll fino, el escenario que se ve puede estar hasta 4 píxeles corrido.

## Compilar

```
cc -O2 -o tools/c64emu tools/c64emu.c
cc -O2 -o tools/cpcemu tools/cpcemu.c      # para el comparador
python3 tools/c64make.py
python3 tools/c64oracle.py 4000 2 0 0      # pasos fase invulnerable rápido
```
