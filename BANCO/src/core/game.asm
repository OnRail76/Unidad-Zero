; ================================================================ núcleo del juego (Z80 genérico)
; No toca el hardware: usa la capa de la máquina (msx/) mediante blit_pf, flush_cells,
; build_sat, hud_draw, gey_vram, sfx_play y mus_play.

; ---------------------------------------------------------------- utilidades
; Devuelve A pseudoaleatorio. Destruye A, HL.
rand:
        ld hl,(seed)
        ld a,h
        rra
        ld a,l
        rra
        xor h
        ld h,a
        ld a,l
        rra
        ld a,h
        rra
        xor l
        ld l,a
        xor h
        ld h,a
        ld (seed),hl
        ret

; Borra BC bytes desde HL con A. Destruye BC, DE, HL.
memset:
        ld (hl),a
        dec bc
        ld a,b
        or c
        ret z
        ld d,h
        ld e,l
        inc de
        ldir
        ret

; DE = puntos/10 en BCD (D alto, E bajo). Destruye A, HL.
add_score:
        ld hl,score+2
        ld a,(hl)
        add a,e
        daa
        ld (hl),a
        dec hl
        ld a,(hl)
        adc a,d
        daa
        ld (hl),a
        dec hl
        ld a,(hl)
        adc a,0
        daa
        ld (hl),a
        ld a,1
        ld (hud_dirty),a
        ; vida extra a 20000 y 60000
        ld a,(next_extra)
        cp 2
        ret nc
        ld hl,extra_thr
        add a,l
        ld l,a
        jr nc,.n
        inc h
.n:     ld a,(score)
        or a
        jr nz,.give
        ld a,(score+1)
        cp (hl)
        ret c
.give:  ld hl,next_extra
        inc (hl)
        ld a,(lives)
        cp 5
        ret nc
        inc a
        ld (lives),a
        ld a,SFX_EXTRA
        jp sfx_play
extra_thr: db 20h,60h

; Pide redibujar todo el área de juego. Conserva todo salvo flags.
set_dirty:
        push af
        ld a,1
        ld (full_dirty),a
        pop af
        ret

; Longitud de un texto FFh-terminado en HL -> A. Destruye B, HL.
strlen:
        ld b,0
.l:     ld a,(hl)
        cp 0FFh
        jr z,.e
        inc b
        inc hl
        jr .l
.e:     ld a,b
        ret

; Prepara un mensaje centrado. HL = texto, A = fila del área de juego, C = cuadros.
show_msg:
        call set_dirty
        ld (msg_ptr),hl
        ld (msg_row),a
        ld a,c
        ld (msg_timer),a
        push hl
        call strlen
        pop hl
        ld b,a
        ld a,32
        sub b
        srl a
        ld (msg_col),a
        ret
show_msg2:
        call set_dirty
        ld (msg2_ptr),hl
        ld (msg2_row),a
        push hl
        call strlen
        pop hl
        ld b,a
        ld a,32
        sub b
        srl a
        ld (msg2_col),a
        ret

; ---------------------------------------------------------------- columnas del mapa
; HL = columna del mundo, A = columna de pantalla (0-31). Escribe la columna en nt_buf.
put_column:
        ld b,a
        ld a,(nt_head)
        add a,b
        and 31               ; columna física del anillo
        ld (pc_scr),a
        ld (pc_world),hl
        if STARS
        ; en la sala del jefe (últimas ARENA_COLS columnas) no hay estrellas
        push hl
        ld de,ARENA_COLS
        add hl,de
        ld de,(ph_len)
        or a
        sbc hl,de
        ld a,0
        jr c,.na
        inc a
.na:    ld (pc_arena),a
        pop hl
        endif
        ld de,(ph_map)
        add hl,de
        ld l,(hl)
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl            ; *16
        add hl,de
        add hl,de            ; *18
        ld de,(ph_cols)
        add hl,de            ; HL = datos de la columna
        ld a,(pc_scr)
        ld e,a
        ld d,0
        ld ix,nt_buf
        add ix,de
        ld b,0               ; fila
.r:     ld a,(hl)
        or a
        jr nz,.put
        if STARS
        ld a,(pc_arena)
        or a
        ld a,0
        jr nz,.put
        ; estrella si (mundo*5 + fila*11) mod 32 = 0
        push hl
        ld a,(pc_world)
        ld c,a
        add a,a
        add a,a
        add a,c
        ld c,a
        ld a,b
        add a,a
        add a,b
        add a,a
        add a,a
        sub b
        add a,c              ; mundo*5 + fila*11
        and 31
        jr nz,.nost
        ld a,b
        and 1
        add a,c
        and 1
        inc a
        jr .st
.nost:  xor a
.st:    pop hl
        endif
.put:   ld (ix+0),a
        ld de,32
        add ix,de
        inc hl
        inc b
        ld a,b
        cp ROWS
        jr nz,.r
        ret

; Llena nt_buf con las 32 primeras columnas.
fill_screen:
        ld b,0
.l:     push bc
        ld l,b
        ld h,0
        ld a,b
        call put_column
        pop bc
        inc b
        ld a,b
        cp 32
        jr nz,.l
        ret

; Avanza el scroll 8 píxeles.
scroll_step:
        ld a,1
        ld (full_dirty),a
        ld a,(nt_head)
        inc a
        and 31
        ld (nt_head),a
        ld hl,(scroll_col)
        inc hl
        ld (scroll_col),hl
        ld de,31
        add hl,de
        ld a,31
        call put_column
        ; los objetos anclados al suelo se mueven con el escenario
        ld ix,enemies
        ld b,ENEMY_N
.e:     ld a,(ix+E_TYPE)
        cp 0FFh
        jr z,.en
        bit 1,(ix+E_FLAGS)
        jr z,.en
        ld a,(ix+E_X)
        sub 8
        ld (ix+E_X),a
        jr nc,.en
        ld (ix+E_TYPE),0FFh
.en:    ld de,ENEMY_SZ
        add ix,de
        djnz .e
        ret

