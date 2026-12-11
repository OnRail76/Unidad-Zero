; ================================================================ capa CPC: entrada, sonido, textos y marcador

; ---------------------------------------------------------------- sonido (envoltorios: la interrupción toca el PSG)
mus_play:
        di
        ld bc,7FC5h          ; la música está en el banco 5 (4000h)
        out (c),c
        call mus_play_
        ld bc,7FC4h
        out (c),c
        ei
        ret
; Las variables del reproductor viven en el banco 5, junto a la música: todo acceso
; a ellas se hace con el banco 5 puesto en 4000h (igual que en la interrupción).
mus_stop:
        di
        ld bc,7FC5h
        out (c),c
        call mus_stop_
        ld bc,7FC4h
        out (c),c
        ei
        ret
sfx_play:
        di
        push bc
        push de
        push hl
        ld bc,7FC5h
        out (c),c
        call sfx_play_
        ld bc,7FC4h
        out (c),c
        pop hl
        pop de
        pop bc
        ei
        ret

; ---------------------------------------------------------------- teclado y joystick
; Fila B del teclado -> A (bits a 0 = pulsada). Con las interrupciones cortadas.
kb_row:
        ld a,b
        push bc
        ld bc,0F40Eh         ; registro 14 del PSG
        out (c),c
        ld bc,0F6C0h
        out (c),c
        ld c,0
        out (c),c
        ld bc,0F792h         ; puerto A del PPI en entrada
        out (c),c
        ld b,0F6h
        or 40h
        out (c),a            ; leer la fila
        ld b,0F4h
        in a,(c)
        ld bc,0F782h
        out (c),c
        ld bc,0F600h
        out (c),c
        pop bc
        ret

; Teclas: Q A O P o cursores o joystick; ESPACIO o botón 1 (derecha), M o botón 2 (izquierda); H o ESC (pausa).
read_input:
        ld a,(joy)
        ld (joy_prev),a
        if ORACLE
        ld hl,(frame_cnt)    ; pruebas: mandos pseudoaleatorios según el paso de juego
        ld a,l
        and 15
        jr nz,.ok
        ld hl,(or_seed)
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,3619
        add hl,de
        ld (or_seed),hl
        ld a,h
        and 15
        ld e,a
        ld d,0
        ld hl,or_keys
        add hl,de
        ld a,(hl)
        ld (or_in),a
.ok:    ld a,(or_in)
        jp .k8x
        endif
        di
        ld b,9               ; joystick
        call kb_row
        cpl
        ld d,a
        and 0Fh              ; arriba, abajo, izquierda, derecha = IN_UP..IN_RIGHT
        ld c,a
        ld a,d
        bit 5,a
        jr z,.j1
        set IN_FIRE,c
.j1:    bit 4,a
        jr z,.j2
        set IN_FIRE2,c
.j2:    ld b,0               ; cursores: arriba (0), derecha (1), abajo (2)
        call kb_row
        cpl
        bit 0,a
        jr z,.c1
        set IN_UP,c
.c1:    bit 1,a
        jr z,.c2
        set IN_RIGHT,c
.c2:    bit 2,a
        jr z,.c3
        set IN_DOWN,c
.c3:    ld b,1               ; cursor izquierda (0)
        call kb_row
        rra
        jr c,.c4
        set IN_LEFT,c
.c4:    ld b,3               ; P (3)
        call kb_row
        bit 3,a
        jr nz,.k1
        set IN_RIGHT,c
.k1:    ld b,4               ; O (2), M (6)
        call kb_row
        bit 2,a
        jr nz,.k2
        set IN_LEFT,c
.k2:    bit 6,a
        jr nz,.k3
        set IN_FIRE2,c
.k3:    ld b,5               ; H (4), ESPACIO (7)
        call kb_row
        bit 4,a
        jr nz,.k4
        set IN_ESC,c
.k4:    bit 7,a
        jr nz,.k5
        set IN_FIRE,c
.k5:    ld b,8               ; ESC (2), Q (3), A (5)
        call kb_row
        bit 2,a
        jr nz,.k6
        set IN_ESC,c
.k6:    bit 3,a
        jr nz,.k7
        set IN_UP,c
.k7:    bit 5,a
        jr nz,.k8
        set IN_DOWN,c
.k8:    ei
        ld a,c
.k8x:
        ld (joy),a
        ld b,a
        ld a,(joy_prev)
        cpl
        and b
        ld (joy_new),a
        ret
        if ORACLE
or_keys: db 10h,11h,12h,14h,18h,15h,16h,19h,1Ah,00h,01h,02h,04h,08h,10h,30h
        endif

; ---------------------------------------------------------------- paleta
; Plumas 0-11 fijas, 12-15 de la fase actual, borde negro.
pal_phase:
        ld hl,pal_fixed
        ld c,0
        ld b,12
