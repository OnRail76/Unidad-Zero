; ================================================================ VDP (TMS9918A, Screen 2)
; Todas las escrituras dejan 29 ciclos o más entre accesos: válidas con la pantalla encendida.

; B = registro, C = valor. Destruye A.
vdp_reg:
        ld a,c
        out (VDP_C),a
        ld a,b
        or 80h
        out (VDP_C),a
        ret

; HL = dirección de VRAM para escribir. Destruye A.
vdp_waddr:
        ld a,l
        out (VDP_C),a
        ld a,h
        and 3Fh
        or 40h
        out (VDP_C),a
        ret

; HL = dirección, BC = cuenta, E = valor. Destruye A, BC.
vdp_fill:
        call vdp_waddr
.l:     ld a,e
        out (VDP_D),a
        dec bc
        ld a,b
        or c
        jp nz,.l
        ret

; HL = origen, DE = VRAM, BC = cuenta. Destruye A, BC, HL.
vdp_ldir:
        ex de,hl
        call vdp_waddr
        ex de,hl
.l:     ld a,(hl)
        out (VDP_D),a
        inc hl
        dec bc
        ld a,b
        or c
        jp nz,.l
        ret

; Copia a los tres bancos de patrones (o de color si DE >= 2000h).
; HL = origen, DE = dirección en el banco 0, BC = cuenta. Destruye A, BC, DE, HL.
load3:
        ld a,3
.b:     push af
        push hl
        push de
        push bc
        call vdp_ldir
        pop bc
        pop de
        pop hl
        ld a,d
        add a,8
        ld d,a
        pop af
        dec a
        jr nz,.b
        ret

; Igual que load3 pero recolorea la librea (color 11 -> (livery_tmp)).
load3_livery:
        ld a,3
.b:     push af
        push hl
        push de
        push bc
        call vdp_ldir_livery_de
        pop bc
        pop de
        pop hl
        ld a,d
        add a,8
        ld d,a
        pop af
        dec a
        jr nz,.b
        ret

; HL = origen, DE = VRAM, BC = cuenta, color de librea en (livery_tmp).
vdp_ldir_livery_de:
        ex de,hl
        call vdp_waddr
        ex de,hl
.l:     ld a,(hl)
        push bc
        ld b,a
        and 0F0h
        cp 0B0h
        jr nz,.n1
        ld a,(livery_tmp)
        rlca
        rlca
        rlca
        rlca
        ld c,a
        ld a,b
        and 0Fh
        or c
        ld b,a
.n1:    ld a,b
        and 0Fh
        cp 0Bh
        jr nz,.n2
        ld a,b
        and 0F0h
        ld c,a
        ld a,(livery_tmp)
        or c
        ld b,a
.n2:    ld a,b
        out (VDP_D),a
        pop bc
        inc hl
        dec bc
        ld a,b
        or c
        jp nz,.l
        ret

; Vuelca frame_buf al área de juego (576 bytes). Destruye A, B, C, HL.
blit_pf:
        ld hl,NT_PF
        call vdp_waddr
        ld hl,frame_buf
        ld c,VDP_D
        ld b,0
.l1:    outi
        nop
        jp nz,.l1
.l2:    outi
        nop
        jp nz,.l2
        ld b,64
.l3:    outi
        nop
        jp nz,.l3
        ret

; Vuelca sat_buf (128 bytes). Destruye A, B, C, HL.
upload_sat:
        ld hl,VRAM_SAT
        call vdp_waddr
        ld hl,sat_buf
        ld c,VDP_D
        ld b,128
.l:     outi
        nop
        jp nz,.l
        ret

; HL = texto (FFh fin), DE = dirección VRAM. Destruye A, DE, HL.
print_at:
        ex de,hl
        call vdp_waddr
        ex de,hl
.l:     ld a,(hl)
        cp 0FFh
        ret z
        out (VDP_D),a
        inc hl
        nop
        nop
        jr .l

; HL = texto, B = fila de pantalla: lo escribe centrado. Destruye A, BC, DE, HL.
print_center:
        ld c,16
; HL = texto, B = fila, C = columna central.
print_col:
        push hl
        push bc
        call strlen          ; A = longitud
        pop bc
        srl a
        ld e,a
        ld a,c
        sub e
        ld e,a               ; columna inicial
        ld l,b
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld d,0
        add hl,de
        ld de,VRAM_NT
        add hl,de
        ex de,hl             ; DE = VRAM
        pop hl               ; texto
        jp print_at

; Escribe el número BCD de 3 bytes en HL como 6 cifras + "0" final. DE = VRAM.
print_score:
        ex de,hl
        call vdp_waddr
        ex de,hl
        ld a,(digit_base)
        or a
        jr nz,.b
        ld a,FONT_BASE+1
.b:     ld c,a
        ld b,3
.l:     ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        and 0Fh
        add a,c
        out (VDP_D),a
        ld a,(hl)
        and 0Fh
        add a,c
        nop
        out (VDP_D),a
        inc hl
        djnz .l
        ld a,c
        nop
        out (VDP_D),a
        ret

; Espera al retrazado vertical (bit 7 del estado). Cuenta los cuadros que llegan tarde.
wait_vblank:
        in a,(VDP_C)
        and 80h
        jr z,.w
        ld hl,(late_frames)
        inc hl
        ld (late_frames),hl
        ret
.w:     in a,(VDP_C)
        and 80h
        jr z,.w
        ret

vdp_on:
        ld bc,01E2h
        jp vdp_reg
vdp_off:
        ld bc,01A2h
        jp vdp_reg

; Inicializa Screen 2 con sprites 16x16 y borra toda la VRAM.
vdp_init:
        ld hl,vdp_regs
        ld b,0
.r:     ld c,(hl)
        push bc
        call vdp_reg
        pop bc
        inc hl
        inc b
        ld a,b
        cp 8
        jr nz,.r
        ld hl,0
        ld bc,4000h
        ld e,0
        call vdp_fill
        ret
vdp_regs: db 02h,0A2h,06h,0FFh,03h,36h,07h,01h

; Borra la tabla de nombres (cielo) y oculta los sprites.
cls:
        ld hl,VRAM_NT
        ld bc,768
        ld e,0
        call vdp_fill
        ld hl,sat_buf
        ld (hl),208
        ld de,sat_buf+1
        ld bc,127
        ldir
        call upload_sat
        ret

; Carga los tiles comunes (0-63) en los tres bancos.
load_common:
        ld hl,common_pat
        ld de,VRAM_PT
        ld bc,512
        call load3
        ld hl,common_col
        ld de,VRAM_CT
        ld bc,512
        call load3
        ret

; Sprites 16x16.
load_sprites:
        ld hl,spr_pat
        ld de,VRAM_SPT
        ld bc,SPR_COUNT*32
        jp vdp_ldir
