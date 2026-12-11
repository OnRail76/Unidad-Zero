; ================================================================ jefes: Centinela Mk I-IV y Titanio Alfa

; Tabla por Mk: compuertas, PV compuerta, PV núcleo, cuadros abierto, intervalo de lanza,
;               aviso, paso vertical, tipo extra, intervalo extra, librea, puntos (BCD hi)
mk_table:
        db 2, 6, 16, 125, 120, 40, 24, 0,   0, 11, 03h
        db 3, 6, 20, 110, 100, 35, 20, 1, 150, 13, 04h
        db 4, 7, 24, 100,  90, 35, 16, 2, 150,  3, 05h
        db 4, 8, 28,  90,  80, 30, 12, 3, 140,  7, 06h
MK_GATES equ 0
MK_GHP   equ 1
MK_CORE  equ 2
MK_OPEN  equ 3
MK_LANCE equ 4
MK_WARN  equ 5
MK_MOVE  equ 6
MK_EXTRA equ 7
MK_EXINT equ 8
MK_LIV   equ 9
MK_PTS   equ 10
CORE_CYCLE equ 200
; La geometría de cada jefe (CEN_x, TIT_x, CORE_COL) la da el archivo de datos de cada máquina.

; A = valor de PV -> x1,2 en experto. Destruye B.
diff_hp:
        ld b,a
        ld a,(difficulty)
        or a
        ld a,b
        ret z
        srl b
        srl b
        srl b                ; /8 ~ +12 %
        add a,b
        srl b
        add a,b              ; +~19 %
        ret

; Puntero a la fila del Mk actual en IX.
mk_ix:
        ld a,(boss_kind)
        dec a
        ld e,a
        add a,a
        add a,a
        add a,a              ; *8
        add a,e
        add a,e
        add a,e              ; *11
        ld e,a
        ld d,0
        ld ix,mk_table
        add ix,de
        ret

; Puntero de cen_tab: A = índice de campo (0 mapa, 1 abrir, 2 cerrar, 3 compuertas, 4 columnas).
cen_ptr:
        ld c,a
        ld a,(boss_kind)
        dec a
        ld b,a
        add a,a
        add a,a
        add a,b              ; *5
        add a,c
        add a,a
        ld e,a
        ld d,0
        ld hl,cen_tab
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ret

; HL = lista de parches (n, (índice, tile)*n) -> boss_map. Destruye A, B, DE, HL.
; Devuelve Z si la lista está vacía (jefes sin animación: nada que rehacer).
apply_diff:
        ld b,(hl)
        ld a,b
        or a
        ret z
        call set_dirty
        inc hl
.l:     ld e,(hl)
        ld d,0
        inc hl
        ld a,(hl)
        inc hl
        push hl
        ld hl,boss_map
        add hl,de
        ld (hl),a
        pop hl
        djnz .l
        or 1                 ; NZ: algo ha cambiado
        ret

; ---------------------------------------------------------------- inicio (fin del scroll)
boss_begin:
        call ring_normalize
        ; los enemigos de suelo que queden se retiran con el escenario
        ld ix,enemies
        ld b,ENEMY_N
.cl:    bit 1,(ix+E_FLAGS)
        jr z,.cn
        ld (ix+E_TYPE),0FFh
.cn:    ld de,ENEMY_SZ
        add ix,de
        djnz .cl
        ld a,(phase)
        ld (boss_kind),a
        ld a,BS_WARN
        ld (boss_state),a
        ld a,110
        ld (boss_timer),a
        ld hl,str_warn
        ld a,7
        ld c,100
        call show_msg
        ld a,SFX_WARN
        call sfx_play
        ld a,MUS_BOSS
        jp mus_play

