# Unidad Zero · ZX Spectrum 48K

2026 Tony C. Ware

Versión para Spectrum 48K, hecha sobre el mismo banco que la de MSX1. La lógica del juego es **la misma** (`src/core/`, sin cambios salvo un interruptor para las estrellas): fases, oleadas, enemigos, cápsulas, misil, las cuatro Centinelas y Titanio Alfa. Lo nuevo es la capa del Spectrum (`src/zx/`) y sus datos.

## Qué contiene

| Ruta | Contenido |
|---|---|
| `build/UNIDADZERO.TAP` | Cinta con cargador BASIC de arranque automático (`LOAD ""`). Un bloque de código de 30 KB que se carga en 5E00h. |
| `build/uzzx.sna` | Instantánea de 48K, para abrirla directamente en un emulador. |
| `build/galeria_zx.png` | Capturas del emulador de pruebas: título, las cinco fases, Centinela Mk I, Titanio Alfa y victoria. |
| `src/zx/zx_main.asm` | Arranque, interrupciones (IM 2), bucle principal, título, victoria y ganchos del flujo común. |
| `src/zx/zx_render.asm` | Fondo y scroll fino. |
| `src/zx/zx_sprites.asm` | Sprites por software. |
| `src/zx/zx_io.asm` | Teclado y Kempston, beeper, textos y marcador. |
| `src/zx/zx_ram.inc` | Mapa de RAM del Spectrum. |
| `src/zx_data.inc`, `zx_hot.inc`, `zx_text.inc`, `zx_sound.inc`, `zx_boss_geo.inc` | Generados por `tools/uz_data_zx.py`; no se editan a mano. |
| `neutral/arte/` | Dibujos de 1 bit de los jefes (núcleo y león). |

## Controles

Q A O P o joystick Kempston: mover. ESPACIO o fuego del Kempston: disparo **siempre a la derecha**. M: disparo **siempre a la izquierda** (el Kempston solo tiene un botón). El robot mira al último lado pulsado; girar no cambia hacia dónde salen los tiros. H: pausa. En el título, izquierda o derecha cambian la dificultad. El Kempston se detecta al arrancar: si no hay interfaz no se lee, para que el bus flotante no meta pulsaciones falsas.

## Reglas comunes aplicadas

Todas salen del núcleo compartido o se han comprobado en esta capa:

- Oleadas solo donde se las puede matar, enemigos que disparan y misil tipo Gradius hacia los dos lados: núcleo común, igual que en MSX.
- Botones con dirección fija y orientación independiente del disparo.
- Todo el texto centrado (título, marcador, mensajes y victoria), con el récord del título en rojo (atributo rojo brillante) y «© 2026 TONY C. WARE».
- Sin música durante el juego: solo efectos de beeper. El título y la victoria tienen su melodía.

## Pantalla

- Área de juego de 18 filas en la misma posición que en MSX; marcador arriba y abajo.
- Las columnas 0 y 31 del área de juego van ocultas (tinta = papel = negro), para que el escenario y los enemigos entren y salgan limpios con el scroll fino.
- **Color por filas**: cada fila de celdas tiene el color dominante de la fase en esa altura (cian en la ciudad, verde y magenta en las flores, rojo y amarillo en el volcán…). Como el scroll es horizontal, no hay choques de color al desplazarse; los sprites toman el color de la fila por la que pasan.
- **Salas de los jefes**: al final de cada fase el escenario se acaba y solo quedan dos líneas, arriba y abajo, del color de la fase; el resto en negro. Al pararse el scroll se ven las 32 columnas y los jefes quedan pegados al borde derecho.

## Jefes (dibujos de 1 bit de Tony, sin tocar)

