; ================================================================ capa CPC 6128: fondo (doble pantalla)
; Todo se dibuja en la pantalla que no se ve (página page_h, desplazamiento sbase) y se cambia en el
; VSYNC. Cada pantalla guarda lo suyo: base del CRTC, cabeza del anillo pintada, cajas de sprites,
; textos y disparos, marcador y una copia de frame_buf (sin scroll, para ver qué ha cambiado).

; B = fila (0-17), C = columna (1-30): pinta la celda con el estado actual (una vez por cuadro).
cell_chk:
        ld a,b
        cp ROWS
        ret nc
        ld a,c
        or a
        ret z
        cp 31
        ret nc
        push bc
        push de
        ld a,(nt_head)
        add a,c
        and 1Fh
        ld (mp_rc),a
        ld a,b
        rrca
        rrca
        rrca
        ld e,a
        and 1Fh
        ld d,a
        ld a,e
        and 0E0h
        or c
        ld e,a
        push de
        ld a,b
        add a,3
        ld d,a
        ld e,c
        call scr_addr
        pop de
        ld (mp_scr),hl
        call mp_cell
        pop de
        pop bc
        ret

; DE = fila*32 + columna, mp_rc = columna del anillo, mp_scr = pantalla.
mp_cell:
        ld a,d
        add a,stamp/256
        ld h,a
        ld l,e
        ld a,(st_d)
        cp (hl)
        ret z
        ld (hl),a
        ld a,e
        and 0E0h
        ld l,a
        ld a,(mp_rc)
        or l
        ld l,a
        ld a,d
        add a,nt_buf/256
        ld h,a
        ld c,(hl)            ; tile del escenario
        ld hl,frame_buf
        add hl,de
        ld a,(hl)            ; lo que hay en el cuadro (escenario, jefe, disparo o texto)
        ld l,a
        ld h,tptr_lo/256
        ld e,(hl)
        inc h
        ld d,(hl)
        ld hl,(mp_scr)
        jp put_tile16

; Todo el área de juego.
full_pass:
        ld b,0
.r:     ld c,1
.c:     call cell_chk
        inc c
        ld a,c
        cp 31
        jr nz,.c
        inc b
        ld a,b
        cp ROWS
        jr nz,.r
        ret

; Sin scroll: celdas en las que frame_buf no coincide con la copia de esta pantalla (fbs).
fbs_pass:
        ld hl,frame_buf
        ld de,(fbs_ptr)
        ld b,0
.r:     ld c,0
.c:     ld a,(de)
        cp (hl)
        jr z,.s
        ld (de),a            ; (se rehace la copia abajo)
        push hl
        push de
        call cell_chk
        pop de
        pop hl
.s:     inc hl
        inc de
        inc c
        ld a,c
        cp 32
        jr nz,.c
        inc b
        ld a,b
        cp ROWS
        jr nz,.r
        ; copia
        ld hl,frame_buf
        ld de,(fbs_ptr)
        ld bc,PF_BYTES
        ldir
        ret

; Lista de lo superpuesto ahora (disparos guardados por el núcleo y los dos mensajes), como
; tramos (fila, columna, n) en ovl_cur; la del cuadro anterior pasa a ovl_old.
ovl_build:
        ld hl,ovl_cur
        ld de,ovl_old
        ld bc,OVL_MAX*3+1
        ldir
        ld ix,ovl_cur+1
        ld c,0
        ld a,(shot_savedn)
        or a
        jr z,.m
        ld b,a
        ld hl,shot_saved
.s:     ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        inc hl
        ld a,e
        and 1Fh
        ld (ix+1),a
        ld (ix+2),1
        ld a,e
        rlca
        rlca
        rlca
        and 7
        ld e,a
        ld a,d
        rlca
        rlca
        rlca
        or e
        ld (ix+0),a
        call .add
        djnz .s
.m:     ld hl,(msg_ptr)
        ld a,(msg_row)
        ld d,a
        ld a,(msg_col)
        call .msg
        ld hl,(msg2_ptr)
        ld a,(msg2_row)
        ld d,a
        ld a,(msg2_col)
        call .msg
        ld a,c
        ld (ovl_cur),a
        ret
.msg:   ld e,a
        ld a,h
        or l
        ret z
        push bc
        push de
        call strlen
        pop de
        pop bc
        or a
        ret z
        ld (ix+0),d
        ld (ix+1),e
        ld (ix+2),a
.add:   ld a,c
        cp OVL_MAX
        ret nc
        inc ix
        inc ix
        inc ix
        inc c
        ret

; HL = lista (n, tramos): pinta sus celdas (las que falten en este cuadro).
ovl_draw:
        ld a,(hl)
        or a
        ret z
        ld b,a
        inc hl
.t:     push bc
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld a,(hl)
        inc hl
        push hl
.k:     push af
        ld a,c
        or a
        jr z,.n
        cp 31
        jr nc,.n
        push bc
        call cell_chk
        pop bc
.n:     inc c
        pop af
        dec a
        jr nz,.k
        pop hl
        pop bc
        djnz .t
        ret


; Géiseres: gráficos según el estado y repintar sus celdas en esta pantalla.
gey_tiles:
        ld a,(gey_state)
        cp 2
        ld hl,(gey_gfx)
        jr z,.g1
        ld hl,blank_tile
.g1:    ld a,l
        ld (tptr_lo+T_GEY),a
        ld a,h
        ld (tptr_hi+T_GEY),a
        ld a,(gey_state)
        or a
        ld hl,(gey_gfx+2)
        jr nz,.g2
        ld hl,blank_tile
.g2:    ld a,l
        ld (tptr_lo+T_GEYT),a
        ld a,h
        ld (tptr_hi+T_GEYT),a
        ret
gey_cells:
        ld b,0
.r:     ld c,1
.c:     ld a,(nt_head)
        add a,c
        and 1Fh
        ld e,a
        ld a,b
        rrca
        rrca
        rrca
        ld l,a
        and 1Fh
        add a,nt_buf/256
        ld h,a
        ld a,l
        and 0E0h
        or e
        ld l,a
        ld a,(hl)
        cp T_GEY
        jr z,.y
        cp T_GEYT
        jr nz,.n
.y:     call cell_chk
.n:     inc c
        ld a,c
        cp 31
        jr nz,.c
        inc b
        ld a,b
        cp ROWS
        jr nz,.r
        ret