boss_init:
        ld a,32
        ld (boss_col),a
        xor a
        ld (core_open),a
        ld (gates_gone),a
        ld (warn),a
        ld (tit_jaw),a
        ld (tit_flame),a
        ld (boss_flash),a
        ld a,(boss_kind)
        cp 5
        jr z,.tit
        ld a,CEN_W
        ld (boss_w),a
        ld a,CEN_H
        ld (boss_h),a
        ld a,CEN_ROW0
        ld (boss_row),a
        xor a
        call cen_ptr
        ld de,boss_map
        ld bc,CEN_W*CEN_H
        ldir
        call mk_ix
        ld a,(ix+MK_GATES)
        ld (gates_n),a
        ld a,(ix+MK_GHP)
        call diff_hp
        ld hl,gate_hp
        ld (hl),a
        inc hl
        ld (hl),a
        inc hl
        ld (hl),a
        inc hl
        ld (hl),a
        ld a,(ix+MK_CORE)
        call diff_hp
        ld (boss_hp),a
        ld a,CORE_CYCLE
        sub (ix+MK_OPEN)
        ld (core_t),a
        ld a,(ix+MK_LANCE)
        call diff_time
        ld (lance_t),a
        ld a,(ix+MK_EXINT)
        ld (extra_t),a
        ld a,(ix+MK_MOVE)
        ld (move_t),a
        ret
.tit:   ld a,TIT_W
        ld (boss_w),a
        ld a,TIT_H
        ld (boss_h),a
        if TIT_ROW
        ld a,TIT_ROW
        else
        xor a
        endif
        ld (boss_row),a
        ld hl,tit_map
        ld de,boss_map
        ld bc,TIT_W*TIT_H
        ldir
        ld a,60
        call diff_hp
        ld (boss_hp),a
        ld (boss_hpmax),a
        ld a,10
        ld (em_hp),a
        ld (em_hp+1),a
        ld a,125
        ld (core_t),a
        ld a,120
        ld (tit_jaw_t),a
        ld a,90
        ld (em_t),a
        ret

; ---------------------------------------------------------------- por cuadro
boss_update:
        ld a,(boss_state)
        cp BS_WARN
        jr z,.warn
        cp BS_ENTER
        jr z,.enter
        cp BS_FIGHT
        jr z,.fight
        cp BS_DYING
        jp z,boss_dying
        ret
.warn:  ld hl,boss_timer
        dec (hl)
        ret nz
        call boss_init
        ld a,BS_ENTER
        ld (boss_state),a
        ret
.enter: ld a,(frame_cnt)
        and 3
        ret nz
        ld a,(boss_kind)
        cp 5
        ld b,CEN_STOP
        jr nz,.e1
        ld b,TIT_STOP
.e1:    call set_dirty
        ld a,(boss_col)
        dec a
        ld (boss_col),a
        cp b
        ret nz
        ld a,BS_FIGHT
        ld (boss_state),a
        ld a,(boss_kind)
        cp 5
        jr z,.nt
        ld hl,str_cen
        ld a,1
        ld c,90
        call show_msg
        ld a,(boss_kind)
        dec a
        add a,a
        ld e,a
        ld d,0
        ld hl,mk_names
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,2
        call show_msg2
        ret
.nt:    call tit_bake
        ld hl,str_tit
        ld a,1
        ld c,90
        jp show_msg
.fight: ld a,(boss_kind)
        cp 5
        jp z,tit_fight
        ; fall through
cen_fight:
        call mk_ix
        ; --- ciclo del núcleo
        ld hl,core_t
        dec (hl)
        jr nz,.lance
        ld a,(core_open)
        xor 1
        ld (core_open),a
        jr z,.shut
        ld a,(ix+MK_OPEN)
        ld (core_t),a
        ld a,1
        call cen_ptr
        call apply_diff
        jr .lance
.shut:  ld a,CORE_CYCLE
        sub (ix+MK_OPEN)
        ld (core_t),a
        ld a,2
        call cen_ptr
        call apply_diff
.lance: call mk_ix
        ld hl,lance_t
        dec (hl)
        ld a,(hl)
        cp (ix+MK_WARN)
        jr nz,.l1
        ld a,1
        ld (warn),a
.l1:    ld a,(lance_t)
        or a
        jr nz,.extra
        xor a
        ld (warn),a
        ld a,(ix+MK_LANCE)
        call diff_time
        ld (lance_t),a
        call fire_lances