- **Centinela Mk I-IV**: `neutral/arte/core_112x56_1bit.png` (14x7 celdas). Se mueve en vertical como antes. Las compuertas son tiles que se ponen encima, en el canal, delante del núcleo: 2, 3, 4 y 4 según el Mk; cada una que cae deja ver el dibujo. Color: casco blanco, cian, verde o magenta según el Mk; compuertas amarillas; núcleo rojo oscuro cerrado y rojo vivo abierto.
- **Titanio Alfa**: `neutral/arte/leon_112x112_1bit.png` (14x14 celdas), pegado al borde derecho y centrado en altura. Para caber en 127 tiles se funden 15 tiles casi iguales.
- **Sin animaciones, efectos de color** (atributos por zonas): ojo rojo oscuro cerrado y rojo vivo abierto; boca roja al rugir y amarilla con la llamarada; emisores de la melena cian (azul oscuro cuando se destruyen); destello blanco del núcleo o del ojo en cada impacto.
- La geometría de cada jefe (medidas, canal, ojo, boca, emisores, de dónde salen los disparos), las zonas de color y la sala con dos líneas son las mismas en MSX y Spectrum: salen de `tools/uz_data.py` (`src/boss_geo.inc` y `src/zx_boss_geo.inc`).
- La fase 4 ya no tiene las flechas de mitad del pasillo (mataban por contacto).

## Scroll fino

- **4 píxeles cada 4 cuadros** (50 píxeles por segundo, la misma velocidad que en MSX, donde avanza a saltos de 8).
- Cada pareja de tiles vecinos que aparece en el mapa tiene preparados sus 4 desplazamientos (0, 2, 4 y 6 píxeles). Al entrar una columna nueva se apunta, por columna, qué celdas cambian al desplazarse; las estáticas (vacías o lisas) no se vuelven a pintar. Cuando el anillo avanza una columna, cada celda móvil pasa a su tile derecho sin desplazar.
- Los tiles poco frecuentes que no caben en la tabla rápida reciben un hueco propio la primera vez que aparecen.
- **Sincronizado con el haz**: la lógica y el sonido van primero; después el juego espera a que la ULA lea una fila de atributos de marca (justo debajo del área de juego) por el bus flotante, y desplaza el fondo mientras el haz recorre el borde de abajo y el de arriba. Así el desplazamiento se ve siempre en el mismo cuadro, sin cortes ni saltos irregulares. En un +2A/+3 (sin bus flotante) se detecta al arrancar y no se espera.
- `FINE_MASK equ 6` en `zx_main.asm` da scroll de 2 píxeles. Funciona, pero con 7-9 sprites en pantalla las fases 2 y 3 no caben en 2 cuadros y el desplazamiento se vuelve irregular; por eso va a 4.

## Sprites

- Pre-desplazados a 0, 2, 4 y 6 píxeles, con máscara y un anillo de contorno para que se lean sobre el escenario. Se guardan recortados: solo las líneas con algo, y con las columnas que ocupan de verdad (las balas tocan 1 o 2 celdas, no 4).
- El robot lleva la llama dentro del sprite (3 fotogramas), con las piernas fijas como en MSX.
- **Sin parpadeo**: cada sprite repone el fondo de las celdas que va a tapar justo antes de pintarse (no todos los fondos primero y todos los sprites después). Las celdas del robot no las toca la pasada de scroll: las repone el propio robot, así que no desaparece al pasar por delante de los edificios. En 80 cuadros mostrados seguidos, el robot se ve en los 80.
- Los textos y los disparos del jugador se pintan antes que los sprites y no se borran al pasarles un enemigo por encima.

## Velocidad

- El bucle principal va a 25 vueltas por segundo con 2 pasos de lógica en cada una. Si una vuelta se alarga (muchos sprites a la vez), la siguiente hace 3 o 4 pasos: **el juego siempre va a 50 pasos por segundo**, como el MSX a 50 Hz.
- Medido en el emulador de pruebas (tiempos exactos del Z80 y memoria contenida), en cuadros por dibujo: fases 1 y 4 y las peleas con jefes, 2,00 (25 por segundo); fase 5, 2,02; fase 2, 2,13; fase 3, 2,22. En las fases 2 y 3, con 8 o 9 sprites a la vez, 1 de cada 10 o de cada 5 vueltas dura 3 cuadros: el juego no se frena, pero ese dibujo llega un cuadro tarde.

## Sonido de beeper troceado