; Gestor del scroll: cada SCROLL_N cuadros, hasta llegar a la arena del jefe.
scroll_tick:
        ld a,(scroll_on)
        or a
        ret z
        ld hl,scroll_cnt
        dec (hl)
        ret nz
        ld (hl),SCROLL_N
        ld a,(dbg_fast)
        or a
        jr z,.nf
        ld (hl),1
.nf:
        call scroll_step
        ; ¿última pantalla? (scroll_col = longitud - 32)
        ld hl,(ph_len)
        ld de,32
        or a
        sbc hl,de
        ld de,(scroll_col)
        or a
        sbc hl,de
        ret nz
        xor a
        ld (scroll_on),a
        jp boss_begin

; ---------------------------------------------------------------- composición del cuadro
; Copia el anillo nt_buf (origen nt_head) a frame_buf en orden lógico.
ring_copy:
        ld a,(nt_head)
        or a
        jr nz,.ring
        ld hl,nt_buf
        ld de,frame_buf
        ld bc,PF_BYTES
        ldir
        ret
.ring:  ld (rc_head),a
        ld a,32
        ld hl,rc_head
        sub (hl)
        ld (rc_tail),a       ; bytes desde la cabeza hasta el final de la fila
        ld hl,nt_buf
        ld de,frame_buf
        ld a,ROWS
.r:     push af
        push hl
        ld a,(rc_head)
        ld c,a
        ld b,0
        add hl,bc            ; origen = fila + cabeza
        ld a,(rc_tail)
        ld c,a
        ldir
        pop hl
        push hl
        ld a,(rc_head)
        ld c,a
        ldir                 ; resto: desde el principio de la fila
        pop hl
        ld bc,32
        add hl,bc
        pop af
        dec a
        jr nz,.r
        ret

; Deja el anillo en orden lógico (nt_head = 0). Se usa al parar el scroll.
ring_normalize:
        ld a,1
        ld (full_dirty),a
        call ring_copy
        ld hl,frame_buf
        ld de,nt_buf
        ld bc,PF_BYTES
        ldir
        xor a
        ld (nt_head),a
        ret

compose:
        ld a,(full_dirty)
        or a
        jr z,.inc
        ; ---- reconstrucción completa
        xor a
        ld (full_dirty),a
        ld (shot_savedn),a
        ld (q_on),a
        ld (cell_qn),a
        call ring_copy
        call boss_overlay
        call draw_msgs
        call shots_draw
        ld a,1
        ld (blit_full),a
        ret
.inc:   ; ---- solo cambian los disparos: restaurar en orden inverso y volver a pintar
        ld a,1
        ld (q_on),a
        ld a,(shot_savedn)
        or a
        jr z,.nr
        ld b,a
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,de            ; *3
        ld de,shot_saved-3
        add hl,de            ; última entrada
.rs:    push bc
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        push hl
        ld hl,frame_buf
        add hl,de
        ld (hl),a
        call queue_cell
        pop hl
        ld de,-5
        add hl,de
        pop bc
        djnz .rs
.nr:    xor a
        ld (shot_savedn),a
        jp shots_draw

; DE = desplazamiento en el área de juego, A = tile. Destruye BC, HL.
queue_cell:
        ld c,a
        ld a,(cell_qn)
        cp 24
        jr c,.ok
        ld a,1
        ld (full_dirty),a    ; cola llena: el próximo cuadro se redibuja entero
        ret
.ok:    ld l,a
        inc a
        ld (cell_qn),a
        ld h,0
        ld b,h
        push de
        ld d,h
        ld e,l
        add hl,hl
        add hl,de            ; *3
        ld de,cell_q
        add hl,de
        pop de
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (hl),c
        ret

; Pinta los disparos sobre cielo/estrella, guardando lo que había debajo.
shots_draw:
        ld ix,shots
        ld b,SHOT_N
.s:     push bc
        ld a,(ix+S_ACT)
        or a
        jr z,.sn
        ld a,(ix+S_LVL)
        cp 3
        ld c,T_SHOT_THIN
        jr nz,.thin
        ld c,T_SHOT_THICK
.thin:  ld a,(ix+S_R1)
        ld e,(ix+S_O1)
        call .put
        ld a,(ix+S_R2)
        ld e,(ix+S_O2)
        call .put
.sn:    ld de,SHOT_SZ
        add ix,de
        pop bc
        djnz .s
        ret
; A = fila (FFh nada), E = desplazamiento, C = tile base. Conserva IX y C.
.put:   cp 0FFh
        ret z
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(ix+S_COL)
        add a,l
        ld l,a
        jr nc,.p1
        inc h
.p1:    ld (put_off),hl
        ld a,c
        add a,e
        ld (put_tile),a
        ld de,frame_buf
        add hl,de
        ld a,(hl)
        cp 4
        ret nc               ; solo sobre cielo o estrella
        ld b,a
        ld a,(shot_savedn)
        cp 6
        jr c,.sv
        ld a,1
        ld (full_dirty),a
        ret
.sv:    ld a,(put_tile)
        ld (hl),a
        ld a,(shot_savedn)
        inc a
        ld (shot_savedn),a
        dec a
        ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ld de,shot_saved
        add hl,de
        ld de,(put_off)
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (hl),b
        ld a,(q_on)
        or a
        ret z
        ld a,(put_tile)
        push bc
        call queue_cell
        pop bc
        ret

; Mensajes sobre frame_buf.
draw_msgs:
        ld hl,(msg_ptr)
        ld a,h
        or l
        jr z,.m2
        ld a,(msg_row)
        ld c,a
        ld a,(msg_col)
        call .text
.m2:    ld hl,(msg2_ptr)
        ld a,h
        or l
        ret z
        ld a,(msg2_row)
        ld c,a
        ld a,(msg2_col)
; HL = texto, C = fila, A = columna
.text:  push hl
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld e,a
        ld d,0
        add hl,de
        ld de,frame_buf
        add hl,de
        ex de,hl
        pop hl
.tl:    ld a,(hl)
        cp 0FFh
        ret z
        ld (de),a
        inc hl
        inc de
        jr .tl

; ---------------------------------------------------------------- jugador
player_reset:
        ld hl,24*256
        ld (px),hl
        ld hl,64*256
        ld (py),hl
        ld a,1
        ld (pdir),a
        xor a
        ld (pfire_cd),a
        ld (pdead),a
        ld a,100
        ld (pinv),a
        ret

