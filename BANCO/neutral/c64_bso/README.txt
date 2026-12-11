UNIDAD ZERO - C64 SID ORIGINAL SOUNDTRACK V2.0
2026 - Tony C. Ware / composicion asistida por OpenAI

EDICION DEFINITIVA DE LA BSO: CINCO FASES, DIEZ COMPOSICIONES.
Sustituye a la V1. Los IDs 0-7 y sus datos musicales no cambian.
Las fases 4 y 5 tienen temas nuevos. No usar RANDOM por defecto.
Musica original para un SID MOS 6581/8580, tres voces, sin PCM.

FASE / EVENTO         ID   SUBTUNE PSID   TITULO                 PAL       MODO
Titulo                 0       1          Unidad Zero - Title     5.40 s   una vez
Fase 1                 1       2          Star Interceptor       24.62 s   loop 156 BPM
Fase 2                 2       3          Nebula Frontier        26.66 s   loop 144 BPM
Fase 3                 3       4          Orbital Siege          22.06 s   loop 174 BPM
Fase 4                 8       9          Machine Uprising       23.14 s   loop 166 BPM
Fase 5                 9      10          Final Assault          20.86 s   loop 184 BPM
Jefe                   4       5          Boss - Red Alert       10.66 s   loop 180 BPM
Fase superada 1-4      5       6          Stage Clear              2.52 s   una vez
Game Over              6       7          Game Over                3.80 s   una vez
Victoria final         7       8          Final Victory            9.20 s   una vez

ARCHIVOS
SID/PAL y SID/NTSC: PSID v2 individuales y recopilatorio de 10 subtunes.
El recopilatorio de escucha carga en $0800 para evitar ROM BASIC; no es
el banco de integracion. Los SID individuales cargan en $2000.
Integracion/PAL y NTSC: banco BIN (sin cabecera) y PRG (cabecera de carga),
player.asm, streams, y carpeta Individual con BIN/PRG/ASM por pista.
Integracion/MAPA_DE_MUSICA.md: reglas de eventos exactas para el programador.
Integracion/manifest.json: IDs, tamanos, duraciones, direcciones y rutas.
Integracion/music_ids.h e music_ids.inc: constantes listas para usar.
Audio: WAV mono 44.1 kHz de los SID PAL mediante libsidplay 1.x.
Fuente/generar.py: Python 3 autocontenido, partitura y ensamblador propios,
reconstruye binarios, SID, manifest y verifica escrituras de registros.
Fuente/render_libsidplay.py: preview opcional Linux x86_64 con libsidplay.so.1.

INTEGRACION 6510
RECOMENDACION: usar bancos individuales si el mapa del juego es ajustado.
Todos los individuales cargan a $2000; A=0 para init. No cargar sobre el
reproductor mientras su IRQ esta activa. Los PRG no tienen lanzador BASIC.
Banco completo PAL: $2000-$A70B (34572 bytes).
Banco completo NTSC: $2000-$B263 (37476 bytes).
Para el banco completo, desactivar ROM BASIC (LORAM=0 en $01) y mantener
I/O visible (HIRAM=1, CHAREN=1, si se usa KERNAL). El puerto $00 debe
configurar esos bits como salida. El anfitrion debe controlar el banking;
el reproductor no cambia $01. No usar zonas ocupadas por el juego.
El banco de escucha PSID no se debe cargar como banco del juego.

    lda #8          ; ID 8 = fase 4, solo para banco completo
    jsr $2000       ; init
    ; ...
    jsr $2003       ; play, una vez por frame (50 Hz PAL, 60 Hz NTSC)
    ; ...
    jsr $2006       ; stop
    lda $209f       ; done: 1 = terminada/detenida, 0 = activa

Init acepta A=ID; play/stop destruyen A,X,Y y flags. Preservarlos en IRQ.
No instala IRQ ni reserva zero page; usa stack y codigo automodificable
(en RAM). Las llamadas no son reentrantes. Al cambiar subtune desde el
bucle principal, impedir que la IRQ de musica interrumpa init (PHP/SEI/
JSR/PLP). El anfitrion instala su IRQ. SID I/O visible ($D400-$D418).
Los seis bucles se reinician solos. Los cuatro jingles activan done en
la llamada a play posterior al ultimo frame. El anfitrion sigue llamando
play hasta que done=1. No esperar en bucle bloqueante desde el juego.

SFX: las tres voces estan ocupadas. El anfitrion debe arbitrar efectos
(por ejemplo, reservar una voz mediante un adaptador que filtre las
escrituras de musica durante el SFX y restablezca su estado despues).
No incluye un mezclador de SFX ni un reproductor de dos voces.

VERIFICACION
Todas las pistas PAL/NTSC: codigo maquina ejecutado en interprete 6502,
comparando las escrituras SID por frame, bucle y parada, tanto banco
completo como individuales. Recopilatorio PSID a $0800 comprobado tambien.
Los diez SID PAL individuales se reprodujeron con libsidplay 1.x y los
WAV de las diez pistas del recopilatorio PAL coincidieron byte por byte.
Los streams de las ocho piezas previas se conservaron intactos.
No probado en C64 fisico ni dentro del juego. No se ha medido el presupuesto
real de IRQ; verificar memoria, ciclos y arbitraje de SFX al integrar.
SHA256SUMS incluye todos los archivos del pack salvo el propio listado.
