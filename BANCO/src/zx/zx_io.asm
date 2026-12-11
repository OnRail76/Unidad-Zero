; ================================================================ capa ZX: entrada, sonido, textos y marcador

; ---------------------------------------------------------------- entrada
; joy (activos a 1): bit0 arriba, 1 abajo, 2 izquierda, 3 derecha, 4 fuego derecha, 5 fuego izquierda, 6 pausa
; Teclado: Q A O P, ESPACIO (fuego derecha), M (fuego izquierda), H (pausa). Kempston si está.
read_input:
        ld a,(joy)
        ld (joy_prev),a
        ld c,0
        ld a,0FBh            ; Q W E R T
        in a,(0FEh)
        rra
        jr c,.n1
        set IN_UP,c
.n1:     ld a,0FDh            ; A S D F G
        in a,(0FEh)
        rra
        jr c,.n2
        set IN_DOWN,c
.n2:     ld a,0DFh            ; P O I U Y
        in a,(0FEh)
        rra
        jr c,.n3
        set IN_RIGHT,c
.n3:     rra
        jr c,.n4
        set IN_LEFT,c
.n4:     ld a,7Fh             ; ESPACIO SS M N B
        in a,(0FEh)
        rra
        jr c,.n5
        set IN_FIRE,c
.n5:     rra
        rra
        jr c,.n6
        set IN_FIRE2,c
.n6:     ld a,0BFh            ; ENTER L K J H
        in a,(0FEh)
        bit 4,a
        jr nz,.n7
        set IN_ESC,c
.n7:     ld a,(kemp_ok)
        or a
        jr z,.n8
        in a,(1Fh)
        ld b,a
        and 1Fh
        jr z,.n8
        bit 0,b
        jr z,.k1
        set IN_RIGHT,c
.k1:    bit 1,b
        jr z,.k2
        set IN_LEFT,c
.k2:    bit 2,b
        jr z,.k3
        set IN_DOWN,c
.k3:    bit 3,b
        jr z,.k4
        set IN_UP,c
.k4:    bit 4,b
        jr z,.n8
        set IN_FIRE,c
.n8:     ld a,c
        ld (joy),a
        ld b,a
        ld a,(joy_prev)
        cpl
        and b
        ld (joy_new),a
        ret

; Kempston: sin interfaz, el puerto 1Fh devuelve lo que lee la ULA (bus flotante) o FFh.
; Para que esa basura tenga siempre bits altos, se llena la pantalla con FFh y atributos 40h
; (negro sobre negro) mientras se prueba durante más de un cuadro.
kemp_detect:
        ld hl,4000h
        ld de,4001h
        ld bc,1800h-1
        ld (hl),0FFh
        ldir
        ld hl,5800h
        ld de,5801h
        ld bc,767
        ld (hl),40h
        ldir
        xor a
        ld (kemp_ok),a
        ld (fbus_ok),a
        ; ¿hay bus flotante? (48K y 128K; el +2A/+3 no): algún valor distinto de FFh en el puerto FFh
        ld bc,1800
.f:     in a,(0FFh)
        inc a
        jr nz,.fy
        dec bc
        ld a,b
        or c
        jr nz,.f
        jr .k
.fy:    ld a,1
        ld (fbus_ok),a
.k:     ld bc,1800
.l:     in a,(1Fh)
        and 0E0h
        jr nz,.no
        dec bc
        ld a,b
        or c
        jr nz,.l
        ld a,1
        ld (kemp_ok),a
.no:    xor a
        jp zx_cls

; ---------------------------------------------------------------- sonido de beeper troceado
; Un trozo por cuadro dibujado (25 por segundo), de como mucho ~2600 T: el juego no se para.
; Prioridades: uno nuevo con más prioridad corta al que suena y este pasa a la espera; uno con
; menos prioridad espera su turno (caduca a los 8 trozos). El mismo efecto no se repite antes
; de 3 trozos (los disparos seguidos no se amontonan).
sfx_play:
        push hl
        push de
        push bc
        ld c,a
        ld e,a
        ld d,0
        ld hl,sfx_prio
        add hl,de
        ld b,(hl)            ; prioridad nueva
        ld a,(s_on)
        or a
        jr z,.start
        ld a,(s_id)
        cp c
        jr nz,.cmp
        ld a,(s_age)
        cp 3
        jr c,.out
        jr .start
.cmp:   ld a,(s_pri)
        cp b
        jr z,.start
        jr c,.pre
        ; menos prioridad que el que suena: a la espera
        ld a,(p_on)
        or a
        jr z,.pend
        ld a,(p_pri)
        cp b
        jr z,.pend
        jr nc,.out
