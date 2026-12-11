; ================================================================
;  UNIDAD ZERO - MSX1 (cartucho de 32 KB)
;  2026 Tony C. Ware
; ================================================================
ZX          equ 0
        include "const.inc"

        org 4000h
rom_start:
        db "AB"
        dw init
        dw 0,0,0
        ds 6,0

init:   di
        im 1
        ld sp,0F380h
        ; página 2 (8000h-BFFFh) en el mismo slot que la página 1
        call 0138h           ; RSLREG
        rrca
        rrca
        and 3
        ld c,a
        ld b,0
        ld hl,0FCC1h         ; EXPTBL
        add hl,bc
        ld a,(hl)
        and 80h
        or c
        ld c,a
        inc hl
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        and 0Ch
        or c
        ld h,80h
        call 0024h           ; ENASLT
        di
        ; limpiar la RAM del juego
        ld hl,ram_start
        ld bc,ram_end-ram_start
        xor a
        call memset
        ; 50/60 Hz (bit 7 de 002Bh: 1 = 50 Hz)
        ld a,(002Bh)
        cpl
        rlca
        and 1
        ld (hz60),a
        ld hl,1234h
        ld (seed),hl
        ld hl,score_init
        ld de,hiscore
        ld bc,3
        ldir
        call snd_init
        call vdp_init
        call load_common
        call load_sprites
        call title_init
; ---------------------------------------------------------------- bucle principal
main_loop:
        call wait_vblank
        call upload_sat
        ld a,(game_state)
        cp GS_TITLE
        jr z,.nb
        cp GS_VICTORY
        jr z,.nb
        ld a,(blit_full)
        or a
        jr z,.fc
        xor a
        ld (blit_full),a
        ld (cell_qn),a
        call blit_pf
        jr .hd
.fc:    call flush_cells
.hd:    call hud_draw
        call gey_vram
        call boss_vram
.nb:    ld hl,(frame_cnt)
        inc hl
        ld (frame_cnt),hl
        ; a 60 Hz se salta 1 de cada 6 cuadros lógicos
        ld a,(hz60)
        or a
        jr z,.tick
        ld hl,skip_cnt
        inc (hl)
        ld a,(hl)
        cp 6
        jr c,.tick
        ld (hl),0
        jr main_loop
.tick:  call read_input
        call snd_tick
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
        ld de,main_loop
        push de
        jp (hl)
state_code: dw st_title,st_play,st_play,st_clear,st_over,st_victory
score_init: db 00h,50h,00h

; ---------------------------------------------------------------- título
title_init:
        call vdp_off
        call cls
        call mus_stop
        ; logotipo en los tiles 64-127
        ld hl,logo_pat
        ld de,VRAM_PT+64*8
        ld bc,LOGO_NT*8
        call load3
        ld hl,logo_col
        ld de,VRAM_CT+64*8
        ld bc,LOGO_NT*8
        call load3
        ; UNIDAD (12 x 2) en la fila 3, ZERO (8 x 2) en la fila 6
        ld hl,logo0_map
        ld de,VRAM_NT+2*32+10
        ld b,2
.r0:    push bc
        push de
        ld bc,LOGO0_W
        call vdp_ldir
        pop de
        ex de,hl
        ld bc,32
        add hl,bc
        ex de,hl
        pop bc
        djnz .r0
        ld hl,logo1_map
        ld de,VRAM_NT+4*32+12
        ld b,2
.r1:    push bc
        push de
        ld bc,LOGO1_W
        call vdp_ldir
        pop de
        ex de,hl
        ld bc,32
        add hl,bc
        ex de,hl
        pop bc
        djnz .r1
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
        ld de,VRAM_NT+19*32+5
        call print_at
        ld hl,str_press
        ld b,21
        call print_center
        ld hl,str_copy
        ld b,23
        call print_center
        ; récord centrado y en rojo: "HI 0050000" (10 columnas -> columna 11)
        ld hl,red_pat
        ld de,VRAM_PT+RED_BASE*8
        ld bc,RED_NT*8
        call load3
        ld hl,red_col
        ld de,VRAM_CT+RED_BASE*8
        ld bc,RED_NT*8
        call load3
        ld hl,str_hi_red
        ld de,VRAM_NT+0*32+11
        call print_at
        ld a,RED_DIGIT0
        ld (digit_base),a
        ld hl,hiscore
        ld de,VRAM_NT+0*32+14
        call print_score
        xor a
        ld (digit_base),a
        call title_diff
        ; sprites del título: el robot
        ld hl,sat_buf
        ld (hl),3*8-1
        inc hl
        ld (hl),40
        inc hl
        ld (hl),SP_ROBOT_RA
        inc hl
        ld (hl),15
        inc hl
        ld (hl),3*8-1+9       ; llama
        inc hl
        ld (hl),36
        inc hl
        ld (hl),SP_FLAME1
        inc hl
        ld (hl),9
        inc hl
        ld (hl),208
        xor a
        ld (game_state),a
        ld (paused),a
        call vdp_on
        ld a,MUS_TITLE
        jp mus_play

