# Unidad Zero · Amstrad CPC 6128

2026 Tony C. Ware

Versión para **CPC 6128** (necesita los 128K) hecha sobre el mismo banco que MSX1 y Spectrum. La lógica del juego es **la misma** (`src/core/`, sin tocar). Lo nuevo es la capa del CPC (`src/cpc/`), sus datos y un emulador de pruebas.

## Ficheros

| Ruta | Contenido |
|---|---|
| `build/UNIDADZERO_CPC.dsk` | Disco: `RUN"UZ"`. `UZ.BIN` (código, en 0040h) vuelve a encender AMSDOS (RUN de un binario lo deja apagado), carga los cuatro bancos extra (`UZBK.4` a `UZBK.7`) y arranca. |
| `build/UNIDADZERO_CPC.sna` | Instantánea de 128K para abrir directamente en un emulador (configurado como 6128). |
| `build/galeria_cpc.png` | Capturas del emulador de pruebas: título, fases 1 y 3, Centinela Mk I, Titanio Alfa y victoria. |
| `src/cpc/cpc_main.asm` | Cargador, arranque, interrupciones, bucle principal, doble pantalla, scroll por hardware, ganchos del flujo común, título y victoria. |
| `src/cpc/cpc_render.asm` | Fondo (celdas, textos y disparos, géiseres). |
| `src/cpc/cpc_sprites.asm` | Sprites por software. |
| `src/cpc/cpc_io.asm` | Teclado y joystick, paleta, textos y marcador. |
| `src/cpc/cpc_sound.asm` | Reproductor de la BSO y efectos (el del MSX, con el PSG por el PPI). |
| `tools/uz_data_cpc.py` | Genera los datos: residentes (`src/cpc_data.inc`, textos, efectos), la música (`src/cpc_bank5.asm`) y los bloques de cada fase (`build/cpc_b6.bin`). |
| `tools/cpcmake.py`, `tools/mkdsk.py` | Datos, ensamblado, SNA de 128K y DSK con los cinco ficheros. |
| `tools/cpcemu.c`, `tools/cpctest.py` | Emulador de pruebas (Z80 con tiempos del CPC, Gate Array con los bancos del 6128, CRTC, PPI, PSG) y guiones. |

## Controles

Q A O P, cursores o joystick: mover. ESPACIO o botón 1: disparo **siempre a la derecha**. M o botón 2: disparo **siempre a la izquierda**. H o ESC: pausa. En el título, izquierda o derecha cambian la dificultad.

## Memoria (6128)

| Zona | Uso |
|---|---|
| 0000h-3FFFh | Código, textos y efectos de sonido (unos 12 KB); pila arriba. |
| 4000h-7FFFh | **Banco extra 4, siempre a la vista**: tiles comunes, sprites, tablas; RAM (núcleo y capa, las dos copias de lo que hay en cada pantalla); a partir de 7000h, el bloque de la fase actual. |
| 8000h-BFFFh | Pantalla 1. |
| C000h-FFFFh | Pantalla 0. |
| Banco 5 | La banda sonora. La interrupción de cada cuadro lo pone en 4000h para tocar y vuelve a dejar el banco 4. |
| Banco 6 | Un bloque por fase (tiles, mapa, oleadas y jefe) y el del título (logotipo). Al empezar cada fase se copia su bloque a 7000h. |

## Doble pantalla: sin parpadeo, sin restos

- Todo se dibuja en la pantalla que no se ve y se cambia con R12/R13 en el VSYNC. El CRTC toma la base nueva al empezar la imagen, y antes de dibujar en una pantalla se espera a que haya dejado de verse. **Nunca se ve nada a medio dibujar**: ni sprites borrados, ni restos, ni el marcador moviéndose.
- Cada pantalla guarda lo suyo: su base del CRTC, hasta dónde ha llegado el scroll, las cajas de los sprites y los textos y disparos que se pintaron en ella, su copia del marcador y, en la sala del jefe, una copia de lo que tiene pintado. Al volver a dibujar en ella se reponen solo esas cajas y celdas y se pintan los sprites encima directamente.
- Los sprites que empiezan cerca del final de un bloque de 256 bytes de la pantalla siguen en su sitio (antes, en esos casos, la parte derecha se pintaba 32 líneas más arriba y quedaba allí como resto).
- Mientras el robot es invulnerable parpadea a propósito, como en MSX: un dibujo sí y otro no.

## Scroll por hardware

- Cada paso de 8 píxeles (como en MSX) mueve la pantalla 2 bytes con R12/R13 en vez de redibujar el escenario: solo se pintan las columnas que entran. La memoria de cada línea da la vuelta sola dentro de sus 2 KB (anillo).
- Cada pantalla se pone al día con los pasos que le falten (normalmente uno): base nueva, columnas nuevas, bordes en negro, y las dos filas del marcador se corren en memoria para que no se muevan.

## Pantalla, color y jefes

- **Modo 0, 16 colores**, 32 columnas de 4 píxeles y 24 filas: cada píxel del CPC vale por dos del MSX, así que el núcleo trabaja con las mismas coordenadas.
- Plumas 0-11 fijas (actores, textos y marcador) y 12-15 de la fase; en la sala del jefe, las 12-15 son las zonas del jefe.
- Jefes coloreados sobre la silueta de los dibujos de Tony: densidad del trama → rampa de tonos por zona (`boss_art`). Centinela con la librea del Mk; Titanio con melena naranja y amarilla y cara azul y gris. Los estados (núcleo y ojo abiertos o tocados, rugido y llamarada, emisores destruidos) cambian la paleta al instante.
- Récord del título en rojo y «© 2026 TONY C. WARE».

## Música y efectos

La BSO del MSX con el volumen igualado y los periodos pasados al reloj del PSG del CPC (1 MHz). Va en la interrupción de cada cuadro, siempre a 50 pasos por segundo.

## Velocidad (emulador de pruebas, 1100 cuadros por fase)

- **El juego va a su velocidad** (96-98 % de los 50 pasos por segundo): si el dibujo se retrasa, la vuelta siguiente hace más pasos de lógica.
- **El dibujo**: uno cada 3,1 cuadros en las fases 4 y 5, 3,3 en la 1 y 3,7-3,8 en la 2 y la 3 (13-16 imágenes por segundo, sin parpadeo).

## Comprobado y pendiente

- En el emulador de pruebas: título, las cinco fases, los cinco jefes, fase superada, victoria y game over; marcador quieto; efectos de sonido sonando por encima de la música.
- **Prueba de restos** (`UZ_ORACLE=1` y `UZ_ORACLE=2` en `tools/cpcmake.py`): dos construcciones que juegan solas exactamente la misma partida, una con el dibujo normal y otra redibujando la pantalla entera cada vez. Cada imagen que se manda a la pantalla tiene que ser idéntica byte a byte en las dos. Unos 34.000 dibujos comparados, en las cinco fases y sus jefes, con y sin muertes: ninguna diferencia.
- **Sin probar**: el disco en un 6128 real o en un emulador completo. El emulador de pruebas no tiene firmware, así que el cargador con AMSDOS no se ha podido ejecutar; la SNA sí.
- **CPC 464/664**: no; esta versión necesita los 128K.

## Compilar

```
python3 tools/cpcmake.py
cc -O2 -o tools/cpcemu tools/cpcemu.c
```
