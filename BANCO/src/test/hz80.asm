; Arnés de comparación (Z80): el núcleo sin dibujo, mandos pseudoaleatorios por paso,
; suma de comprobación de la RAM del núcleo tras cada paso en LOG (2 bytes por paso).
ZX          equ 0
        include "../const.inc"
        include "hcfg.inc"
LOG         equ 0E000h
        org 0100h
entry:  di
        ld sp,0BFF0h
        ld hl,ram_start
        ld bc,ram_end-ram_start
        xor a
        call memset
        ld hl,1234h
        ld (seed),hl
        ld a,50h
        ld (hiscore+1),a
        ld a,H_PHASE
        ld (dbg_phase),a
        ld a,H_INV
        ld (dbg_inv),a
        ld a,H_FAST
        ld (dbg_fast),a
        call title_init
        ld hl,0
        ld (h_n),hl
.loop:  call h_input
        call tick
        ld a,H_BHP
        or a
        jr z,.nb
        ld a,(boss_state)
        cp BS_FIGHT
        jr nz,.nb
        ld a,(boss_hp)
        cp H_BHP
        jr c,.nb
        ld a,H_BHP
        ld (boss_hp),a
.nb:
        call h_sum
        ld hl,(h_n)
        inc hl
        ld (h_n),hl
        ld a,h
        cp H_TICKS/256
        jr nz,.loop
        ld a,l
        cp H_TICKS&255
        jr nz,.loop
        ld a,0AAh
        ld (h_done),a
.fin:   jr .fin

tick:   ld hl,(frame_cnt)
        inc hl
        ld (frame_cnt),hl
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

; mandos: uno nuevo cada 16 pasos
h_input:
        ld a,(joy)
        ld (joy_prev),a
        ld hl,(h_n)
        ld a,l
        and 15
        jr nz,.k
        ld hl,(h_seed)
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,3619
        add hl,de
        ld (h_seed),hl
        ld a,h
        and 15
        ld e,a
        ld d,0
        ld hl,h_keys
        add hl,de
        ld a,(hl)
        ld (h_in),a
.k:     ld a,(h_in)
        ld (joy),a
        ld b,a
        ld a,(joy_prev)
        cpl
        and b
        ld (joy_new),a
        ret
h_keys: db 10h,11h,12h,14h,18h,15h,16h,19h,1Ah,00h,01h,02h,04h,08h,10h,30h

; suma y o-exclusiva de la RAM del núcleo
h_sum:  ld hl,ram_start
        ld bc,ram_end-ram_start
        ld de,0
.s:     ld a,(hl)
        add a,e
        ld e,a
        ld a,(hl)
        xor d
        rlca
        ld d,a
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,.s
        ld hl,(h_n)
        add hl,hl
        ld bc,LOG
        add hl,bc
        ld (hl),e
        inc hl
        ld (hl),d
        ret

; ganchos de la capa: nada que dibujar ni que sonar
lay_phase_begin:
lay_phase_gfx:
lay_phase_show:
lay_frame:
mus_play:
mus_stop:
sfx_play:
        ret
title_init:
        xor a
        ld (game_state),a
        ld (paused),a
        ret
st_title:
        ld a,(joy_new)
        and 30h
        ret z
        jp new_game
victory:
        call update_hiscore
        ld a,GS_VICTORY
        ld (game_state),a
        ret
st_victory:
        ld a,(joy_new)
        and 30h
        ret z
        jp title_init

        include "../boss_geo.inc"
        include "../core/flow.asm"
        include "../core/game.asm"
        include "../core/boss.asm"
code_end:
        assert code_end <= 4000h
        org 4000h
        include "../data.inc"
        include "../music.inc"
data_end:
        assert data_end <= 0A000h
RAM_ORG     equ 0A000h
        include "../ram.inc"
h_n:    ds 2
h_seed: ds 2
h_in:   ds 1
h_done: ds 1