title_diff:
        ld hl,str_normal
        ld a,(difficulty)
        or a
        jr z,.n
        ld hl,str_expert
.n:     ld de,VRAM_NT+19*32+17
        jp print_at

st_title:
        ; el robot sube y baja
        ld a,(frame_cnt)
        and 63
        cp 32
        jr c,.u
        cpl
        and 31
.u:     srl a
        srl a
        add a,3*8+2
        ld (sat_buf),a
        add a,9
        ld (sat_buf+4),a
        ; llama: 3 fotogramas y 3 colores
        ld a,(frame_cnt)
        and 3
        cp 3
        jr nz,.f
        xor a
.f:     ld e,a
        add a,a
        add a,a
        add a,SP_FLAME1
        ld (sat_buf+6),a
        ld d,0
        ld hl,flame_cols
        add hl,de
        ld a,(hl)
        ld (sat_buf+7),a
        ld a,(joy_new)
        and (1<<IN_LEFT)|(1<<IN_RIGHT)
        jr z,.nd
        ld a,(difficulty)
        xor 1
        ld (difficulty),a
        call title_diff
        ld a,SFX_MENU
        call sfx_play
.nd:    ld a,(joy_new)
        and (1<<IN_FIRE)|(1<<IN_FIRE2)
        ret z
        jp new_game

; ---------------------------------------------------------------- ganchos MSX del flujo común
lay_phase_begin:
        call vdp_off
        call mus_stop
        jp cls

lay_phase_gfx:
        ld a,0FFh
        ld (mz_sig),a
        ; tiles de la fase en 64-127
        ld a,(tmp16)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld (tmp16),hl
        ld b,h
        ld c,l
        ld hl,(ph_pat)
        ld de,VRAM_PT+64*8
        call load3
        ld bc,(tmp16)
        ld hl,(ph_col)
        ld de,VRAM_CT+64*8
        call load3
        ; tiles del jefe en 128-255
        ld a,(phase)
        cp 5
        jr z,.tit
        dec a
        ld e,a
        add a,a
        add a,a
        add a,a
        add a,e
        add a,e
        add a,e
        ld e,a
        ld d,0
        ld hl,mk_table+MK_LIV
        add hl,de
        ld a,(hl)
        ld (livery_tmp),a
        ld hl,cen_pat
        ld de,VRAM_PT+128*8
        ld bc,CEN_NT*8
        call load3
        ld hl,cen_col
        ld de,VRAM_CT+128*8
        ld bc,CEN_NT*8
        call load3_livery
        ret
.tit:   ld hl,tit_pat0
        ld de,VRAM_PT+128*8
        ld bc,TIT_NT0*8
        call vdp_ldir
        ld hl,tit_col0
        ld de,VRAM_CT+128*8
        ld bc,TIT_NT0*8
        call vdp_ldir
        ld hl,tit_pat1
        ld de,VRAM_PT+0800h+128*8
        ld bc,TIT_NT1*8
        call vdp_ldir
        ld hl,tit_col1
        ld de,VRAM_CT+0800h+128*8
        ld bc,TIT_NT1*8
        call vdp_ldir
        ld hl,tit_pat2
        ld de,VRAM_PT+1000h+128*8
        ld bc,TIT_NT2*8
        call vdp_ldir
        ld hl,tit_col2
        ld de,VRAM_CT+1000h+128*8
        ld bc,TIT_NT2*8
        call vdp_ldir
        ret

lay_phase_show:
        xor a
        ld (blit_full),a
        call blit_pf
        call hud_draw
        jp vdp_on

lay_frame:
        call compose
        jp build_sat

victory:
        call update_hiscore
        ld a,GS_VICTORY
        ld (game_state),a
        ld a,250
        ld (state_timer),a
        call vdp_off
        call cls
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
        ld de,VRAM_NT+14*32+9
        call print_at
        ld hl,score
        ld de,VRAM_NT+14*32+16
        call print_score
        ld hl,str_v5
        ld b,17
        call print_center
        ld hl,str_copy
        ld b,21
        call print_center
        ld hl,sat_buf
        ld (hl),19*8-1
        inc hl
        ld (hl),120
        inc hl
        ld (hl),SP_ROBOT_RA
        inc hl
        ld (hl),15
        inc hl
        ld (hl),208
        call vdp_on
        ld a,MUS_VICTORY
        jp mus_play

st_victory:
        ld hl,state_timer
        ld a,(hl)
        or a
        jr z,.w
        dec (hl)
        ret
.w:     ld a,(joy_new)
        and (1<<IN_FIRE)|(1<<IN_FIRE2)
        ret z
        jp title_init

        include "msx/vdp.asm"
        include "msx/input.asm"
        include "msx/sound.asm"
        include "msx/video.asm"
        include "boss_geo.inc"
        include "core/flow.asm"
        include "core/game.asm"
        include "core/boss.asm"
        include "data.inc"
        include "music.inc"
rom_code_end:
        assert rom_code_end <= 0C000h
rom_end_fill equ 0C000h

RAM_ORG     equ 0C000h
        include "ram.inc"
        assert ram_end <= 0F000h
