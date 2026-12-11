; ================================================================ entrada: teclado + joystick 1
; joy (activos a 1): bit0 arriba, 1 abajo, 2 izquierda, 3 derecha, 4 disparo, 5 disparo 2, 6 ESC

; B = fila. Devuelve A = bits (activos a 0). Destruye A.
kb_row:
        in a,(PPI_C)
        and 0F0h
        or b
        out (PPI_C),a
        in a,(PPI_KB)
        ret

read_input:
        ld a,(joy)
        ld (joy_prev),a
        ld c,0
        ; fila 8: espacio(0) izq(4) arriba(5) abajo(6) der(7)
        ld b,8
        call kb_row
        cpl
        ld d,a
        bit 5,d
        jr z,.k1
        set IN_UP,c
.k1:    bit 6,d
        jr z,.k2
        set IN_DOWN,c
.k2:    bit 4,d
        jr z,.k3
        set IN_LEFT,c
.k3:    bit 7,d
        jr z,.k4
        set IN_RIGHT,c
.k4:    bit 0,d
        jr z,.k5
        set IN_FIRE,c
.k5:    ; fila 4: M (bit 2)
        ld b,4
        call kb_row
        bit 2,a
        jr nz,.k6
        set IN_FIRE2,c
.k6:    ; fila 7: ESC (bit 2)
        ld b,7
        call kb_row
        bit 2,a
        jr nz,.k7
        set IN_ESC,c
.k7:    ; joystick del puerto A por el PSG
        ld a,15
        out (PSG_SEL),a
        ld a,0Fh
        out (PSG_WR),a
        ld a,14
        out (PSG_SEL),a
        in a,(PSG_RD)
        cpl
        and 3Fh
        or c
        ld (joy),a
        ld b,a
        ld a,(joy_prev)
        cpl
        and b
        ld (joy_new),a
        ret