.f:     call pal_set
        inc hl
        inc c
        djnz .f
        ld a,(phase)
        or a
        jr nz,.p
        inc a
.p:     dec a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,phase_pens
        add hl,de
        ld b,4
.q:     call pal_set
        inc hl
        inc c
        djnz .q
        ld c,10h
        ld hl,pal_black
        ; sigue
; C = pluma (10h = borde), (HL) = color hardware. Conserva todo menos A.
pal_set:
        push bc
        ld b,7Fh
        out (c),c
        ld a,(hl)
        out (c),a
        pop bc
        ret
pal_black: db 54h

; C = pluma, A = número de color del firmware (0-26).
pal_fw:
        push hl
        push de
        ld e,a
        ld d,0
        ld hl,fw2hw
        add hl,de
        call pal_set
        pop de
        pop hl
        ret

; ---------------------------------------------------------------- pantalla
; Borra toda la página de pantalla (con el scroll por hardware los huecos también se ven).
cpc_cls:
        ld a,(page_h)
        ld h,a
        ld l,0
        ld d,a
        ld e,1
        ld bc,3FFFh
        ld (hl),0
        ldir
        ret

; D = fila de pantalla (0-23), E = columna (0-31) -> HL = dirección de la primera línea,
; contando con el desplazamiento del CRTC (sbase, en bytes; la memoria de cada línea da la vuelta
; cada 2 KB). Conserva BC, DE.
scr_addr:
        push de
        ld a,d
        rrca
        rrca
        ld l,a
        and 3Fh
        ld h,a
        ld a,l
        and 0C0h
        ld l,a               ; HL = fila*64
        ld a,e
        add a,a
        add a,l
        ld l,a
        jr nc,.a
        inc h
.a:     ld de,(sbase)
        add hl,de
        ld a,h
        and 7
        ld h,a
        ld a,(page_h)
        or h
        ld h,a
        pop de
        ret

; Escribe la base en el CRTC (R12/R13): página C000h, desplazamiento sbase/2 (efecto en el cuadro siguiente).
crtc_base:
        ld hl,(sbase)
        srl h
        rr l
        ld a,(page_h)
        rrca
        rrca
        and 30h
        ld c,a
        ld a,h
        and 3
        or c
        ld bc,0BC0Ch
        out (c),c
        inc b
        out (c),a
        dec b
        inc c
        out (c),c
        inc b
        out (c),l
        ret

; DE = gráficos de un tile (16 bytes), HL = pantalla. Escribe la columna izquierda y la derecha.
put_tile16:
        call strip
        inc l
; 8 bytes de (DE) en la columna HL, en orden de Gray (0,1,3,2,6,7,5,4). Deja H como estaba.
strip:
        ld a,(de)
        ld (hl),a
        inc e
        set 3,h
        ld a,(de)
        ld (hl),a
        inc e
        set 4,h
        ld a,(de)
        ld (hl),a
        inc e
        res 3,h
        ld a,(de)
        ld (hl),a
        inc e
        set 5,h
        ld a,(de)
        ld (hl),a
        inc e
        set 3,h
        ld a,(de)
        ld (hl),a
        inc e
        res 4,h
        ld a,(de)
        ld (hl),a
        inc e
        res 3,h
        ld a,(de)
        ld (hl),a
        inc e
        res 5,h
        ret

; Lo mismo pasando cada byte por la tabla de color (página en txt_page). Destruye BC.
strip_c:
        ld a,(txt_page)
        ld b,a
        ld a,(de)
        ld c,a
        ld a,(bc)
        ld (hl),a
        inc e
        set 3,h
        ld a,(de)
        ld c,a
        ld a,(bc)
        ld (hl),a
        inc e
        set 4,h
        ld a,(de)
        ld c,a
        ld a,(bc)
        ld (hl),a
        inc e
        res 3,h
        ld a,(de)
        ld c,a
        ld a,(bc)
        ld (hl),a
        inc e
        set 5,h
        ld a,(de)
        ld c,a
        ld a,(bc)
        ld (hl),a
        inc e
        set 3,h
        ld a,(de)
        ld c,a
        ld a,(bc)
        ld (hl),a
        inc e
        res 4,h
        ld a,(de)
        ld c,a
        ld a,(bc)
        ld (hl),a
        inc e
        res 3,h
        ld a,(de)
        ld c,a
        ld a,(bc)
        ld (hl),a
        inc e
        res 5,h
        ret

; A = tile común (0-63), D = fila, E = columna (pantalla). Con color (txt_page).
put_char:
        push de
        push hl
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        push bc
        ld bc,cpc_common
        add hl,bc
        push hl
        call scr_addr
        pop de
        call strip_c
        inc l
        call strip_c
        pop bc
        pop hl
        pop de
        ret