; Lee la celda de nt_buf / jefe en el píxel (B = x, C = y). Devuelve Z si es libre.
; Destruye A, DE, HL.
solid_at:
        ld a,c
        cp 144
        jr nc,.free
        and 0F8h
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl            ; fila*32 = (y/8)*32 = (y&F8)*4
        ld a,b
        rrca
        rrca
        rrca
        and 1Fh
        ld e,a
        ld d,0
        add hl,de
        ld de,frame_buf
        add hl,de
        ld a,(hl)
        cp 64
        jr c,.free
        ; géiseres: sólidos solo si están activos
        ld e,a
        ld a,(phase)
        cp 3
        jr nz,.solid
        ld a,e
        cp T_GEY
        jr z,.gey
        cp T_GEYT
        jr nz,.solid
.gey:   ld a,(gey_state)
        cp 2
        jr z,.solid
.free:  xor a
        ret
.solid: or 1
        ret

player_update:
        ld a,(pdead)
        or a
        jp nz,player_dying
        ld a,(pinv)
        or a
        jr z,.ni
        dec a
        ld (pinv),a
.ni:    ld a,(joy)
        ld c,a
        ; velocidad: diagonal normalizada
        ld de,0199h
        and 3
        jr z,.sp
        ld a,c
        and 0Ch
        jr z,.sp
        ld de,0121h
.sp:    ; horizontal
        ld hl,(px)
        bit IN_LEFT,c
        jr z,.nl
        or a
        sbc hl,de
        jr nc,.nl
        ld hl,0
.nl:    bit IN_RIGHT,c
        jr z,.nr
        add hl,de
        jr c,.cr
        ld a,h
        cp 240
        jr c,.nr
.cr:    ld hl,240*256
.nr:    ld (px),hl
        ; vertical
        ld hl,(py)
        bit IN_UP,c
        jr z,.nu
        or a
        sbc hl,de
        jr nc,.nu
        ld hl,0
.nu:    bit IN_DOWN,c
        jr z,.nd
        add hl,de
        ld a,h
        cp 128
        jr c,.nd
        ld hl,128*256
.nd:    ld (py),hl
        ; orientación: la marca el último lado pulsado, sin relación con el disparo
        bit IN_LEFT,c
        jr z,.o1
        ld a,0FFh
        ld (pdir),a
.o1:    bit IN_RIGHT,c
        jr z,.fire
        ld a,1
        ld (pdir),a
.fire:  ; botón 1 siempre a la derecha, botón 2 siempre a la izquierda
        ld a,(pfire_cd)
        or a
        jr z,.cd0
        dec a
        ld (pfire_cd),a
        jr .coll
.cd0:   ld a,c
        and (1<<IN_FIRE)|(1<<IN_FIRE2)
        jr z,.coll
        cp (1<<IN_FIRE)|(1<<IN_FIRE2)
        jr nz,.one
        ld a,(fire_alt)      ; los dos a la vez: alternan
        xor 1
        ld (fire_alt),a
        ld a,1
        jr z,.go
        ld a,0FFh
        jr .go
.one:   cp 1<<IN_FIRE
        ld a,1
        jr z,.go
        ld a,0FFh
.go:    push bc
        call fire_volley
        pop bc
.coll:  ; colisión con el escenario y el jefe (caja 10x10)
        ld a,(pinv)
        or a
        ret nz
        ld a,(px+1)
        add a,3
        ld b,a
        ld a,(py+1)
        add a,3
        ld c,a
        call solid_at
        jr nz,.hit
        ld a,b
        add a,9
        ld b,a
        call solid_at
        jr nz,.hit
        ld a,c
        add a,9
        ld c,a
        call solid_at
        jr nz,.hit
        ld a,b
        sub 9
        ld b,a
        call solid_at
        ret z
.hit:   jp player_hit

; A = dirección (1 o FFh). Crea una ráfaga si hay hueco.
fire_volley:
        ld b,a
        ld ix,shots
        ld c,SHOT_N
.f:     ld a,(ix+S_ACT)
        or a
        jr z,.got
        ld de,SHOT_SZ
        add ix,de
        dec c
        jr nz,.f
        ret
.got:   ld (ix+S_DIR),b
        ld a,(px+1)
        bit 7,b
        jr nz,.left
        add a,16
        jr c,.no
        jr .colc
.left:  sub 8
        jr c,.no
.colc:  rrca
        rrca
        rrca
        and 1Fh
        ld (ix+S_COL),a
        ld a,(weapon)
        ld (ix+S_LVL),a
        cp 1
        ld a,(py+1)
        jr nz,.two
        add a,6
        call .ro
        ld (ix+S_R1),d
        ld (ix+S_O1),e
        ld (ix+S_R2),0FFh
        jr .ok
.two:   add a,2
        push af
        call .ro
        ld (ix+S_R1),d
        ld (ix+S_O1),e
        pop af
        add a,8
        call .ro
        ld (ix+S_R2),d
        ld (ix+S_O2),e
.ok:    ld (ix+S_ACT),1
        ld a,10
        ld (pfire_cd),a
        ld a,(ix+S_DIR)
        call missile_launch
        ld a,SFX_SHOT
        jp sfx_play
.no:    ret
; A = y en píxeles -> D = fila, E = desplazamiento (0-6)
.ro:    ld e,a
        rrca
        rrca
        rrca
        and 1Fh
        ld d,a
        ld a,e
        and 7
        cp 7
        jr nz,.r6
        dec a
.r6:    ld e,a
        ld a,d
        cp ROWS
        ret c
        ld d,0FFh
        ret

player_hit:
        ld a,(dbg_inv)
        or a
        ret nz
        ld a,(pinv)
        or a
        ret nz
        ld a,(pdead)
        or a
        ret nz
        ld a,(shield)
        or a
        jr z,.die
        xor a
        ld (shield),a
        ld a,60
        ld (pinv),a
        ld a,1
        ld (hud_dirty),a
        ld a,SFX_HIT
        jp sfx_play