.pend:  call .ptr
        ld (p_ptr),hl
        ld a,b
        ld (p_pri),a
        ld a,8
        ld (p_t),a
        ld a,1
        ld (p_on),a
        jr .out
.pre:   ; el que suena pasa a la espera si es más importante que el que espera
        ld a,(p_on)
        or a
        jr z,.mv
        ld a,(p_pri)
        ld e,a
        ld a,(s_pri)
        cp e
        jr c,.start
.mv:    ld hl,(s_ptr)
        ld (p_ptr),hl
        ld a,(s_pri)
        ld (p_pri),a
        ld a,8
        ld (p_t),a
        ld a,1
        ld (p_on),a
.start: call .ptr
        ld (s_ptr),hl
        ld a,b
        ld (s_pri),a
        ld a,c
        ld (s_id),a
        xor a
        ld (s_age),a
        inc a
        ld (s_on),a
.out:   pop bc
        pop de
        pop hl
        ret
; HL = datos del efecto C
.ptr:   ld l,c
        ld h,0
        add hl,hl
        ld de,sfx_table
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret

; Toca el trozo que toque. Se llama una vez por vuelta del bucle principal.
sfx_frame:
        ld a,(p_on)
        or a
        jr z,.x
        ld hl,p_t
        dec (hl)
        jr nz,.x
        xor a
        ld (p_on),a
.x:     ld a,(s_on)
        or a
        jr nz,.play
        ld a,(p_on)
        or a
        ret z
        xor a
        ld (p_on),a
        ld hl,(p_ptr)
        ld (s_ptr),hl
        ld a,(p_pri)
        ld (s_pri),a
        ld a,0FFh
        ld (s_id),a
        xor a
        ld (s_age),a
        inc a
        ld (s_on),a
.play:  ld hl,(s_ptr)
        ld a,(hl)
        cp 0FFh
        jr nz,.ch
        xor a
        ld (s_on),a
        ret
.ch:    ld c,a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (s_ptr),hl
        ld hl,s_age
        inc (hl)
        ld a,c
        and 7Fh
        ret z
        ld b,a
        bit 7,c
        jr nz,noise
; B semiciclos de DE vueltas de espera (26 T cada una).
tone:   ld a,(beep_lvl)
        ld c,a
.h:     ld a,c
        xor 10h
        ld c,a
        out (0FEh),a
        ld h,d
        ld l,e
.d:     dec hl
        ld a,h
        or l
        jr nz,.d
        djnz .h
        ld a,c
        ld (beep_lvl),a
        ret
noise:  ld a,(beep_lvl)
        ld c,a
.h:     ld a,r
        xor l
        and 10h
        xor c
        ld c,a
        out (0FEh),a
        ld h,d
        ld l,e
.d:     dec hl
        ld a,h
        or l
        jr nz,.d
        djnz .h
        ld a,c
        ld (beep_lvl),a
        ret

; Música: en el Spectrum no hay música durante el juego. Los jingles de fase superada y
; fin de partida van como efectos (con su prioridad); título y victoria se tocan aparte.
mus_play:
        cp MUS_CLEAR
        ld c,SFX_CLEAR
        jr z,.s
        cp MUS_GAMEOVER
        ret nz
        ld c,SFX_GAMEOVER
.s:     ld a,c
        jp sfx_play
mus_stop:
        xor a
        ld (s_on),a
        ld (p_on),a
        ret

; Melodía bloqueante (título y victoria): HL = notas (N, semiciclos) terminadas en FFFFh.
; Se puede cortar con disparo (devuelve C) mientras está en el título.
play_tune:
.n:     ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,e
        and d
        inc a
        ret z                ; NC: terminada
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        call play_note
        pop hl
        ret c
        jr .n
; DE = N (0 = silencio), BC = semiciclos (o trozos de ~2000 T si es silencio)
play_note:
        ld (pn_n),de
.l:     ld a,b
        or c
        ret z
        ; trozo de hasta 32 semiciclos y mirar el teclado
        ld a,b
        or a
        jr nz,.big
        ld a,c
        cp 32
        jr c,.sm
.big:   ld a,32
.sm:    ld (pn_k),a
        push bc
        ld b,a
        ld de,(pn_n)
        ld a,d
        or e
        jr nz,.t
.q:     ld de,75             ; ~2000 T de silencio
.qd:    dec de
        ld a,d
        or e
        jr nz,.qd
        djnz .q
        jr .c