.extra: call mk_ix
        ld a,(ix+MK_EXTRA)
        or a
        jr z,.move
        ld hl,extra_t
        dec (hl)
        jr nz,.move
        ld a,(ix+MK_EXINT)
        call diff_time
        ld (extra_t),a
        call cen_extra
.move:  ld a,(warn)
        or a
        ret nz
        call mk_ix
        ld hl,move_t
        dec (hl)
        ret nz
        ld a,(ix+MK_MOVE)
        ld (move_t),a
        ; objetivo: alinear el canal (filas 3-4) con el jugador
        ld a,(py+1)
        add a,8
        rrca
        rrca
        rrca
        and 1Fh
        sub CEN_AIM
        jr c,.t00
        cp CEN_RMIN
        jr nc,.t0
.t00:   ld a,CEN_RMIN
.t0:    cp CEN_RMAX+1
        jr c,.t1
        ld a,CEN_RMAX
.t1:    ld hl,boss_row
        cp (hl)
        ret z
        call set_dirty
        jr c,.up
        inc (hl)
        ret
.up:    dec (hl)
        ret

fire_lances:
        ld a,1
        ld (bul_fast),a
        ld a,SFX_LANCE
        call sfx_play
        ld a,(boss_kind)
        cp 1
        jr nz,.both
        ld a,(lance_side)
        xor 1
        ld (lance_side),a
        jr z,.bot
.top:   ld c,CEN_LY0
        call .pair
        jr .done
.bot:   ld c,CEN_LY1
        call .pair
        jr .done
.both:  ld c,CEN_LY0
        call .pair
        ld c,CEN_LY1
        call .pair
.done:  xor a
        ld (bul_fast),a
        ret
; C = y relativa (esquina de la bala - 4)
.pair:  ld a,(boss_row)
        add a,a
        add a,a
        add a,a
        add a,c
        ld c,a
        ld a,(boss_col)
        add a,a
        add a,a
        add a,a
        sub 12
        ld b,a
        push bc
        ld a,8
        call spawn_bullet
        pop bc
        ld a,b
        add a,10
        ld b,a
        ld a,8
        jp spawn_bullet

cen_extra:
        ld a,(ix+MK_EXTRA)
        cp 1
        jr nz,.fan
        ; disparo apuntado desde el núcleo
        call .core_xy
        push bc
        call aim_dir
        pop bc
        jp spawn_bullet
.fan:   ; abanico de 3 desde las torretas (arriba y abajo)
        ld c,CEN_TY0
        call .turret
        ld a,(ix+MK_EXTRA)
        cp 3
        ret nz
        ld c,CEN_TY1
        jp .turret
.turret:
        ld a,(boss_row)
        add a,a
        add a,a
        add a,a
        add a,c
        ld c,a
        ld a,(boss_col)
        add a,a
        add a,a
        add a,a
        add a,CEN_TX
        ld b,a
        push bc
        call aim_dir
        pop bc
        ld e,a
        push de
        push bc
        call spawn_bullet
        pop bc
        pop de
        push de
        push bc
        ld a,e
        inc a
        call spawn_bullet
        pop bc
        pop de
        ld a,e
        dec a
        jp spawn_bullet
.core_xy:
        ld a,(boss_row)
        add a,a
        add a,a
        add a,a
        add a,CEN_CY
        ld c,a
        ld a,(boss_col)
        add a,a
        add a,a
        add a,a
        add a,CEN_CX
        ld b,a
        ret

; Disparo sobre la celda del jefe. B = fila relativa, C = columna relativa.
; Devuelve A = 0 si el disparo sigue, A <> 0 si queda absorbido.
boss_shot:
        ld a,(boss_kind)
        cp 5
        jp z,tit_shot
        ld a,b
        cp CEN_CH0
        jr c,.hull
        cp CEN_CH1+1
        jr nc,.hull
        ; canal
        ld a,(gates_gone)
        ld hl,gates_n
        cp (hl)
        jr nc,.core
        ; columna de la siguiente compuerta
        push bc
        ld e,a
        push de
        ld a,4
        call cen_ptr         ; HL = columnas de compuerta
        pop de
        ld d,0
        add hl,de
        ld a,(hl)
        pop bc
        cp c
        jr z,.gate
        jr c,.gate           ; la compuerta está a la izquierda del disparo
        xor a
        ret