.die:   ld a,70
        ld (pdead),a
        ld a,(px+1)
        ld b,a
        ld a,(py+1)
        ld c,a
        call spawn_expl
        ld a,SFX_PDEATH
        call sfx_play
        ld a,(weapon)
        dec a
        jr nz,.w
        inc a
.w:     ld (weapon),a
        cp 3
        ret z
        xor a
        ld (has_missile),a
        ret

player_dying:
        dec a
        ld (pdead),a
        ret nz
        ld a,(lives)
        dec a
        ld (lives),a
        ld a,1
        ld (hud_dirty),a
        ld a,(lives)
        or a
        jp z,game_over
        call player_reset
        ; limpia las balas enemigas al reaparecer
        ld hl,bullets
        ld bc,BUL_N*BUL_SZ
        xor a
        jp memset

; ---------------------------------------------------------------- ráfagas del jugador
shots_update:
        ld ix,shots
        ld b,SHOT_N
.l:     push bc
        ld a,(ix+S_ACT)
        or a
        jr z,.n
        ld a,(ix+S_COL)
        add a,(ix+S_DIR)
        cp 32
        jr nc,.kill
        ld (ix+S_COL),a
        ld a,(ix+S_R1)
        ld e,(ix+S_O1)
        call dash_check
        jr z,.d1
        ld (ix+S_R1),0FFh
.d1:    ld a,(ix+S_R2)
        ld e,(ix+S_O2)
        call dash_check
        jr z,.d2
        ld (ix+S_R2),0FFh
.d2:    ld a,(ix+S_R1)
        and (ix+S_R2)
        inc a
        jr nz,.n
.kill:  ld (ix+S_ACT),0
.n:     ld de,SHOT_SZ
        add ix,de
        pop bc
        djnz .l
        ret

; IX = ráfaga, A = fila (FFh nada), E = desplazamiento. NZ si el trazo choca. Conserva IX.
dash_check:
        cp 0FFh
        ret z                ; Z: nada que comprobar (A=FFh, cp FFh -> Z)
        ld d,a               ; D = fila, E = desplazamiento
        ; jefe
        ld a,(boss_state)
        cp BS_FIGHT
        jr nz,.terrain
        ld a,(ix+S_COL)
        ld hl,boss_col
        sub (hl)
        jr c,.terrain
        ld hl,boss_w
        cp (hl)
        jr nc,.terrain
        ld c,a               ; columna relativa
        ld a,d
        ld hl,boss_row
        sub (hl)
        jr c,.terrain
        ld hl,boss_h
        cp (hl)
        jr nc,.terrain
        ld b,a               ; fila relativa
        push de
        call boss_shot       ; devuelve A=0 pasa, A<>0 absorbido
        pop de
        or a
        ret nz
        jr .enemies
.terrain:
        ld l,d
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(ix+S_COL)
        add a,l
        ld l,a
        jr nc,.t1
        inc h
.t1:    ld bc,frame_buf
        add hl,bc
        ld a,(hl)
        cp 64
        jr c,.enemies
        ld c,a
        ld a,(phase)
        cp 3
        jr nz,.solid
        ld a,c
        cp T_GEY
        jr z,.g
        cp T_GEYT
        jr nz,.solid
.g:     jr .enemies          ; el chorro del géiser no frena los disparos
.solid: or 1
        ret
.enemies:
        ; caja del trazo: x = col*8 .. +7, y = fila*8+desp .. +2
        ld a,(ix+S_COL)
        add a,a
        add a,a
        add a,a
        ld (dash_x),a
        ld a,d
        add a,a
        add a,a
        add a,a
        add a,e
        ld (dash_y),a
        push ix
        ld iy,enemies
        ld b,ENEMY_N
.e:     ld a,(iy+E_TYPE)
        cp 0FFh
        jr z,.en
        ; x: enemigo x+2 .. x+13 contra dash_x .. dash_x+7
        ld a,(iy+E_X)
        add a,2
        ld c,a
        ld a,(dash_x)
        add a,7
        cp c
        jr c,.en
        ld a,c
        add a,11
        ld c,a
        ld a,(dash_x)
        cp c
        jr z,.ex
        jr nc,.en
.ex:    ld a,(iy+E_Y)
        add a,2
        ld c,a
        ld a,(dash_y)
        add a,2
        cp c
        jr c,.en
        ld a,c
        add a,11
        ld c,a
        ld a,(dash_y)
        cp c
        jr z,.hit
        jr nc,.en
.hit:   pop ix
        push ix
        ld a,(ix+S_LVL)
        cp 3
        ld a,1
        jr nz,.dmg
        inc a
.dmg:   call enemy_damage
        pop ix
        or 1
        ret
.en:    ld de,ENEMY_SZ
        add iy,de
        djnz .e
        pop ix
        xor a
        ret

; IY = enemigo, A = daño.
enemy_damage:
        ld c,a
        ld a,(iy+E_HP)
        sub c
        jr z,.dead
        jr c,.dead
        ld (iy+E_HP),a
        set 7,(iy+E_FLAGS)
        ld a,SFX_HIT
        jp sfx_play
.dead:  ld (iy+E_TYPE),0FFh
        ld b,(iy+E_X)
        ld c,(iy+E_Y)
        push bc
        call spawn_expl
        pop bc
        bit 0,(iy+E_FLAGS)
        call nz,spawn_capsule
        ld a,(iy+E_P2)        ; tipo guardado al crear
        ld e,a
        ld d,0
        ld hl,fam_points
        add hl,de
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        call add_score
        ld a,SFX_EXPL
        jp sfx_play
fam_points: dw 0010h,0010h,0025h,0025h,0025h,0050h,0050h

; ---------------------------------------------------------------- misil (arma al máximo)
; Cae en diagonal, recorre las superficies, sube escalones de una celda y revienta
; contra las paredes o al tocar un enemigo (2 de daño).
missile_launch:                ; A = dirección (1 derecha, FFh izquierda)
        ld c,a
        ld a,(has_missile)
        or a
        ret z
        ld a,(mis_act)
        or a
        ret nz
        ld a,c
        ld (mis_dir),a
        xor a
        ld (mis_state),a
        ld a,(px+1)
        bit 7,c
        jr nz,.l
        add a,8
        ret c
        jr .x
