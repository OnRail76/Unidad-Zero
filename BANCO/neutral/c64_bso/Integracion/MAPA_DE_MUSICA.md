# UNIDAD ZERO — contrato de integración V2.0

**Cinco fases. Música fija por fase.** No usar los IDs de forma consecutiva
para calcular la canción: se conservan los IDs de la V1 por compatibilidad.

| Evento | ID banco completo | Archivo individual (sin extensión) | Repetir |
|---|---:|---|---|
| Entrar en título | 0 | titulo | No |
| Comenzar fase 1 | 1 | star_interceptor | Sí |
| Comenzar fase 2 | 2 | nebula_frontier | Sí |
| Comenzar fase 3 | 3 | orbital_siege | Sí |
| Comenzar fase 4 | 8 | machine_uprising | Sí |
| Comenzar fase 5 | 9 | final_assault | Sí |
| Comenzar combate con jefe | 4 | boss | Sí |
| Completar fase 1–4 | 5 | fase_superada | No |
| Perder última vida | 6 | game_over | No |
| Completar fase 5 | 7 | victoria | No |

## Máquina de estados
- Cambiar música solo al entrar en un nuevo estado, nunca cada frame.
- Título: iniciar ID 0 una vez; tras terminar queda en silencio hasta jugar.
- Entrar en fase: iniciar `stage_music_ids[fase-1]`, fase de 1 a 5.
- Pérdida de vida con vidas restantes: no reiniciar la música; si se vuelve
  a una sección sin jefe, restaurar la canción de fase correspondiente.
- Jefe: iniciar ID 4 una vez al entrar al combate. No cambiar por cada ataque.
- Si el jefe no supone fin de fase, retornar a su tema al acabar el encuentro.
- Si se completa fase 1–4, iniciar ID 5 y dejarlo terminar durante la transición.
  Después iniciar el tema de la siguiente fase.
- Si se completa fase 5, iniciar directamente ID 7, sin Stage Clear previo.
- Última vida: ID 6 tiene prioridad sobre música normal y de jefe.
- Tras Game Over o victoria, volver al título según las reglas del juego;
  permitir terminar el jingle, salvo que el jugador decida saltar la pantalla.
- Salir de la partida: STOP. En pausa se puede mantener la música; no reiniciar.
- No mezclar dos canciones. Cambiar con INIT; este limpia los registros SID.
- Los efectos sonoros necesitan arbitraje por el motor del juego.

## Ejemplo (banco completo a $2000, fase en A de 1 a 5)
```asm
    tax
    dex
    lda stage_music_ids,x
    php
    sei
    jsr $2000
    plp
    ; ... la IRQ llama JSR $2003 una vez por frame ...
stage_music_ids:
    .byte 1,2,3,8,9
```
Validar rango de fase antes de llamar. Este ejemplo presupone el banco de
integración ya cargado en RAM y el banking configurado según README.
Para banco individual, seleccionar archivo por la tabla y arrancar con A=0.
El índice que muestra un reproductor PSID es ID+1, no el ID del juego.