.gate:  ld a,(gates_gone)
        ld e,a
        ld d,0
        ld hl,gate_hp
        add hl,de
        dec (hl)
        jr nz,.ghit
        ; compuerta destruida
        ld a,3
        call cen_ptr         ; HL = tabla de parches por compuerta
        ld a,(gates_gone)
        add a,a
        ld e,a
        ld d,0
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        call apply_diff
        ld hl,gates_gone
        inc (hl)
        ld de,0020h
        call add_score
        ld a,SFX_GATE
        call sfx_play
        ld a,1
        ret
.ghit:  ld a,SFX_HIT
        call sfx_play
        ld a,1
        ret
.core:  ld a,c
        cp CORE_COL
        jr nc,.ch
        xor a
        ret
.ch:    ld a,(core_open)
        or a
        jr z,.abs
        jp boss_damage
.hull:  ; casco: absorbe si la celda no está vacía
        if CEN_W==11
        ld a,b
        add a,a
        add a,a
        add a,a
        add a,b
        add a,b
        add a,b              ; fila*11
        else
        ld a,b
        add a,a
        add a,a
        add a,a
        sub b
        add a,a              ; fila*14
        endif
        add a,c
        ld e,a
        ld d,0
        ld hl,boss_map
        add hl,de
        ld a,(hl)
        ret
.abs:   ld a,1
        ret

; Resta 1 PV al jefe. Devuelve A = 1.
boss_damage:
        ld hl,boss_hp
        dec (hl)
        jr z,.dead
        ld a,SFX_HIT
        call sfx_play
        ld a,1
        ret
.dead:  ld a,BS_DYING
        ld (boss_state),a
        ld a,120
        ld (boss_timer),a
        ld a,SFX_BOSSX
        call sfx_play
        ld a,1
        ret

boss_dying:
        ld hl,boss_timer
        dec (hl)
        jr z,.end
        ld a,(hl)
        and 7
        ret nz
        ; explosión en un punto al azar del jefe
        call rand
        and 63
        ld b,a
        ld a,(boss_col)
        add a,a
        add a,a
        add a,a
        add a,b
        ld b,a
        call rand
        ld c,a
        ld a,(boss_h)
        cp TIT_H
        ld a,c
        jr z,.th
        and 63
        jr .tr
.th:    and 127
.tr:    ld c,a
        ld a,(boss_row)
        add a,a
        add a,a
        add a,a
        add a,c
        ld c,a
        call spawn_expl
        ld a,SFX_EXPL
        jp sfx_play
.end:   call set_dirty
        ld a,BS_DONE
        ld (boss_state),a
        ld a,(boss_kind)
        cp 5
        jr z,.tit
        call mk_ix
        ld d,(ix+MK_PTS)
        ld e,0
        call add_score
        jp phase_clear
.tit:   ld de,1000h
        call add_score
        jp victory

; Superpone boss_map en frame_buf (Titanio, ya quieto, va «cocido» en nt_buf).
boss_overlay:
        ld a,(boss_state)
        cp BS_ENTER
        ret c
        cp BS_DONE
        ret nc
        cp BS_ENTER
        jr z,.go
        ld a,(boss_kind)
        cp 5
        ret z
.go:    ld hl,frame_buf
        ld (ovl_dst),hl
; Copia las celdas no vacías de boss_map en (ovl_dst).
boss_copy:
        ld hl,boss_map
        ld a,(boss_row)
        ld c,a               ; fila de pantalla actual
        ld a,(boss_h)
        ld b,a
.r:     push bc
        ; destino = frame_buf + fila*32 + boss_col
        ld a,c
        ld e,a
        ld d,0
        ex de,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ex de,hl             ; DE = fila*32
        push hl
        ld hl,(ovl_dst)
        add hl,de
        ld a,(boss_col)
        ld e,a
        ld d,0
        add hl,de
        ex de,hl             ; DE = destino
        pop hl               ; HL = boss_map
        ld a,(boss_w)
        ld b,a
        ld a,(boss_col)
        ld c,a
