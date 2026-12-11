; ================================================================
;  UNIDAD ZERO - ZX Spectrum 48K
;  2026 Tony C. Ware
;  Misma lógica que la versión MSX (src/core); esta capa pone pantalla,
;  scroll fino de 2 píxeles, sprites por software, beeper troceado y entrada.
; ================================================================
ZX          equ 1
TIMING      equ 0               ; marcas de tiempo para el emulador de pruebas (0 en la versión final)
STARS       equ 0
        include "../const.inc"

STACK_TOP   equ 0FDFCh
DIRTY_MAX   equ 32              ; rectángulos a restaurar
OVL_MAX     equ 12              ; rectángulos de textos/disparos
PF_TOP      equ 24              ; primera línea de pantalla del área de juego
PF_BOT      equ 168             ; primera línea por debajo
ATTR_MARK   equ 01h             ; atributo de la fila 21 (vacía): marca para el bus flotante
FINE_MASK   equ 4               ; scroll fino de 2 píxeles (de 4 si vamos justos de tiempo)

; ---------------------------------------------------------------- datos fríos (memoria contenida)
        org 5E00h
cold_start:
        include "../zx_data.inc"
cold_end:
        assert cold_end <= 9000h

; ---------------------------------------------------------------- código
        org cold_end
code_start:
entry:  di
        ld sp,STACK_TOP
        ; tabla de IM 2: 257 bytes FDh en FE00h -> salto en FDFDh
        ld hl,0FE00h
        ld de,0FE01h
        ld bc,256
        ld (hl),0FDh
        ldir
        ld a,0C3h
        ld (0FDFDh),a
        ld hl,isr
        ld (0FDFEh),hl
        ld a,0FEh
        ld i,a
        im 2
        ld hl,ram_start
        ld bc,zx_ram_end-ram_start
        xor a
        call memset
        ld hl,low_ram
        ld bc,low_ram_end-low_ram
        xor a
        call memset
        ld hl,top_ram
        ld bc,top_ram_end-top_ram
        xor a
        call memset
        call zx_tables
        ld hl,1234h
        ld (seed),hl
        ld hl,score_init
        ld de,hiscore
        ld bc,3
        ldir
        call kemp_detect
        xor a
        out (0FEh),a
        ei
        call title_init
; ---------------------------------------------------------------- bucle principal (25 Hz)
; Cada vuelta: espera a que pasen 2 cuadros, dibuja, ejecuta 2 pasos de lógica y un trozo de sonido.
main_loop:
        ; si al acabar la vuelta ya han pasado los 2 cuadros, vamos justos: unas cuantas
        ; vueltas con scroll de 4 píxeles (menos trabajo) antes de volver al de 2
        ld a,(vbl)
        cp 2
        ld hl,degrade
        jr c,.ok2
        ld (hl),12
        jr .w
.ok2:   ld a,(hl)
        or a
        jr z,.w
        dec (hl)
.w:     ld a,(vbl)
        cp 2
        jr nc,.go
        halt
        jr .w
.go:    ; tantos pasos de lógica como cuadros hayan pasado (2 normalmente; 3 o 4 si la
        ; vuelta anterior se alargó): el juego va siempre a 50 pasos por segundo
        cp 5
        jr c,.n
        ld a,4
.n:     ld (nticks),a
        cp 3
        jr c,.ok
        ld hl,(late_frames)
        inc hl
        ld (late_frames),hl
.ok:    xor a
        ld (vbl),a
        if TIMING
        ld a,1
        out (0FFh),a
        endif
        ; lógica y sonido primero (el haz está arriba)...
        ld a,(nticks)