.l:     sub 0
.x:     ld (mis_x),a
        ld a,(py+1)
        add a,8
        ld (mis_y),a
        ld a,1
        ld (mis_act),a
        ret

; Punto de avance: B = x del borde delantero (+8 a la derecha, -1 a la izquierda).
mis_front:
        ld a,(mis_dir)
        bit 7,a
        ld a,(mis_x)
        jr nz,.l
        add a,8
        ld b,a
        ret
.l:     dec a
        ld b,a
        ret

missile_update:
        ld a,(mis_act)
        or a
        ret z
        ld a,(mis_dir)
        add a,a              ; +2 o -2
        ld c,a
        ld a,(mis_x)
        add a,c
        cp 248
        jp nc,.off           ; fuera por la derecha o por la izquierda (vuelta a 254-255)
        cp 2
        jp c,.off
        ld (mis_x),a
        ld a,(mis_state)
        or a
        jr nz,.crawl
        ; cayendo
        ld a,(mis_y)
        add a,2
        cp 136
        jp nc,.off
        ld (mis_y),a
        ld a,(mis_x)
        add a,4
        ld b,a
        ld a,(mis_y)
        add a,8
        ld c,a
        call solid_at
        jr z,.hit
        ld a,(mis_y)
        add a,8
        and 0F8h
        sub 8
        ld (mis_y),a
        ld a,1
        ld (mis_state),a
        jr .hit
.crawl: ; pared delante: subir un escalón si hay hueco, si no, reventar
        call mis_front
        ld a,(mis_y)
        add a,4
        ld c,a
        call solid_at
        jr z,.below
        call mis_front
        ld a,(mis_y)
        sub 4
        jr c,.boom
        ld c,a
        call solid_at
        jr nz,.boom
        ld a,(mis_y)
        sub 8
        ld (mis_y),a
        jr .hit
.below: ; sin suelo debajo: vuelve a caer
        ld a,(mis_x)
        add a,4
        ld b,a
        ld a,(mis_y)
        add a,9
        ld c,a
        call solid_at
        jr nz,.hit
        xor a
        ld (mis_state),a
.hit:   ; enemigos
        ld iy,enemies
        ld b,ENEMY_N
.e:     ld a,(iy+E_TYPE)
        cp 0FFh
        jr z,.en
        ld a,(mis_x)
        sub (iy+E_X)
        jr nc,.a1
        neg
.a1:    cp 12
        jr nc,.en
        ld a,(mis_y)
        sub (iy+E_Y)
        jr nc,.a2
        neg
.a2:    cp 12
        jr nc,.en
        ld a,2
        call enemy_damage
        jr .boom
.en:    ld de,ENEMY_SZ
        add iy,de
        djnz .e
        ret
.boom:  ld a,(mis_x)
        ld b,a
        ld a,(mis_y)
        ld c,a
        call spawn_expl
.off:   xor a
        ld (mis_act),a
        ret

; ---------------------------------------------------------------- explosiones y cápsulas
; B = x, C = y
spawn_expl:
        ld hl,expls
        ld e,EXPL_N
.l:     ld a,(hl)
        or a
        jr z,.got
        inc hl
        inc hl
        inc hl
        inc hl
        dec e
        jr nz,.l
        ret
.got:   ld (hl),18
        inc hl
        ld (hl),b
        inc hl
        ld (hl),c
        ret

expl_update:
        ld hl,expls
        ld b,EXPL_N
.l:     ld a,(hl)
        or a
        jr z,.n
        dec (hl)
.n:     inc hl
        inc hl
        inc hl
        inc hl
        djnz .l
        ret

; B = x, C = y
spawn_capsule:
        ld a,(cap_act)
        or a
        ret nz
        ld a,1
        ld (cap_act),a
        ld a,b
        ld (cap_x),a
        ld a,c
        ld (cap_y),a
        xor a
        ld (cap_xf),a
        ld a,(cap_seq)
        inc a
        cp 5
        jr c,.s
        xor a
.s:     ld (cap_seq),a
        ld e,a
        ld d,0
        ld hl,cap_order
        add hl,de
        ld a,(hl)
        ld (cap_type),a
        ret
cap_order: db 0,0,1,0,0        ; P, P, S, P, P (0 = P, 1 = S)

cap_update:
        ld a,(cap_act)
        or a
        ret z
        ld a,(cap_xf)
        sub 128
        ld (cap_xf),a
        ld a,(cap_x)
        sbc a,0
        ld (cap_x),a
        cp 248
        jr c,.ok
        xor a
        ld (cap_act),a
        ret
.ok:    ; recogida: solape amplio de 16x16
        ld b,a
        ld a,(pdead)
        or a
        ret nz
        ld a,(px+1)
        sub b
        jr nc,.p1
        neg
.p1:    cp 14
        ret nc
        ld a,(cap_y)
        ld b,a
        ld a,(py+1)
        sub b
        jr nc,.p2
        neg
.p2:    cp 14
        ret nc
        xor a
        ld (cap_act),a
        ld a,1
        ld (hud_dirty),a
        ld a,SFX_CAPS
        call sfx_play
        ld a,(cap_type)
        cp 1
        jr z,.shield
        ld a,(weapon)
        cp 3
        jr nc,.max
        inc a
        ld (weapon),a
        ret
.max:   ld a,(has_missile)
        or a
        jr nz,.pts
        inc a
        ld (has_missile),a
        ret
.shield:
        ld a,1
        ld (shield),a
        ret
.pts:   ld de,0050h
        jp add_score

; ---------------------------------------------------------------- director de oleadas
director:
        ; ¿llega una oleada nueva?
        ld hl,(wave_ptr)
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld a,d
        and e
        inc a
        jr z,.tick           ; FFFFh: no hay más
        ld hl,(scroll_col)
        ld bc,31
        add hl,bc
        or a
        sbc hl,de
        jr c,.tick
        ; buscar hueco de generador
        ld ix,spawners
        ld b,SPAWN_N