.c:     ld a,c
        cp 32
        jr nc,.skip
        ld a,(hl)
        or a
        jr z,.skip
        ld (de),a
.skip:  inc hl
        inc de
        inc c
        djnz .c
        pop bc
        inc c
        djnz .r
        ret

; Titanio: rehace las columnas 20-31 del fondo y copia encima el jefe. Conserva IX.
tit_bake:
        call set_dirty
        push ix
        ld b,TIT_STOP
.c:     push bc
        ld l,b
        ld h,0
        ld de,(scroll_col)
        add hl,de
        ld a,b
        call put_column
        pop bc
        inc b
        ld a,b
        cp 32
        jr nz,.c
        ld hl,nt_buf
        ld (ovl_dst),hl
        call boss_copy
        pop ix
        ret

; Chispas de aviso (se añaden a spr_list: IX = destino, B = cuenta).
boss_sprites:
        ld a,(boss_state)
        cp BS_FIGHT
        ret nz
        ld a,(boss_kind)
        cp 5
        ret z
        ld a,(warn)
        or a
        ret z
        ld a,(frame_cnt)
        and 4
        ret z
        ld a,(boss_col)
        add a,a
        add a,a
        add a,a
        sub 8
        ld e,a
        ld a,(boss_row)
        add a,a
        add a,a
        add a,a
        add a,PF_Y-1+CEN_WY0
        ld (ix+0),a
        ld (ix+1),e
        ld (ix+2),SP_EXPL0
        ld (ix+3),9
        inc b
        ld de,4
        add ix,de
        ld a,(boss_row)
        add a,a
        add a,a
        add a,a
        add a,PF_Y-1+CEN_WY1
        ld (ix+0),a
        ld a,(boss_col)
        add a,a
        add a,a
        add a,a
        sub 8
        ld (ix+1),a
        ld (ix+2),SP_EXPL0
        ld (ix+3),9
        inc b
        ld de,4
        add ix,de
        ret

; ---------------------------------------------------------------- Titanio Alfa
tit_fight:
        ; --- ojo: abierto 125, cerrado 125 (más rápido en furia)
        ld hl,core_t
        dec (hl)
        jr nz,.jaw
        ld a,(core_open)
        xor 1
        ld (core_open),a
        ld hl,tit_eye_on
        jr nz,.eo
        ld hl,tit_eye_off
.eo:    call apply_diff
        call nz,tit_bake
        call tit_rate
        ld (core_t),a
.jaw:   ; --- mandíbula: rugido o llamarada
        ld a,(tit_jaw)
        or a
        jr nz,.jopen
        ld hl,tit_jaw_t
        dec (hl)
        jp nz,.emit
        ld a,1
        ld (tit_jaw),a
        ld hl,tit_jaw_on
        call apply_diff
        call nz,tit_bake
        ; llamarada solo por debajo de la mitad, alternando con el rugido
        xor a
        ld (tit_flame),a
        ld a,70
        ld (tit_jaw_t),a
        ld a,(boss_hpmax)
        srl a
        ld b,a
        ld a,(boss_hp)
        cp b
        jr nc,.emit
        ld a,(tit_alt)
        xor 1
        ld (tit_alt),a
        jr z,.emit
        ld a,1
        ld (tit_flame),a
        ld a,100
        ld (tit_jaw_t),a
        jr .emit
.jopen: ld hl,tit_jaw_t
        dec (hl)
        jr z,.close
        ld a,(tit_flame)
        or a
        jr z,.roar
        ld a,(hl)
        cp 50
        jr nc,.emit
        and 3
        jr nz,.emit
        ld a,1
        ld (bul_fast),a
        ld a,(boss_col)
        add a,a
        add a,a
        add a,a
        if TIT_FX
        add a,TIT_FX
        endif
        ld b,a
        ld c,TIT_FY
        ld a,8
        call spawn_bullet
        xor a
        ld (bul_fast),a
        jr .emit
.roar:  ld a,(hl)
        cp 25
        jr nz,.emit
        call tit_roar
        jr .emit