.tk:    push af
        call tick
        pop af
        dec a
        jr nz,.tk
        if TIMING
        ld a,2
        out (0FFh),a
        endif
        call sfx_frame
        ld a,(game_state)
        or a
        jr z,main_loop
        cp GS_VICTORY
        jr nc,main_loop
        ; ...preparar el cuadro y esperar a que el haz pase el área de juego: el fondo se
        ; desplaza mientras se dibujan el borde de abajo y el de arriba (sin cortes ni saltos)
        call render_prep
        if TIMING
        ld a,(rmode)
        add a,10
        out (0FFh),a
        ld a,(fine)
        add a,20
        out (0FFh),a
        ld a,(spr_n)
        add a,30
        out (0FFh),a
        ld a,3
        out (0FFh),a
        endif
        call wait_beam
        if TIMING
        ld a,4
        out (0FFh),a
        endif
        call render_draw
        if TIMING
        ld a,5
        out (0FFh),a
        endif
        jp main_loop

; Espera a que la ULA lea la fila de atributos de marca (fila 21, justo bajo el área de
; juego) por el bus flotante del 48K; si llega antes la interrupción (o no hay bus flotante),
; sigue sin esperar.
wait_beam:
        ld a,(fbus_ok)
        or a
        ret z
.l:     ld a,(vbl)
        or a
        ret nz
        in a,(0FFh)
        cp ATTR_MARK
        jr nz,.l
        ret

tick:   ld hl,(frame_cnt)
        inc hl
        ld (frame_cnt),hl
        call read_input
        ld a,(game_state)
        add a,a
        ld e,a
        ld d,0
        ld hl,state_code
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        jp (hl)
state_code: dw st_title,st_play,st_play,st_clear,st_over,st_victory
        align 8
bitm:   db 80h,40h,20h,10h,08h,04h,02h,01h
score_init: db 00h,50h,00h

isr:    push af
        ld a,(vbl)
        inc a
        ld (vbl),a
        pop af
        ei
        reti

; Tablas fijas: direcciones de pantalla por línea, por fila del área de juego y listas de columnas.
zx_tables:
        ld b,0
.r:     ld a,b
        add a,3
        ld c,a               ; fila de pantalla
        ld h,ROWPG_H
        ld a,b
        add a,RP_SCH
        ld l,a
        ld a,c
        and 18h
        or 40h
        ld (hl),a
        ld a,b
        add a,RP_SCL
        ld l,a
        ld a,c
        and 7
        rrca
        rrca
        rrca
        ld (hl),a
        ld a,b
        add a,RP_AL
        ld l,a
        ld a,c
        and 7
        rrca
        rrca
        rrca
        ld (hl),a
        ld a,b
        add a,RP_AH
        ld l,a
        ld a,c
        rrca
        rrca
        rrca
        and 1Fh
        add a,58h
        ld (hl),a
        ; sombra y anillo de la fila
        ld l,b
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        push hl
        ld de,shadow2
        add hl,de
        ex de,hl
        ld h,ROWPG_H
        ld a,b
        add a,RP_SHL
        ld l,a
        ld (hl),e
        add a,RP_SHH-RP_SHL
        ld l,a
        ld (hl),d
        pop hl
        ld de,nt_buf
        add hl,de
        ex de,hl
        ld h,VPG_H
        ld a,b
        add a,VP_NL
        ld l,a
        ld (hl),e
        add a,VP_NH-VP_NL
        ld l,a
        ld (hl),d
        inc b
        ld a,b
        cp ROWS
        jr nz,.r
        ; gráfico de cada par: (v&7)*32 y pairbuf/256 + v/8
        ld b,0
.v:     ld h,VPG_H
        ld l,b
        ld a,b
        and 7
        rrca
        rrca
        rrca
        ld (hl),a
        ld a,b
        rrca
        rrca
        rrca
        and 1Fh
        add a,PAIRBUF_H
        set 6,l
        ld (hl),a
        inc b
        ld a,b
        cp 64
        jr nz,.v
        ; punteros de las listas de columnas
        ld hl,colrows
        ld de,colptr
        ld b,32
.c:     ld a,l
        ld (de),a
        inc de
        ld a,h
        ld (de),a
        inc de
        push bc
        ld bc,COLSTRIDE
        add hl,bc
        pop bc
        djnz .c
        ret

