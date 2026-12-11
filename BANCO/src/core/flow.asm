; ================================================================ flujo de partida (común)
; Ganchos de la capa de cada máquina: lay_phase_begin, lay_phase_gfx, lay_phase_show, lay_frame,
; title_init, victory, mus_play, mus_stop, sfx_play.

; ---------------------------------------------------------------- partida
new_game:
        ld hl,score
        ld (hl),0
        inc hl
        ld (hl),0
        inc hl
        ld (hl),0
        ld a,3
        ld (lives),a
        ld a,1
        ld (weapon),a
        ld (phase),a
        xor a
        ld (shield),a
        ld (has_missile),a
        ld (next_extra),a
        ld (cap_seq),a
        ld a,(dbg_phase)     ; interruptor de pruebas (se escribe desde el emulador)
        or a
        jr z,.p
        ld (phase),a
.p:     jp start_phase

; Carga la fase (phase) y empieza a jugar.
start_phase:
        call lay_phase_begin
        ; punteros de la fase
        ld a,(phase)
        dec a
        ld e,a
        add a,a
        add a,a
        add a,a
        sub e
        add a,a              ; *14
        ld e,a
        ld d,0
        ld hl,phase_tab
        add hl,de
        ld de,ph_pat
        ld bc,12
        ldir
        ld a,(hl)            ; número de tiles
        ld (tmp16),a
        call lay_phase_gfx
        ; estado inicial
        ld hl,enemies
        ld bc,ENEMY_N*ENEMY_SZ
        ld a,0FFh
        call memset
        ld hl,bullets
        ld bc,BUL_N*BUL_SZ+SHOT_N*SHOT_SZ+EXPL_N*EXPL_SZ+SPAWN_N*SPAWN_SZ
        xor a
        call memset
        xor a
        ld (cap_act),a
        ld (mis_act),a
        ld (boss_state),a
        ld (gey_state),a
        ld (paused),a
        ld hl,0
        ld (scroll_col),hl
        ld (msg2_ptr),hl
        xor a
        ld (nt_head),a
        ld a,1
        ld (scroll_on),a
        ld (gey_shown),a
        ld (hud_dirty),a
        ld a,125
        ld (gey_timer),a
        ld a,SCROLL_N
        ld (scroll_cnt),a
        ld hl,(ph_waves)
        ld (wave_ptr),hl
        call fill_screen
        call player_reset
        ; nombre de la fase
        ld a,(phase)
        dec a
        add a,a
        ld e,a
        ld d,0
        ld hl,phase_names
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,8
        ld c,150
        call show_msg
        ld a,GS_PLAY
        ld (game_state),a
        call set_dirty
        call compose
        call lay_phase_show
        ld a,(phase)
        cp 5
        ld a,MUS_STAGE
        jr nz,.m
        ld a,MUS_DARK
.m:     jp mus_play

st_play:
        ; pausa
        ld a,(joy_new)
        bit IN_ESC,a
        jr z,.np
        ld a,(paused)
        xor 1
        ld (paused),a
        ld a,SFX_PAUSE
        call sfx_play
        ld a,(paused)
        or a
        jr z,.unp
        ld hl,str_pause
        ld a,9
        ld c,255
        call show_msg
        call compose
        jr .np
.unp:   call set_dirty
        ld hl,0
        ld (msg_ptr),hl
.np:    ld a,(paused)
        or a
        ret nz
        ; mensajes temporales
        ld a,(msg_timer)
        or a
        jr z,.mt
        dec a
        ld (msg_timer),a
        jr nz,.mt
        call set_dirty
        ld hl,0
        ld (msg_ptr),hl
        ld (msg2_ptr),hl
.mt:    ld a,(boss_state)
        or a
        call z,director
        call scroll_tick
        call player_update
        call shots_update
        call missile_update
        call enemies_update
        call bullets_update
        call cap_update
        call expl_update
        call boss_update
        call gey_update
        ld a,(game_state)
        cp GS_PLAY
        ret nz
        jp lay_frame

phase_clear:
        ld a,GS_CLEAR
        ld (game_state),a
        ld a,200
        ld (state_timer),a
        ld hl,str_clear
        ld a,8
        ld c,200
        call show_msg
        ld hl,0
        ld (msg2_ptr),hl
        ld a,MUS_CLEAR
        jp mus_play

st_clear:
        call player_update
        call shots_update
        call bullets_update
        call expl_update
        call lay_frame
        ld hl,state_timer
        dec (hl)
        ret nz
        ld a,(phase)
        inc a
        ld (phase),a
        jp start_phase

game_over:
        ld a,GS_OVER
        ld (game_state),a
        ld a,220
        ld (state_timer),a
        ld hl,str_gameover
        ld a,8
        ld c,220
        call show_msg
        ld a,MUS_GAMEOVER
        jp mus_play

st_over:
        call enemies_update
        call bullets_update
        call expl_update
        call lay_frame
        ld hl,state_timer
        dec (hl)
        ret nz
        call update_hiscore
        jp title_init

update_hiscore:
        ld hl,score
        ld de,hiscore
        ld b,3
.c:     ld a,(de)
        cp (hl)
        jr c,.new
        ret nz
        inc hl
        inc de
        djnz .c
        ret
.new:   ld hl,score
        ld de,hiscore
        ld bc,3
        ldir
        ret