- Cada vuelta del bucle toca un trozo de efecto de como mucho 5200 T (1,5 ms): el juego no se para para sonar.
- Los efectos salen de los mismos efectos del PSG del MSX (tono o ruido, con el volumen convertido en duración del trozo).
- **Ni se amontonan ni se pierden**: uno nuevo con más prioridad corta al que suena y este pasa a la espera; uno con menos prioridad espera su turno y caduca a los 8 trozos; el mismo efecto no vuelve a empezar antes de 3 trozos (los disparos seguidos no se pisan).
- Fase superada y fin de partida suenan como efectos con su prioridad. Título y victoria: la melodía de MSX (solo la voz principal). La del título suena una sola vez cada vez que se llega a él (al encender, tras game over y tras la victoria) y se puede cortar con disparo.

## Memoria

| Zona | Uso |
|---|---|
| 5B00h-5DFFh | Gráficos de la fase en RAM, mapa de celdas repuestas y rectángulos del cuadro anterior (libre una vez arrancado). |
| 5E00h-8277h | Datos: mapas, oleadas, jefes, logotipo y tiles comunes. |
| 8278h-D69Fh | Código, textos, sonido y sprites. |
| D700h-FC17h | RAM del núcleo y de la capa: anillo, cuadro, sombra, tablas de 256 bytes, pares desplazados y listas por columna. |
| FD00h-FFFFh | Pila, tabla de IM 2 y dos listas pequeñas. |

Quedan unos 30 bytes de código y 210 de RAM libres: lo siguiente que se añada tendrá que ganar sitio (por ejemplo, comprimiendo los mapas).

## Compilar y probar

```
cc -O2 -o tools/zxemu tools/zxemu.c
python3 tools/zxmake.py         # genera datos, ensambla, crea uzzx.sna y UNIDADZERO.TAP
python3 tools/zxrun.py guion.txt
```

`tools/zxemu.c` es el emulador de pruebas del banco para el Spectrum: tiempos exactos del Z80, memoria contenida, interrupciones IM 1/IM 2, teclado, Kempston, bus flotante, beeper (con salida WAV) y SNA. Órdenes del guion: `keys` (U D L R = Q A O P, F = espacio, M, E = H; k r l u d = Kempston), `shot` (pantalla en ese momento), `vshot` (el cuadro tal como lo ve el haz, para ver cortes y parpadeos), `ram`, `poke`, `nokemp`, `prof`/`psave` (perfil por rutina con `tools/zxprof.py`) y `tlog` (marcas de tiempo del código con `TIMING equ 1`).

`tools/zx_restos.py` busca restos de sprites y disparos (ver arriba). `tools/zxrun.py` acepta nombres de variables en `poke` (`poke 5 dbg_phase=3`) y mide la velocidad con `--perf A B`. Los interruptores de prueba son los del MSX: `dbg_phase`, `dbg_inv`, `dbg_fast`.

## Comprobado en el emulador de pruebas

- Título, partida, pausa, muerte, game over y vuelta al título con el récord; las cinco fases; Centinela y Titanio Alfa; fase superada y paso a la siguiente; pantalla de victoria.
- Scroll: desplazamiento regular de 4 píxeles cada 4 cuadros en las cinco fases (en 40 cuadros seguidos, la fase 3 tiene un salto de 5 cuadros en vez de 4).
- Kempston con y sin interfaz; bus flotante con y sin él.
- Sin restos en pantalla: `tools/zx_restos.py fase` quita en mitad de la partida todos los sprites, disparos y mensajes y compara la pantalla con el fondo que debería verse. Las cinco fases (también con el misil y el arma al máximo) y las peleas con jefes salen limpias.
- El TAP se ha comprobado por estructura (cabeceras, longitudes, sumas de control y línea BASIC), no cargándolo con la ROM del Spectrum.
- La ROM de MSX sigue saliendo idéntica byte a byte.

## Pendiente

- **Probar en Fuse o ZEsarUX y en un Spectrum real**, y sobre todo **escuchar el beeper**: los efectos y las melodías solo se han comprobado como pulsos en el emulador de pruebas.
- Afinar los colores de las filas y la dificultad jugando.