; ---------------------------------------------------------------- ganchos del flujo común
lay_phase_begin:
        call mus_stop
        xor a
        jp zx_cls

; Tablas de la fase: gráficos en RAM, tiles rápidos, pares desplazados.
lay_phase_gfx:
        ; punteros zph (atributos, tiles rápidos, pares)
        ld a,(phase)
        dec a
        ld e,a
        add a,a
        add a,e
        add a,a              ; *6
        ld e,a
        ld d,0
        ld hl,zph_tab
        add hl,de
        ld de,zph_attr
        ld bc,6
        ldir
        ; gráficos de la fase -> phgfx
        ld a,(tmp16)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld b,h
        ld c,l
        ld hl,(ph_pat)
        ld de,phgfx
        ldir
        ; gráficos y rojo del jefe
        ld hl,cen_gfx
        ld de,cen_zones
        ld a,(phase)
        cp 5
        jr nz,.cg
        ld hl,tit_gfx
        ld de,tit_zones
.cg:    ld (boss_gfx),hl
        ld (boss_zones),de
        ; colores de las filas
        ld hl,(zph_attr)
        ld de,rowpg+RP_ATR
        ld bc,ROWS
        ldir
        ; TGL/TGH: dirección del gráfico de cada tile
        ld c,0
.tg:    ld a,c
        cp 64
        jr nc,.t1
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,zx_common
        jr .t3
.t1:    cp 128
        jr nc,.t2
        sub 64
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,phgfx
        jr .t3
.t2:    sub 128
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,(boss_gfx)
.t3:    add hl,de
        ex de,hl
        ld l,c
        ld h,TGL_H
        ld (hl),e
        inc h
        ld (hl),d
        inc c
        jr nz,.tg
        ; KMB (k): 0Fh = vía lenta
        ld hl,kmb_page
        ld de,kmb_page+1
        ld bc,255
        ld (hl),0Fh
        ldir
        ld hl,pt_page
        ld de,pt_page+1
        ld bc,255
        ld (hl),0FFh
        ldir
        xor a
        ld (kmb_page),a
        ld hl,(zph_ktab)
        ld b,(hl)
        inc hl
        ld c,1
.k:     ld a,b
        or a
        jr z,.kd
        ld e,(hl)
        ld d,KMB_H
        ld a,c
        ld (de),a
        inc hl
        inc c
        dec b
        jr .k
.kd:    xor a
        jp pairs_build

lay_phase_show:
        ; atributos: marcador en blanco, área de juego por filas con las columnas 0 y 31 ocultas
        ld a,47h
        call zx_cls
        ld b,0
.r:     ld h,ROWPG_H
        ld a,b
        add a,RP_AL
        ld l,a
        ld e,(hl)
        add a,RP_AH-RP_AL
        ld l,a
        ld d,(hl)
        add a,RP_ATR-RP_AH
        ld l,a
        ld a,(hl)
        ex de,hl
        ld (hl),0
        inc hl
        ld c,30
.r2:    ld (hl),a
        inc hl
        dec c
        jr nz,.r2
        ld (hl),0
        inc b
        ld a,b
        cp ROWS
        jr nz,.r
        ld hl,5800h+21*32
        ld de,5800h+21*32+1
        ld bc,31
        ld (hl),ATTR_MARK
        ldir
        xor a
        ld (last_scroll),a
        ld (old_n),a
        ld (new_n),a
        ld (arena_on),a
        ld (flash_t),a
        inc a
        ld (ma_c0),a
        ld (rc_lo),a
        ld a,30
        ld (ma_n),a
        inc a
        ld (rc_hi),a
        ld a,1
        ld (hud_dirty),a
        call render_prep
        jp render_draw

lay_frame:
        ret