.f:     ld a,(ix+0)
        or a
        jr z,.got
        ld de,SPAWN_SZ
        add ix,de
        djnz .f
        jr .tick
.got:   ld hl,(wave_ptr)
        inc hl
        inc hl
        ld a,(hl)
        ld (ix+1),a          ; familia
        inc hl
        ld a,(hl)
        ld (ix+2),a          ; y
        inc hl
        ld a,(hl)
        ld (ix+3),a          ; cuenta
        inc hl
        ld a,(hl)
        ld (ix+4),a          ; separación
        inc hl
        ld a,(hl)
        ld (ix+6),a          ; banderas
        inc hl
        ld (wave_ptr),hl
        ld (ix+5),1
        ld (ix+7),0
        ld (ix+0),1
.tick:  ld ix,spawners
        ld b,SPAWN_N
.t:     push bc
        ld a,(ix+0)
        or a
        jr z,.tn
        dec (ix+5)
        jr nz,.tn
        call spawn_enemy     ; NZ si no hubo hueco
        jr z,.sp
        ld (ix+5),1
        inc (ix+7)
        ld a,(ix+7)
        cp 30
        jr c,.tn
.sp:    ld (ix+7),0
        res 0,(ix+6)         ; solo el primero lleva cápsula
        ld a,(ix+4)
        ld (ix+5),a
        dec (ix+3)
        jr nz,.tn
        ld (ix+0),0
.tn:    ld de,SPAWN_SZ
        add ix,de
        pop bc
        djnz .t
        ret

; IX = generador. Devuelve Z si creó el enemigo. Conserva IX.
spawn_enemy:
        ld iy,enemies
        ld b,ENEMY_N
.f:     ld a,(iy+E_TYPE)
        cp 0FFh
        jr z,.got
        ld de,ENEMY_SZ
        add iy,de
        djnz .f
        or 1
        ret
.got:   push iy
        pop hl
        ld b,ENEMY_SZ
        xor a
.z:     ld (hl),a
        inc hl
        djnz .z
        ld a,(ix+1)
        ld (iy+E_TYPE),a
        ld (iy+E_P2),a
        ld (iy+E_X),240
        ld a,(ix+2)
        ld (iy+E_Y),a
        ld a,(ix+6)
        and 1
        ld (iy+E_FLAGS),a
        ; datos de la familia: PV, vx, vy, banderas
        ld a,(iy+E_TYPE)
        add a,a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,fam_init
        add hl,de
        ld a,(hl)
        ld (iy+E_HP),a
        inc hl
        ld a,(hl)
        ld (iy+E_VXL),a
        inc hl
        ld a,(hl)
        ld (iy+E_VXH),a
        inc hl
        ld a,(hl)
        ld (iy+E_VYL),a
        inc hl
        ld a,(hl)
        ld (iy+E_VYH),a
        inc hl
        ld a,(hl)
        or (iy+E_FLAGS)
        ld (iy+E_FLAGS),a
        inc hl
        ld a,(hl)
        ld (iy+E_TIMER),a
        ld a,(iy+E_Y)
        ld (iy+E_P1),a        ; y base (serpiente)
        ; murciélago y avispa: en la mitad inferior empiezan hacia arriba
        ld a,(iy+E_TYPE)
        cp FAM_WASP+1
        jr nc,.done
        ld a,(iy+E_Y)
        cp 72
        jr c,.done
        call neg_vy
        ld (iy+E_STATE),1
.done:  xor a
        ret

; PV, vx (8.8), vy (8.8), banderas, temporizador, relleno
fam_init:
        db 1, 80h,0FEh, 00h,01h, 0, 0, 0       ; murciélago: -1.5 / +1.0
        db 1, 00h,0FFh, 40h,01h, 0, 24, 0      ; avispa: -1.0 / ±1.25
        db 2, 0C0h,0FDh, 0,0, 0, 0, 0          ; lobo: -2.25
        db 3, 0,0, 0,0, 2, 60, 0               ; escorpión: anclado
        db 3, 00h,0FFh, 0,0, 0, 0, 0           ; serpiente: -1.0, onda
        db 5, 00h,0FFh, 0,0, 0, 0, 0           ; león menor
        db 4, 0,0, 0,0, 2, 80, 0               ; flor-torreta: anclada

; ---------------------------------------------------------------- enemigos
enemies_update:
        ld iy,enemies
        ld b,ENEMY_N
.l:     push bc
        ld a,(iy+E_TYPE)
        cp 0FFh
        jr z,.n
        res 7,(iy+E_FLAGS)
        inc (iy+E_ANIM)
        ld e,a
        ld d,0
        ld hl,fam_code
        add hl,de
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        call .jp
        ld a,(iy+E_TYPE)
        cp 0FFh
        jr z,.n
        call e_move
        ld a,(iy+E_TYPE)
        cp 0FFh
        jr z,.n
        call e_avoid
        call e_touch
.n:     ld de,ENEMY_SZ
        add iy,de
        pop bc
        djnz .l
        ret
.jp:    jp (hl)
fam_code: dw f_bat,f_wasp,f_none,f_scorp,f_serp,f_lion,f_flower

f_none: ret

f_bat:  ; arco: la velocidad vertical se invierte poco a poco
        ld a,(iy+E_STATE)
        cp 1
        ld de,-10
        jr nz,.a
        ld de,10
.a:     ld l,(iy+E_VYL)
        ld h,(iy+E_VYH)
        add hl,de
        ld (iy+E_VYL),l
        ld (iy+E_VYH),h
        ret

f_wasp: call e_shoot_tick
        dec (iy+E_TIMER)
        ret nz
        ld (iy+E_TIMER),24
        jp neg_vy

; Disparo apuntado cada 128 cuadros si está en la zona central. Conserva IY.
e_shoot_tick:
        ld a,(iy+E_ANIM)
        and 127
        cp 64
        ret nz
        ld a,(iy+E_X)
        cp 216
        ret nc
        cp 40
        ret c
        ld b,(iy+E_X)
        ld c,(iy+E_Y)
        jp fire_aimed

