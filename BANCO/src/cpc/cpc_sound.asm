; ================================================================ PSG del CPC (copia del reproductor MSX; psg_w por el PPI)
; snd_tick va en la interrupción de cada cuadro (50 Hz exactos); mus_play, mus_stop y sfx_play
; se llaman con las interrupciones cortadas (envoltorios en cpc_io.asm).
; La música son las fichas comprimidas de tools/uz_bso.py (BSO de Tony, 50 Hz).
; Mientras suena un efecto, lo que la música manda al canal C se guarda en mus_sh
; y se repone al acabar el efecto.

; A = registro, E = valor. Destruye nada más que A (el PSG del CPC va por el PPI).
psg_w:
        push bc
        ld b,0F4h
        out (c),a
        ld bc,0F6C0h
        out (c),c
        ld c,0
        out (c),c
        ld b,0F4h
        out (c),e
        ld bc,0F680h
        out (c),c
        ld c,0
        out (c),c
        pop bc
        ret

snd_init:
        ld hl,mus_ptr        ; en el banco 5: nadie más lo ha borrado
        ld bc,mus_on+1-mus_ptr
        xor a
        call memset
        ld a,7
        ld e,0BFh            ; todo apagado; puerto A entrada, B salida
        call psg_w
        xor a
        ld (mus_on),a
        ld (sfx_pri),a
        ld hl,0
        ld (sfx_ptr),hl
        call mus_mute
        ld a,0B8h
        ld (mus_sh+3),a
        jp mixer_tone

mixer_tone:
        ld a,7
        ld e,0B8h            ; tonos A, B y C
        jp psg_w
mixer_noise:
        ld a,7
        ld e,09Ch            ; tonos A y B, ruido en C
        jp psg_w

; A = canción. Destruye todo.
mus_play_:
        add a,a
        ld e,a
        ld d,0
        ld hl,song_table
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,(hl)
        ld (mus_loop),a
        inc hl
        ld (mus_start),hl
        ld (mus_ptr),hl
        xor a
        ld (mus_cnt),a
        ld (mus_wait),a
        inc a
        ld (mus_on),a
        ld a,7               ; mezclador limpio: algunas piezas no lo escriben
        ld e,0B8h
        jp mus_w

mus_stop_:
        xor a
        ld (mus_on),a
; Volúmenes de la música a cero (el de C solo si no suena un efecto).
mus_mute:
        ld e,0
        ld a,8
        call psg_w
        ld a,9
        call psg_w
        ld a,10
        jr mus_w

; A = registro, E = valor, desde la música. Destruye A.
; R4-R7 y R10 (canal C, ruido y mezclador) se guardan en mus_sh y no se escriben si suena un efecto.
mus_w:
        cp 4
        jp c,psg_w
        cp 10
        jr z,.c
        cp 8
        jp nc,psg_w
.c:     push hl
        push bc
        ld b,a
        sub 4
        cp 6
        jr nz,.i
        ld a,4               ; R10 -> mus_sh+4
.i:     ld c,a
        ld a,b
        ld b,0
        ld hl,mus_sh
        add hl,bc
        ld (hl),e
        ld hl,(sfx_ptr)
        ld b,a
        ld a,h
        or l
        ld a,b
        pop bc
        pop hl
        ret nz               ; el efecto tiene el canal C
        jp psg_w

; Un paso por cuadro lógico (50 por segundo también a 60 Hz).
snd_tick:
        call mus_tick
        jp sfx_tick

mus_tick:
        ld a,(mus_on)
        or a
        ret z
        ld a,(mus_wait)
        or a
        jr z,.run
        dec a
        ld (mus_wait),a
        ret
.run:   ld hl,(mus_ptr)
.tok:   ld a,(mus_cnt)
        or a
        jr z,.rd
        dec a
        ld (mus_cnt),a
        jr nz,.rd
        ld hl,(mus_ret)      ; fin de la repetición
.rd:    ld a,(hl)
        inc hl
        cp 80h
        jr nc,.fin
        cp 40h
        jr nc,.ref
        cp 10h
        jr nc,.vol
        ld e,(hl)            ; registro de tono
        inc hl
        call mus_w
        jr .tok
.vol:   ld c,a
        and 0Fh
        ld e,a
        ld a,c
        rrca
        rrca
        rrca
        rrca
        and 3
        add a,7              ; 1x->8, 2x->9, 3x->10
        call mus_w
        jr .tok
.ref:   and 3Fh
        ld d,a
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        inc a
        ld (mus_cnt),a
        ld (mus_ret),hl
        ld hl,(mus_start)
        add hl,de
        jr .tok
.fin:   cp 0FFh
        jr z,.end
        and 7Fh
        ld (mus_wait),a
        ld (mus_ptr),hl
        ret
.end:   ld hl,(mus_start)
        ld a,(mus_loop)
        or a
        jr nz,.tok
        jp mus_stop_

; A = efecto. Respeta la prioridad.
sfx_play_:
        ld e,a
        ld d,0
        ld hl,sfx_prio
        add hl,de
        ld b,(hl)
        ld a,(sfx_pri)
        cp b
        jr z,.ok
        jr nc,.no
.ok:    ld a,b
        ld (sfx_pri),a
        ld hl,sfx_table
        add hl,de
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (sfx_ptr),hl
        ret
.no:    ret

sfx_tick:
        ld hl,(sfx_ptr)
        ld a,h
        or l
        ret z
        ld c,(hl)            ; bajo / periodo de ruido
        inc hl
        ld b,(hl)            ; alto / bandera de ruido
        inc hl
        ld a,(hl)            ; volumen o FFh fin
        inc hl
        ld (sfx_ptr),hl
        cp 0FFh
        jr nz,.play
        ld hl,0
        ld (sfx_ptr),hl
        xor a
        ld (sfx_pri),a
        ld hl,mus_sh         ; devuelve el canal C, el ruido y el mezclador a la música
        ld b,4
.rs:    ld e,(hl)
        inc hl
        ld a,b
        call psg_w
        inc b
        ld a,b
        cp 8
        jr nz,.rs
        ld a,(mus_on)
        or a
        ld a,(hl)
        jr nz,.mv
        xor a
.mv:    ld e,a
        ld a,10
        jp psg_w

.play:  push af
        bit 7,b
        jr z,.tone
        ld a,6
        ld e,c
        call psg_w
        call mixer_noise
        jr .v
.tone:  ld a,4
        ld e,c
        call psg_w
        ld a,5
        ld e,b
        call psg_w
        call mixer_tone
.v:     pop af
        ld e,a
        ld a,10
        jp psg_w