.close: xor a
        ld (tit_jaw),a
        ld hl,tit_jaw_off
        call apply_diff
        call nz,tit_bake
        ld a,150
        call diff_time
        ld (tit_jaw_t),a
.emit:  ; --- emisores de la melena
        ld hl,em_t
        dec (hl)
        ret nz
        ld a,100
        call diff_time
        ld (em_t),a
        ld a,(frame_cnt)
        and 1
        ld e,a
        ld d,0
        ld hl,em_hp
        add hl,de
        ld a,(hl)
        or a
        ret z
        ld a,e
        or a
        ld c,TIT_EY0
        jr z,.e0
        ld c,TIT_EY1
.e0:    ld a,(boss_col)
        add a,a
        add a,a
        add a,a
        add a,TIT_EX
        ld b,a
        push bc
        call aim_dir
        pop bc
        jp spawn_bullet

; Intervalo del ojo según la vida (furia por debajo del 20 %).
tit_rate:
        ld a,(boss_hp)
        cp 13
        ld a,125
        ret nc
        ld a,95
        ret

tit_roar:
        ld a,(boss_col)
        add a,a
        add a,a
        add a,a
        add a,TIT_RX
        ld b,a
        ld c,TIT_FY
        push bc
        call aim_dir
        pop bc
        ld e,a
        ld a,(boss_hpmax)
        srl a
        ld d,a
        ld a,(boss_hp)
        cp d
        ld d,3
        ld a,e
        jr nc,.n
        ld d,5
        dec a
.n:     dec a
        ld e,a
.l:     push de
        push bc
        ld a,e
        call spawn_bullet
        pop bc
        pop de
        inc e
        dec d
        jr nz,.l
        ld a,SFX_LANCE
        jp sfx_play

; Disparo sobre Titanio. B = fila, C = columna (relativas).
tit_shot:
        ; celda vacía: el disparo sigue
        if TIT_W==12
        ld a,b
        add a,a
        add a,b
        add a,a
        add a,a              ; fila*12
        else
        ld a,b
        add a,a
        add a,a
        add a,a
        sub b
        add a,a              ; fila*14
        endif
        add a,c
        ld e,a
        ld d,0
        ld hl,boss_map
        add hl,de
        ld a,(hl)
        or a
        jr nz,.full
        ; los emisores pueden estar apagados (celdas oscuras); el resto pasa
        jr .em
.full:  ; ojo: filas TIT_EYE0-TIT_EYE1, desde la cara hasta la columna TIT_EYEC-1
        ld a,b
        cp TIT_EYE0
        jr c,.em
        cp TIT_EYE1+1
        jr nc,.em
        ld a,c
        cp TIT_EYEC
        jr nc,.em
        ld a,(core_open)
        or a
        jp nz,boss_damage
        ld a,1
        ret
.em:    ; emisores: columnas TIT_EMC0-TIT_EMC1; filas del 0 y del 1
        ld a,c
        cp TIT_EMC0
        jr c,.head
        cp TIT_EMC1+1
        jr nc,.wall
        ld a,b
        cp TIT_EM0R0
        jr c,.wall
        cp TIT_EM0R1+1
        ld e,0
        jr c,.emh
        cp TIT_EM1R0
        jr c,.wall
        cp TIT_EM1R1+1
        jr nc,.wall
        ld e,1
.emh:   ld d,0
        ld hl,em_hp
        add hl,de
        ld a,(hl)
        or a
        jr z,.wall
        dec (hl)
        jr nz,.emx
        push de
        ld de,0050h
        call add_score
        pop de
        ld a,e
        or a
        ld hl,tit_em0_on
        jr z,.ed
        ld hl,tit_em1_on
.ed:    call apply_diff
        call nz,tit_bake
        ld a,SFX_GATE
        call sfx_play
        ld a,1
        ret
.emx:   ld a,SFX_HIT
        call sfx_play
        ld a,1
        ret
.head:  ; cabeza, mandíbula y melena: absorben si la celda no está vacía
        ld a,(hl)
        or a
        ret
.wall:  ld a,c
        cp TIT_WALLC
        jr c,.head
        ld a,(hl)
        or a
        ret
.pass:  xor a
        ret