; HL = texto (FFh al final), D = fila, E = columna.
print_at:
        ld a,(hl)
        cp 0FFh
        ret z
        call put_char
        inc hl
        inc e
        jr print_at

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

; HL = puntuación (3 bytes BCD), D = fila, E = columna: 7 cifras (la última siempre 0).
print_score:
        ld b,3
.l:     ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        call .dig
        ld a,(hl)
        call .dig
        inc hl
        djnz .l
        xor a
.dig:   and 0Fh
        add a,FONT_BASE+1
        call put_char
        inc e
        ret

; ---------------------------------------------------------------- marcador (filas 1 y 22, como en MSX)
hud_draw:
        ld a,(hud_dirty)
        or a
        ret z
        xor a
        ld (hud_dirty),a
        ld (hud_shift),a
        jp hud_full

; Filas 1 y 22 enteras (32 celdas, también los huecos): tras un paso de scroll por hardware.
hud_full:
        ld a,FONT_BASE
        ld hl,hud_line
        ld b,32
.c:     ld (hl),a
        inc hl
        djnz .c
        ld hl,str_h_pts
        ld de,hud_line+4
        call .cp
        ld hl,score
        ld de,hud_line+8
        call .sc
        ld hl,str_h_hi
        ld de,hud_line+18
        call .cp
        ld hl,hiscore
        ld de,hud_line+21
        call .sc
        ld d,1
        ld ix,hud_old1
        call .row
        ld a,FONT_BASE
        ld hl,hud_line
        ld b,32
.c2:    ld (hl),a
        inc hl
        djnz .c2
        ld hl,str_h_vid
        ld de,hud_line+3
        call .cp
        ld a,(lives)
        add a,FONT_BASE+1
        ld (hud_line+9),a
        ld hl,str_h_arma
        ld de,hud_line+12
        call .cp
        ld a,(weapon)
        add a,FONT_BASE+1
        ld (hud_line+17),a
        ld hl,str_h_fase
        ld de,hud_line+20
        call .cp
        ld a,(phase)
        add a,FONT_BASE+1
        ld (hud_line+25),a
        ld a,(shield)
        or a
        jr z,.ns
        ld a,FONT_BASE+29
        ld (hud_line+27),a
.ns:    ld a,(has_missile)
        or a
        jr z,.nm
        ld a,FONT_BASE+23
        ld (hud_line+28),a
.nm:    ld d,22
        ld ix,hud_old22
; Pinta solo las celdas que cambian respecto a lo que hay en pantalla: la línea vieja (IX),
; corrida una celda a la izquierda si acaba de haber un paso de scroll (hud_shift).
.row:   ld e,0
        ld hl,hud_line
.r:     ld a,(hud_shift)
        or a
        ld a,FONT_BASE
        jr z,.ns0
        ld a,e
        cp 31
        ld a,FONT_BASE
        jr z,.cmp
        ld a,(ix+1)
        jr .cmp
.ns0:   ld a,(ix+0)
.cmp:   cp (hl)
        jr z,.same
        ld a,(hl)
        call put_char
.same:  inc hl
        inc ix
        inc e
        ld a,e
        cp 32
        jr nz,.r
        ; la línea nueva pasa a ser la vieja
        push de
        ld de,-32
        add ix,de
        push ix
        pop de
        ld hl,hud_line
        ld bc,32
        ldir
        pop de
        ret
.cp:    ld a,(hl)
        cp 0FFh
        ret z
        ld (de),a
        inc hl
        inc de
        jr .cp
.sc:    ld b,3
.s:     ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        and 0Fh
        add a,FONT_BASE+1
        ld (de),a
        inc de
        ld a,(hl)
        and 0Fh
        add a,FONT_BASE+1
        ld (de),a
        inc de
        inc hl
        djnz .s
        ld a,FONT_BASE+1
        ld (de),a
        ret

; Tablas de color de los textos: identidad y rojo (todo lo que no es pluma 0 pasa a rojo vivo).
txt_tables:
        ld hl,txt_id
        ld b,0
.i:     ld (hl),l
        inc l
        djnz .i
        ld hl,txt_red
.r:     ld a,l
        ld c,0
        and 0AAh
        jr z,.r0
        ld c,RED_P0
.r0:    ld a,l
        and 55h
        jr z,.r1
        ld a,c
        or RED_P1
        ld c,a
.r1:    ld (hl),c
        inc l
        jr nz,.r
        ld a,txt_id/256
        ld (txt_page),a
        ret
; pluma 5 (rojo vivo) en el píxel izquierdo y en el derecho
RED_P0      equ 80h|20h          ; bits 0 y 2 del píxel 0
RED_P1      equ 40h|10h          ; bits 0 y 2 del píxel 1