; Invierte la velocidad vertical de IY. Destruye A, HL.
neg_vy: ld a,(iy+E_VYL)
        cpl
        ld l,a
        ld a,(iy+E_VYH)
        cpl
        ld h,a
        inc hl
        ld (iy+E_VYL),l
        ld (iy+E_VYH),h
        ret

f_serp: call e_shoot_tick
        ld a,(iy+E_ANIM)
        add a,a
        and 3Fh
        ld e,a
        ld d,0
        ld hl,sine64
        add hl,de
        ld a,(iy+E_P1)
        add a,(hl)
        ld (iy+E_Y),a
        ret
sine64: db 0,3,6,9,12,14,16,18,19,20,20,20,19,18,16,14,12,9,6,3,0,-3,-6,-9,-12,-14,-16,-18,-19,-20,-20,-20
        db -19,-18,-16,-14,-12,-9,-6,-3,0,3,6,9,12,14,16,18,19,20,20,20,19,18,16,14,12,9,6,3,0,-3,-6,-9

f_lion: ld a,(iy+E_STATE)
        or a
        jr nz,.s1
        ld a,(iy+E_X)
        cp 196
        ret nc
        ld (iy+E_STATE),1
        ld (iy+E_TIMER),30
        xor a
        ld (iy+E_VXL),a
        ld (iy+E_VXH),a
        ret
.s1:    cp 1
        ret nz
        set 7,(iy+E_FLAGS)   ; rugido: parpadea
        dec (iy+E_TIMER)
        ret nz
        ld (iy+E_STATE),2
        ld (iy+E_VXL),0
        ld (iy+E_VXH),0FCh   ; -4
        ; ruge y dispara un abanico de 3 antes de cargar
        ld b,(iy+E_X)
        ld c,(iy+E_Y)
        push bc
        call aim_dir
        pop bc
        dec a
        ld e,a
        ld d,3
.fan:   push de
        push bc
        ld a,e
        call spawn_bullet
        pop bc
        pop de
        inc e
        dec d
        jr nz,.fan
        ret

f_scorp:
        dec (iy+E_TIMER)
        ret nz
        ld a,90
        call diff_time
        ld (iy+E_TIMER),a
        ld a,(iy+E_X)
        cp 232
        ret nc
        cp 24
        ret c
        ld b,(iy+E_X)
        ld c,(iy+E_Y)
        jp fire_aimed

f_flower:
        dec (iy+E_TIMER)
        jr nz,.st
        ld a,110
        call diff_time
        ld (iy+E_TIMER),a
.st:    ld a,(iy+E_TIMER)
        cp 30
        ld (iy+E_STATE),0
        ret nc
        ld (iy+E_STATE),1     ; abierta (aviso de mordida)
        cp 12
        ret nz
        ld a,(iy+E_X)
        cp 232
        ret nc
        ld b,(iy+E_X)
        ld c,(iy+E_Y)
        jp fire_aimed

; A = cuadros -> en experto x0,8. Destruye B.
diff_time:
        ld b,a
        ld a,(difficulty)
        or a
        ld a,b
        ret z
        srl b
        srl b
        sub b
        ret

; Mueve IY según su velocidad y lo libera al salir de pantalla.
e_move:
        ld a,(iy+E_X)
        ld (old_x),a
        ld l,(iy+E_XF)
        ld h,(iy+E_X)
        ld e,(iy+E_VXL)
        ld d,(iy+E_VXH)
        add hl,de
        ld (iy+E_XF),l
        ld (iy+E_X),h
        ; salida por la izquierda: se movía a la izquierda y x creció
        bit 7,d
        jr z,.y
        ld a,(old_x)
        cp h
        jr c,.free
.y:     ld l,(iy+E_YF)
        ld h,(iy+E_Y)
        ld e,(iy+E_VYL)
        ld d,(iy+E_VYH)
        add hl,de
        ld (iy+E_YF),l
        ld (iy+E_Y),h
        ld a,h
        cp 140
        ret c
.free:  ld (iy+E_TYPE),0FFh
        ret

; Regla común: un enemigo volador nunca se mete en el escenario; se le empuja hacia el pasillo.
e_avoid:
        bit 1,(iy+E_FLAGS)
        ret nz
        ld a,(iy+E_X)
        add a,8
        ld b,a
        ; borde que mira al escenario más cercano (techo arriba, suelo abajo)
        ld a,(iy+E_Y)
        cp 64
        ld c,2
        jr c,.edge
        ld c,14
.edge:  add a,c
        ld c,a
        call solid_at
        ret z
        ld a,(iy+E_Y)
        cp 64
        ld d,3
        jr c,.dn
        ld d,-3
.dn:    add a,d
        ld (iy+E_Y),a
        ld a,(iy+E_P1)       ; base de la serpiente
        add a,d
        ld (iy+E_P1),a
        ; si la velocidad vertical apunta hacia el escenario, invertirla
        ld a,(iy+E_VYH)
        ld e,(iy+E_VYL)
        or e
        ret z
        ld a,(iy+E_VYH)
        bit 7,d
        jr nz,.wasdown       ; empujado hacia arriba: chocó abajo
        bit 7,a
        ret z                ; ya va hacia abajo
        jp neg_vy
.wasdown:
        bit 7,a
        ret nz
        jp neg_vy

; Contacto enemigo-jugador.
e_touch:
        ld a,(pdead)
        or a
        ret nz
        ld a,(px+1)
        sub (iy+E_X)
        jr nc,.a
        neg
.a:     cp 11
        ret nc
        ld a,(py+1)
        sub (iy+E_Y)
        jr nc,.b
        neg
.b:     cp 11
        ret nc
        jp player_hit

; ---------------------------------------------------------------- balas enemigas
; B = x, C = y del tirador (esquina del sprite). Apunta al jugador.
fire_aimed:
        call aim_dir         ; A = dirección 0-15
        ld b,(iy+E_X)
        ld c,(iy+E_Y)
; B = x, C = y, A = dirección (0-15). Destruye todo menos IX/IY.
spawn_bullet:
        push ix
        ld e,a
        ld ix,bullets
        ld d,BUL_N
.f:     ld a,(ix+B_ACT)
        or a
        jr z,.got
        push de
        ld de,BUL_SZ
        add ix,de
        pop de
        dec d
        jr nz,.f
        pop ix
        ret