; ---------------------------------------------------------------- título
title_init:
        xor a
        ld (game_state),a
        ld (paused),a
        call mus_stop
        ld a,47h
        call zx_cls
        ; récord en rojo y centrado: "HI 0050000" (10 columnas -> columna 11)
        ld hl,5800h
        ld de,5801h
        ld bc,31
        ld (hl),42h
        ldir
        ld hl,str_h_hi
        ld de,000Bh
        call print_at
        ld hl,hiscore
        ld de,000Eh
        call print_score
        ; logotipo: UNIDAD (12x2) en la fila 2, ZERO (8x2) en la fila 4
        ld hl,logo0_map
        ld de,020Ah
        ld bc,2*256+LOGO0_W
        call draw_logo
        ld hl,logo1_map
        ld de,040Ch
        ld bc,2*256+LOGO1_W
        call draw_logo
        ld hl,5800h+2*32+10
        ld bc,2*256+12
        ld a,46h
        call attr_box
        ld hl,5800h+4*32+12
        ld bc,2*256+8
        ld a,42h
        call attr_box
        ld hl,str_title1
        ld b,7
        call print_center
        ld hl,str_ctrl1
        ld b,9
        call print_center
        ld hl,str_fd
        ld b,11
        call print_center
        ld hl,str_fd1
        ld b,12
        call print_center
        ld hl,str_fi
        ld b,14
        call print_center
        ld hl,str_fi1
        ld b,15
        call print_center
        ld hl,str_ctrl4
        ld b,17
        call print_center
        ld hl,str_diff
        ld de,1305h
        call print_at
        call title_diff
        ld hl,str_press
        ld b,21
        call print_center
        ld hl,str_copy
        ld b,23
        call print_center
        ; el robot junto al logotipo
        ld c,40
        ld e,24
        call spr_plain
        ; la melodía del título suena una vez al llegar (se puede cortar con disparo)
        ld hl,ztune_TITLE
        call play_tune
        jr c,.start
.p:     halt
        call title_input
        jr nc,.p
.start: jp new_game

; Devuelve C si hay que empezar. Cambia la dificultad con izquierda/derecha.
title_input:
        call read_input
        ld a,(joy_new)
        and (1<<IN_LEFT)|(1<<IN_RIGHT)
        jr z,.nd
        ld a,(difficulty)
        xor 1
        ld (difficulty),a
        call title_diff
.nd:    ld a,(joy_new)
        and (1<<IN_FIRE)|(1<<IN_FIRE2)
        ret z
        scf
        ret

title_diff:
        ld hl,str_normal
        ld a,(difficulty)
        or a
        jr z,.n
        ld hl,str_expert
.n:     ld de,1311h
        jp print_at

st_title:
        ret

; ---------------------------------------------------------------- victoria
victory:
        call update_hiscore
        ld a,GS_VICTORY
        ld (game_state),a
        ld a,47h
        call zx_cls
        ld hl,str_v1
        ld b,4
        call print_center
        ld hl,str_v2
        ld b,7
        call print_center
        ld hl,str_v3
        ld b,9
        call print_center
        ld hl,str_v4
        ld b,11
        call print_center
        ld hl,str_puntos      ; "PUNTOS 0012300": 14 columnas -> columna 9
        ld de,0E09h
        call print_at
        ld hl,score
        ld de,0E10h
        call print_score
        ld hl,str_v5
        ld b,17
        call print_center
        ld hl,str_copy
        ld b,21
        call print_center
        ld c,120
        ld e,19*8
        jp spr_plain

st_victory:
        ld hl,ztune_VICTORY
        call play_tune
.w:     halt
        call read_input
        ld a,(joy_new)
        and (1<<IN_FIRE)|(1<<IN_FIRE2)
        jr z,.w
        jp title_init

        include "zx_render.asm"
        include "zx_sprites.asm"
        include "zx_io.asm"
        include "../zx_boss_geo.inc"
        include "../core/flow.asm"
        include "../core/game.asm"
        include "../core/boss.asm"
        include "../zx_text.inc"
        include "../zx_sound.inc"
        include "../zx_hot.inc"
code_end:

; ---------------------------------------------------------------- RAM
        align 256
RAM_ORG     equ $
        include "../ram.inc"
        include "zx_ram.inc"
