# Unidad Zero · MSX1 (cartucho de 32 KB)

> La versión de ZX Spectrum 48K está en este mismo banco: ver `LEEME_ZX.md`.
> La de Amstrad CPC 6128 también: ver `LEEME_CPC.md`. Y la de Commodore 64 (núcleo traducido a 6502): ver `LEEME_C64.md`.

## Cambios de esta versión (MSX y Spectrum)

- **Jefes nuevos con los dibujos de 1 bit de Tony** (`neutral/arte/`): el núcleo de 112x56 para las cuatro Centinelas y el león de 112x112 para Titanio Alfa, sin animación. Las compuertas son tiles encima del dibujo, en el canal delante del núcleo (2, 3, 4 y 4 según el Mk). Los estados se ven con color: en MSX se recolorean en VRAM los tiles de cada zona (núcleo y ojo rojo oscuro cerrados, rojos abiertos, blancos al recibir un impacto; boca roja al rugir y amarilla con la llamarada; emisores cian vivos y azul oscuro destruidos).
- **Sala del jefe**: al final de cada fase solo quedan dos líneas, arriba y abajo, del color de la fase; el resto en negro y sin estrellas. Los jefes quedan pegados al borde derecho.
- **Librea de la Centinela en MSX**: amarillo, magenta, verde y cian (el Mk III era dorado y se confundía con el Mk I).
- **Sin cápsula R**: hacía lo mismo que la P. Se ha quitado de todas las versiones (lógica, sprites MSX y ZX y formato neutro); las cápsulas salen en el orden P, S, P, P, P.
- **Fase 4 sin flechas**: el pasillo del nexo tenía flechas de guía en mitad de la pantalla que el juego trataba como pared (mataban por contacto y paraban los disparos). Quitadas en las dos versiones; los lobos siguen igual.
- La geometría de los jefes ya no está fija en el núcleo: la da `src/boss_geo.inc` (generado). Si la lista de cambios de un jefe está vacía, el núcleo ya no rehace el fondo (en MSX, Titanio llegaba tarde a 30-47 cuadros por pelea; ahora a 1).

2026 Tony C. Ware

Primera versión jugable de Unidad Zero, hecha sobre el *Banco de trabajo MSX1* (la versión de Pastelito) y ampliada para que sirva de base a las otras tres máquinas.

## Qué contiene

| Ruta | Contenido |
|---|---|
| `build/UNIDADZERO.ROM` | ROM de 32 KB lista para openMSX, blueMSX o un cartucho flash. Usa 23,3 KB. |
| `build/galeria.png` | Capturas del emulador de pruebas (versión anterior: título, las cinco fases y los jefes de antes). |
| `build/galeria_msx_jefes.png` | Las Centinelas y Titanio Alfa nuevos en MSX. |
| `src/main.asm` | Arranque, bucle principal y pantallas (título, fase superada, game over, victoria). |
| `src/core/` | **Núcleo Z80 genérico**: scroll en anillo, composición del cuadro, jugador, ráfagas, 7 familias de enemigos, director de oleadas, cápsulas, balas, Centinela Mk I–IV y Titanio Alfa. No toca el hardware. |
| `src/msx/` | **Capa MSX**: VDP (Screen 2), entrada (teclado + joystick), PSG (música y efectos) y vídeo del juego (cola de celdas, SAT, marcador, géiseres). |
| `src/data.inc`, `src/music.inc` | Generados; no se editan a mano. |
| `neutral/` | **Formato neutro común a las cuatro máquinas**: sprites semánticos, arte vectorial de escenarios y jefes, paletas reales y validadores de CPC, C64, MSX1 y Spectrum. |
| `tools/` | Ensamblador, emulador de pruebas, generadores y pruebas. |

## Controles

Cursores o joystick: mover. Espacio o botón 1: disparo **siempre a la derecha**. M o botón 2: disparo **siempre a la izquierda** (los dos a la vez alternan). El robot mira al último lado pulsado; girar no cambia hacia dónde salen los tiros. ESC: pausa. En el título, izquierda o derecha cambian la dificultad (Normal o Experto).

## Reglas comunes a las cuatro versiones (v2.1)

- **Oleadas solo donde se las pueda matar.** `tools/uz_data.py` calcula la banda libre de las columnas que cruza cada familia (con su amplitud vertical) y descarta cualquier posición dentro o detrás del escenario; los enemigos de suelo solo se colocan sobre superficies planas con aire encima. En juego, un volador que roza el escenario se aparta hacia el pasillo, y el chorro de los géiseres no frena los disparos.
- **Más enemigos disparan:** escorpión, flor-torreta, avispa, serpiente y león menor (abanico de 3 al rugir). Murciélago y lobo no.
- **Todo el texto centrado** (título, marcador, mensajes, victoria), con el récord del título en rojo. El generador rechaza textos de más de 30 caracteres y la prueba de centrado mide el margen izquierdo y derecho de cada fila.
- **Botones con dirección fija** y orientación independiente del disparo (ver Controles).
- **Misil tipo Gradius.** Con el arma al máximo, la siguiente cápsula P da un misil (una «M» en el marcador). Sale con cada ráfaga, hacia delante o hacia atrás según el botón, uno a la vez: cae en diagonal, recorre las superficies, sube escalones de una celda y revienta contra paredes o enemigos (2 de daño). Se pierde al morir.