.got:   ld (ix+B_ACT),1
        ld a,b
        add a,4
        ld (ix+B_X),a
        ld a,c
        add a,4
        ld (ix+B_Y),a
        ld (ix+B_XF),0
        ld (ix+B_YF),0
        ld a,e
        and 15
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,dir16
        ld a,(bul_fast)
        or a
        jr z,.s
        ld hl,dir16f
.s:     add hl,de
        ld a,(hl)
        ld (ix+B_VXL),a
        inc hl
        ld a,(hl)
        ld (ix+B_VXH),a
        inc hl
        ld a,(hl)
        ld (ix+B_VYL),a
        inc hl
        ld a,(hl)
        ld (ix+B_VYH),a
        pop ix
        ret

; B = x, C = y del origen. Devuelve A = dirección 0-15 hacia el jugador (y hacia abajo = +).
; Destruye A, BC, DE, HL.
aim_dir:
        ld a,(px+1)
        srl a
        ld d,a
        ld a,b
        srl a
        ld e,a
        ld a,d
        sub e
        ld (aim_dx),a
        bit 7,a
        jr z,.ax
        neg
.ax:    ld (aim_ax),a
        ld a,(py+1)
        srl a
        ld d,a
        ld a,c
        srl a
        ld e,a
        ld a,d
        sub e
        ld (aim_dy),a
        bit 7,a
        jr z,.ay
        neg
.ay:    ld (aim_ay),a
        ld b,0
        ; 5ay < ax -> q=0
        ld a,(aim_ay)
        call .mul5
        ld a,(aim_ax)
        call .cmp1
        jr c,.q
        inc b
        ; 3ay < 2ax -> q=1
        ld a,(aim_ay)
        call .mul3
        ld a,(aim_ax)
        call .mul2de
        or a
        sbc hl,de
        jr c,.q
        inc b
        ; 2ay < 3ax -> q=2
        ld a,(aim_ay)
        call .mul2
        push hl
        ld a,(aim_ax)
        call .mul3
        ex de,hl
        pop hl
        or a
        sbc hl,de
        jr c,.q
        inc b
        ; ay < 5ax -> q=3
        ld a,(aim_ax)
        call .mul5
        ex de,hl
        ld a,(aim_ay)
        ld l,a
        ld h,0
        or a
        sbc hl,de
        jr c,.q
        inc b
.q:     ld a,(aim_dx)
        bit 7,a
        jr nz,.dxn
        ld a,(aim_dy)
        bit 7,a
        ld a,b
        ret z
        neg
        and 15
        ret
.dxn:   ld a,(aim_dy)
        bit 7,a
        ld a,8
        jr nz,.dyn
        sub b
        ret
.dyn:   add a,b
        and 15
        ret
.mul2:  ld l,a
        ld h,0
        add hl,hl
        ret
.mul3:  ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,de
        ret
.mul5:  ld l,a
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ret
.mul2de:
        ld e,a
        ld d,0
        ex de,hl
        add hl,hl
        ex de,hl
        ret
.cmp1:  ld e,a
        ld d,0
        or a
        sbc hl,de
        ret

; 16 direcciones (sentido horario desde +x, y hacia abajo). Velocidad 1,5 y 3.
dir16:  dw 384,0, 355,147, 272,272, 147,355, 0,384, -147,355, -272,272, -355,147
        dw -384,0, -355,-147, -272,-272, -147,-355, 0,-384, 147,-355, 272,-272, 355,-147
dir16f: dw 768,0, 710,294, 543,543, 294,710, 0,768, -294,710, -543,543, -710,294
        dw -768,0, -710,-294, -543,-543, -294,-710, 0,-768, 294,-710, 543,-543, 710,-294

bullets_update:
        ld ix,bullets
        ld b,BUL_N
.l:     push bc
        ld a,(ix+B_ACT)
        or a
        jp z,.n
        ld a,(ix+B_X)
        ld (old_x),a
        ld l,(ix+B_XF)
        ld h,(ix+B_X)
        ld e,(ix+B_VXL)
        ld d,(ix+B_VXH)
        add hl,de
        ld (ix+B_XF),l
        ld (ix+B_X),h
        ld a,(old_x)
        bit 7,d
        jr z,.r
        cp h
        jr c,.kill
        jr .y
.r:     cp h
        jr z,.y
        jr nc,.kill
.y:     ld l,(ix+B_YF)
        ld h,(ix+B_Y)
        ld e,(ix+B_VYL)
        ld d,(ix+B_VYH)
        add hl,de
        ld (ix+B_YF),l
        ld (ix+B_Y),h
        ld a,h
        cp 142
        jr nc,.kill
        ; impacto con el jugador: bala 4x4 en (x+1, y+1) contra caja 10x10
        ld a,(pdead)
        or a
        jr nz,.n
        ld a,(px+1)
        add a,3
        ld c,a
        ld a,(ix+B_X)
        add a,4
        cp c
        jr c,.n
        sub 4
        ld e,a
        ld a,c
        add a,9
        cp e
        jr c,.n
        ld a,(py+1)
        add a,3
        ld c,a
        ld a,(ix+B_Y)
        add a,4
        cp c
        jr c,.n
        sub 4
        ld e,a
        ld a,c
        add a,9
        cp e
        jr c,.n
        ld (ix+B_ACT),0
        call player_hit
        jr .n
.kill:  ld (ix+B_ACT),0
.n:     ld de,BUL_SZ
        add ix,de
        pop bc
        dec b
        jp nz,.l
        ret

; ---------------------------------------------------------------- géiseres (fase 3)
gey_update:
        ld a,(phase)
        cp 3
        ret nz
        ld hl,gey_timer
        dec (hl)
        ret nz
        ld a,(gey_state)
        inc a
        cp 3
        jr c,.s
        xor a
.s:     ld (gey_state),a
        ld e,a
        ld d,0
        ld hl,gey_len
        add hl,de
        ld a,(hl)
        ld (gey_timer),a
        ld a,1
        ld (gey_shown),a     ; pedir actualización de colores
        ret
gey_len: db 125,40,35