.t:     call tone
.c:     ld a,(game_state)
        or a
        jr nz,.ni
        call title_input
        jr nc,.ni
        pop bc
        scf
        ret
.ni:    pop bc
        ld a,(pn_k)
        ld e,a
        ld a,c
        sub e
        ld c,a
        jr nc,.l
        dec b
        jr .l

; ---------------------------------------------------------------- pantalla y textos
; Borra la pantalla y pone los atributos a A.
zx_cls: push af
        ld hl,4000h
        ld de,4001h
        ld bc,1800h-1
        ld (hl),0
        ldir
        pop af
        ld hl,5800h
        ld de,5801h
        ld bc,767
        ld (hl),a
        ldir
        ret

; HL = primera celda de atributos, B = filas, C = columnas, A = valor.
attr_box:
.r:     push bc
        push hl
        ld b,c
.c:     ld (hl),a
        inc hl
        djnz .c
        pop hl
        ld de,32
        add hl,de
        pop bc
        djnz .r
        ret

; Celda de pantalla de la fila D, columna E -> HL. Destruye A.
scr_cell:
        ld a,d
        and 18h
        or 40h
        ld h,a
        ld a,d
        and 7
        rrca
        rrca
        rrca
        or e
        ld l,a
        ret

; Copia 8 bytes de BC a la celda (D, E). Conserva DE.
put_gfx:
        call scr_cell
        push de
        ld e,8
.g:     ld a,(bc)
        ld (hl),a
        inc bc
        inc h
        dec e
        jr nz,.g
        pop de
        ret

; Glifo A (tile común 0-63) en (D, E). Conserva DE.
put_glyph:
        push hl
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,zx_common
        add hl,bc
        ld b,h
        ld c,l
        call put_gfx
        pop hl
        ret

; HL = texto (FFh al final), D = fila, E = columna.
print_at:
.l:     ld a,(hl)
        cp 0FFh
        ret z
        call put_glyph
        inc hl
        inc e
        jr .l

; HL = texto, B = fila: centrado.
print_center:
        push hl
        push bc
        call strlen
        pop bc
        pop hl
        ld c,a
        ld a,32
        sub c
        srl a
        ld e,a
        ld d,b
        jr print_at

; HL = puntuación BCD (3 bytes, puntos/10), D = fila, E = columna: 7 cifras.
print_score:
        ld b,3
.l:     ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        and 0Fh
        add a,FONT_BASE+1
        push bc
        call put_glyph
        pop bc
        inc e
        ld a,(hl)
        and 0Fh
        add a,FONT_BASE+1
        push bc
        call put_glyph
        pop bc
        inc e
        inc hl
        djnz .l
        ld a,FONT_BASE+1
        jp put_glyph

; Logotipo: HL = mapa, D/E = fila/columna, B = filas, C = columnas.
draw_logo:
.r:     push bc
        push de
        ld b,c
.c:     ld a,(hl)
        push hl
        push bc
        cp 64
        jr nc,.lg
        call put_glyph
        jr .n
.lg:    sub 64
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,logo_gfx
        add hl,bc
        ld b,h
        ld c,l
        call put_gfx
.n:     pop bc
        pop hl
        inc hl
        inc e
        djnz .c
        pop de
        inc d
        pop bc
        djnz .r
        ret

; ---------------------------------------------------------------- marcador (centrado como en MSX)
hud_draw:
        ld a,(hud_dirty)
        or a
        ret z
        xor a
        ld (hud_dirty),a
        ld hl,str_h_pts
        ld de,0104h
        call print_at
        ld hl,score
        ld de,0108h
        call print_score
        ld hl,str_h_hi
        ld de,0112h
        call print_at
        ld hl,hiscore
        ld de,0115h
        call print_score
        ld hl,str_h_vid
        ld de,1603h
        call print_at
        ld de,1609h
        ld a,(lives)
        call .digit
        ld hl,str_h_arma
        ld de,160Ch
        call print_at
        ld de,1611h
        ld a,(weapon)
        call .digit
        ld hl,str_h_fase
        ld de,1614h
        call print_at
        ld de,1619h
        ld a,(phase)
        call .digit
        ld de,161Bh
        ld a,(shield)
        or a
        ld a,FONT_BASE
        jr z,.sh
        ld a,FONT_BASE+29    ; "S"
.sh:    call put_glyph
        ld de,161Ch
        ld a,(has_missile)
        or a
        ld a,FONT_BASE
        jr z,.ms
        ld a,FONT_BASE+23    ; "M"
.ms:    jp put_glyph
.digit: add a,FONT_BASE+1
        jp put_glyph