## Compilar y probar

```
cc -O2 -o tools/msxemu tools/msxemu.c
python3 tools/build.py          # genera datos y música, ensambla y corrige los jr fuera de alcance
```

`tools/uztest.py` lanza el emulador con un guion, guarda capturas y lee variables de la RAM por su nombre (a partir de `build/uz.sym`). Interruptores de prueba que se escriben con `poke` desde el guion (en una partida normal valen 0):

- `dbg_phase` (1–5): fase inicial.
- `dbg_inv`: el jugador no muere.
- `dbg_fast`: scroll de una columna por cuadro, para llegar enseguida al jefe.

## Lo que se ha comprobado en el emulador de pruebas

- Las cinco fases llegan a su jefe. Las cuatro Centinelas pierden sus compuertas y su núcleo, y la fase siguiente se carga. Titanio Alfa cambia de color al abrir el ojo y al rugir, dispara el abanico y cae; aparece la pantalla de victoria.
- Muerte, reaparición con invulnerabilidad, game over, vuelta al título, récord, pausa, disparo hacia atrás y cambio de orientación.
- Rendimiento: en partidas de 2300 cuadros por fase llegan tarde como mucho 4 cuadros a 50 Hz y 2 a 60 Hz. Vuelto a medir con tiempos exactos del Z80 y la espera de M1 del MSX (el emulador de pruebas antes los aproximaba): en 2100 cuadros por fase, 0 cuadros tarde a 60 Hz y como mucho 3 a 50 Hz (fase 5).
- Oleadas: ninguna aparece dentro del escenario. En 8900 muestras de enemigos voladores, 1 roza el escenario un instante (y se aparta) y 9 cruzan el chorro de un géiser activo, que no frena los disparos.
- Misil: hacia los dos lados, cae, recorre los tejados de la fase 1, sube escalones y revienta contra las paredes.

## Música (MSX)

Banda sonora PSG de Tony (`neutral/msx_bso/`, los BIN originales sin tocar, con `LEEME_BSO.txt` y `LEEME_JINGLES.txt`):

| Momento | Pieza | |
|---|---|---|
| Título | `titulo` (jingle de 5,4 s) | una vez cada vez que se entra en el título |
| Fases 1 a 4 | `UNIDAD_ZERO_ARCADE_ALT` (Zero Force Arcade) | en bucle |
| Fase 5 | `UNIDAD_ZERO_TRONO_SOV_XXII` | en bucle |
| Todos los jefes | `UNIDAD_ZERO_FINAL_BOSS` | en bucle |
| Game over | `UNIDAD_ZERO_GAME_OVER` | una vez |
| Victoria final | `UNIDAD_ZERO_VICTORY` | una vez |
| Fase superada | `fase_superada` (2,5 s) | una vez |

- `UNIDAD_ZERO_TITLE.bin` (el título largo de 19 s) sigue en la carpeta pero ya no se usa.
- **Reproductor nuevo** (`src/msx/sound.asm`). Las piezas usan las tres voces, así que los efectos se quedan el canal C mientras suenan: lo que la música manda a C, al ruido (R6) y al mezclador (R7) se guarda y se repone al acabar el efecto. A y B no se tocan nunca. Cada pieza empieza con el mezclador limpio (solo tonos), por si la anterior se cortó con la percusión de ruido sonando.
- **Compresión** (`tools/uz_bso.py`, lo llama `tools/uz_music.py` al compilar): los BIN ocupan 14,5 KB; en la ROM van en 4,8 KB. Los volúmenes ocupan 1 byte, los cuadros sin cambios se cuentan en vez de repetirse y los trozos repetidos se copian de lo ya escrito. Se descartan las escrituras a R11-R13 (envolvente, que no se usa). El R7=BFh del último cuadro de los jingles se guarda como B8h: con los volúmenes a cero suena igual y no deja mudas las piezas siguientes. El generador descomprime cada pieza y comprueba que da los mismos registros cuadro a cuadro que el BIN; si no, no compila.
- **Volumen igualado**: al compilar se mide la potencia media de cada pieza (con la tabla de amplitudes del AY-3-8910) y se sube o baja la pieza entera un número entero de pasos de volumen para acercarla a -4 dB. Título y fase superada bajan 2 pasos; fases 1-4, game over y victoria suben 1; fase 5 y jefes se quedan igual. Antes había 6,9 dB entre la más fuerte y la más floja; ahora 1,7 dB (un paso de volumen es lo más fino que permite el PSG). Los silencios siguen en silencio y nada pasa de 15. `python3 tools/uz_bso.py` muestra el ajuste de cada pieza.
- **Tempo**: 50 pasos por segundo también en un MSX de 60 Hz (el motor ya se saltaba 1 de cada 6 cuadros).
- **Comprobado en el emulador de pruebas** (`PSGLOG=fichero` guarda los registros del PSG en cada cuadro): a 50 Hz, el tema de las fases coincide cuadro a cuadro con el BIN hasta que llega el jefe, y la del jefe hasta el final de la prueba; el título (con su percusión), fase superada, game over y victoria suenan enteros y terminan en silencio; a 60 Hz salen las mismas notas en el mismo orden. Los efectos ocupan C como mucho 26 cuadros seguidos y luego vuelve la música. Sigue sin estar escuchado en un MSX real.
- La ROM ocupa 27.678 bytes de 32.768. Siguen saliendo 0 cuadros tarde en las cinco fases y 1 en la pelea con Titanio.
- El Spectrum no cambia: sigue con sus jingles de beeper (las canciones antiguas siguen en `tools/uz_music.py` para él).

## Unidad Zero (sprite)

Las piernas son fijas. En MSX el robot es un sprite blanco y la llama del propulsor es otro sprite, de color (rojo, amarillo claro, amarillo oscuro), con 3 fotogramas que cambian cada 3 cuadros. Sale hacia abajo y atrás desde la tobera de la mochila y se refleja al girar. Va en la lista de sprites que rota, así que si una línea se llena parpadea como un fuego de verdad y nunca le quita el sitio al robot. En CPC, C64 y ZX la llama va dentro del propio sprite (`neutral/sprites.py`: `robot_body`, `flame1-3`).

## Diferencias con el GDD v2 (decisiones de esta versión)

- **Scroll de 8 píxeles cada 8 cuadros (50 u/s).** El paso de 4 píxeles necesitaba patrones por cada pareja de tiles vecinos y no cabía en 32 KB.
- **Fases de 300 columnas** (unos 48 s hasta la arena) en vez de 75 s.
- **Cartucho de 32 KB sin mapper.** El emulador del banco no emula mapper; ampliar a ASCII8 es lo siguiente si hace falta más contenido.
- **5 enemigos activos** y 6 balas. Los disparos del jugador son patrones de fondo, así que no cuentan para el límite de 4 sprites por línea; si una línea se pasa, la prioridad rota cada cuadro.
- **La librea de la Centinela** se recolorea al cargar cada Mk (amarillo, magenta, verde, cian): las cuatro comparten los mismos tiles.
- **Los emisores de Titanio** están arriba y abajo de la melena. El de arriba se alcanza por las dos filas superiores; el de abajo solo por la fila más baja, así que cuesta mucho más. El ojo cuenta desde la cara, a su altura.

## Interfaz entre el núcleo y la capa de cada máquina

El Spectrum ya usa `src/core/` tal cual (ver `LEEME_ZX.md`); el núcleo solo ganó el interruptor `STARS` (el Spectrum no pinta estrellas) y `ram.inc` se coloca con `RAM_ORG`. El ensamblador del banco admite ahora `if`/`else`/`endif`. Para el CPC se escribe otra capa que ofrezca lo mismo:

- `blit_pf` / `flush_cells`: volcar el área de juego entera o solo las celdas que cambian.
- `build_sat`: en MSX es la tabla de sprites; en ZX y CPC, la lista de sprites por software.
- `hud_draw`, `gey_vram`, `read_input`, `sfx_play`, `mus_play`, `snd_tick`, `wait_vblank`.
- Los datos salen de `tools/uz_data.py` leyendo `neutral/`; para otra máquina se cambia la salida, no el arte.

El C64 necesita reescribir el núcleo para el 6510, pero los datos y las tablas de diseño (Mk, familias, oleadas) son los mismos.

## Lecciones nuevas para el banco

- **Scroll en anillo.** Desplazar 575 bytes en cada paso hacía llegar tarde 1 cuadro de cada 8. Con un anillo de 32 columnas solo se escribe la columna nueva.
- **Composición incremental.** Rehacer y volcar las 576 celdas cada cuadro no cabía a 60 Hz. Ahora solo se redibuja todo cuando cambia el fondo (scroll, jefe, mensajes); el resto de cuadros se restauran y repintan solo las celdas de los disparos.
- **Jefe «cocido».** Titanio, que no se mueve, se copia una vez en el fondo; sus cambios son solo de color.
- **`tools/build.py`** cambia `jr` por `jp` y `djnz` por `dec b` + `jp nz` donde el ensamblador avisa de salto lejano.
- **Tildes.** Las mayúsculas con tilde usan 6 filas de letra, una fila vacía y la tilde arriba; si no, la tilde se pega a la letra.

## Pendiente

- Probar en openMSX y en un MSX real: el emulador de pruebas no emula tiempos del VDP, joystick ni sonido. **La música y los efectos solo se han comprobado como escrituras en el PSG; todavía no se han escuchado en una máquina.**
- Ajustar la dificultad jugando: los valores de las tablas son los del GDD, sin probar con una persona.
- Mapper ASCII8 si se quieren fases más largas o el scroll de 4 píxeles.
