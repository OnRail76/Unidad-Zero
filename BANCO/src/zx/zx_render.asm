; ================================================================ capa ZX: fondo con scroll fino
; El área de juego (18 filas x 30 columnas visibles; la 0 y la 31 van ocultas por atributo)
; se dibuja desde frame_buf. La sombra (shadow2) guarda qué hay en pantalla en cada celda:
; número de tile dibujado sin desplazar, FFh = dibujada desplazada, FEh = hay que restaurarla.
;   desplazamiento 0: se compara cada celda con la sombra y solo se dibuja lo que cambia
;           (y, si el scroll acaba de avanzar, las celdas con pares móviles salen de su lista).
;   desplazamiento 2, 4 o 6: se redibujan solo las celdas cuyo par de tiles cambia al
;           desplazarse (listas por columna), lo que tapaban los sprites y los textos/disparos.

render_prep:
        call compose
        xor a
        ld (cell_qn),a
        ld (blit_full),a
        ld a,(gey_shown)
        or a
        call nz,gey_change
        ; desplazamiento fino = 8 - scroll_cnt (par), solo con scroll
        ld b,0
        ld a,(scroll_on)
        or a
        jr z,.f
        ld a,(scroll_cnt)
        ld b,a
        ld a,(degrade)
        or a
        ld c,FINE_MASK
        jr z,.fm
        ld c,4
.fm:    ld a,SCROLL_N
        sub b
        and c
        ld b,a
.f:     ld a,b
        ld (fine),a
        ld (ss_n),a
        add a,a
        add a,a
        ld (sh8),a
        ld a,(boss_state)
        ld (attr_on),a
        ld hl,zx_anim
        inc (hl)
        call boss_colors
        call robot_box
        call fresh_clear
        ; modo de este cuadro (lo que no toca la pantalla se hace ya)
        ld a,(scroll_on)
        or a
        jr z,.noscr
        ld a,(last_scroll)
        or a
        jr z,.full
        ld a,(zx_head)
        ld b,a
        ld a,(nt_head)
        sub b
        ld c,RM_SAME
        jr z,.m
        and 31
        cp 1
        jr nz,.full
        ; el anillo ha avanzado una columna
        ld a,b
        ld (ms_head),a
        call nk_advance
        ld c,RM_STEP
        jr .m
.noscr: ld a,(last_scroll)
        or a
        ld c,RM_DIFF
        jr z,.m
.full:  ld a,(scroll_on)
        or a
        jr nz,.fs
        ld a,(arena_on)
        or a
        call z,arena_setup
.fs:    ld a,(nt_head)
        ld (zx_head),a
        call nk_all
        call inval_all
        ld c,RM_FULL
.m:     ld a,c
        ld (rmode),a
        jp spr_build

render_draw:
        ld a,(rmode)
        cp RM_SAME
        jr z,.same
        cp RM_STEP
        jr z,.step
        cp RM_DIFF
        jr z,.a
        ; redibujo completo
        xor a
        ld (last_scroll),a
        call mode_a
        ld a,(scroll_on)
        ld (last_scroll),a
        ld a,(fine)
        or a
        jr z,.t
        ld (last_fine),a
        call mask_pass
        jr .t
.step:  ; lo móvil pasa a su tile derecho
        call mask_step
        if TIMING
        ld a,6
        out (0FFh),a
        endif
        ld a,(fine)
        ld (last_fine),a
        call ovl_draw
        jr .t
.same:  call mode_b
        if TIMING
        ld a,6
        out (0FFh),a
        endif
        jr .t
.a:     call mode_a
.t:
        if TIMING
        ld a,7
        out (0FFh),a
        endif
        ld a,(zrepaint)
        or a
        call nz,zone_paint
        call spr_draw_all
        if TIMING
        ld a,8
        out (0FFh),a
        endif
        jp hud_draw

RM_SAME     equ 0
RM_STEP     equ 1
RM_DIFF     equ 2
RM_FULL     equ 3

; Mapa de celdas ya repuestas en este cuadro (18 filas x 4 bytes).
fresh_clear:
        ld a,(stamp)
        inc a
        cp 0FEh
        jr c,.s
        ld a,1
.s:     ld (stamp),a
        ld a,(scroll_on)
        or a
        ret nz               ; con scroll basta con la marca
        ld hl,fresh
        ld de,fresh+1
        ld bc,ROWS*4-1
        ld (hl),0
        ldir
        ret

; ---------------------------------------------------------------- invalidación
inval_all:
        ld hl,shadow2
        ld de,shadow2+1
        ld bc,PF_BYTES-1
        ld (hl),0FFh
        ldir
        ld hl,rowpg+RP_CLN
        ld b,ROWS
.c:     ld (hl),0
        inc hl
        djnz .c
        ld a,0FFh
        ld (last_fine),a
        ret

; Apunta un rectángulo en la lista de este cuadro (se repondrá en el siguiente):
; D = fila inicial, E = fila final, B = columna, C = nº de columnas. Conserva BC, DE.
new_rect:
        ld a,(new_n)
        cp DIRTY_MAX
        ret nc
        inc a
        ld (new_n),a
        add a,a
        add a,a
        ld l,a
        ld h,0
        push de
        ld de,new_list-4
        add hl,de
        pop de
        ld (hl),d
        inc hl
        ld (hl),e
        inc hl
        ld (hl),b
        inc hl
        ld (hl),c
        ret

; Repone los rectángulos del cuadro anterior (lo que no se haya repuesto ya) y pasa la
; lista de este cuadro a ser la anterior.
old_pass:
        ld a,(old_n)
        or a
        jr z,.sw
        ld b,a
        ld hl,old_list
        ld ix,new_list
        ld a,(new_n)
        ld (op_left),a
.r:     push bc
        ld d,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        push hl
        ; ¿igual que el rectángulo de este cuadro con el mismo índice? ya está repuesto
        ld a,(op_left)
        or a
        jr z,.do
        dec a
        ld (op_left),a
        ld a,(ix+0)
        cp d
        jr nz,.do
        ld a,(ix+1)
        cp e
        jr nz,.do
        ld a,(ix+2)
        cp b
        jr nz,.do
        ld a,(ix+3)
        cp c
        jr z,.sk
.do:    push ix
        call rect_restore
        pop ix
.sk:    ld de,4
        add ix,de
        pop hl
        pop bc
        djnz .r
.sw:    ld a,(new_n)
        ld (old_n),a
        add a,a
        add a,a
        ld c,a
        ld b,0
        xor a
        ld (new_n),a
        or c
        ret z
        ld hl,new_list
        ld de,old_list
        ldir
        ret

; Repone el fondo de un rectángulo, saltando las celdas ya repuestas en este cuadro (y
; marcándolas). Con scroll, el fondo sale del anillo con el desplazamiento actual (la sombra
; guarda la marca del cuadro); sin scroll, del tile de frame_buf (rr_fb).
; D = fila inicial, E = fila final, B = columna, C = nº de columnas. Destruye todo menos IY.
rect_restore:
        ld a,(last_scroll)
        or a
        jp z,rr_fb
        push ix
        ld a,e
        ld (rr_r1),a
        ld a,b
        add a,c
        cp 32
        jr c,.e
        ld a,31
.e:     ld (rr_end),a
        ld a,b
        or a
        jr nz,.s
        inc a
.s:     ld (rr_c0),a
        ld hl,rr_end
        cp (hl)
        jp nc,rs_out
rs_row: ld a,d
        ld (rr_r),a
        ; sombra de la fila + columna -> IX
        ld h,ROWPG_H
        ld l,d
        ld a,(rr_c0)
        ld c,a
        add a,(hl)           ; RP_SHL
        ld (rr_t),a
        set 5,l
        ld a,(hl)            ; RP_SHH
        ld (rr_t+1),a
        ld ix,(rr_t)
        ; pantalla -> DE
        ld a,d
        add a,RP_SCH
        ld l,a
        ld b,(hl)
        res 5,l
        ld a,(hl)
        add a,c
        ld e,a
        ld d,b
        ; anillo -> HL
        ld a,(zx_head)
        add a,c
        and 31
        ld b,a
        ld h,VPG_H
        ld a,(rr_r)
        add a,VP_NL
        ld l,a
        ld a,(hl)
        or b
        set 5,l
        ld h,(hl)
        ld l,a
        ; número de celdas y marca
        ld a,(rr_end)
        sub c
        ld c,a
        ld a,(stamp)
        ld b,a
rs_cell:
        ld a,(ix+0)
        cp b
        jr z,rs_next
        ld (ix+0),b
        ld a,h
        add a,NK_OFS
        ld h,a
        ld a,(hl)            ; clave
        cp 80h
        jr nz,rs_mov
        ld a,h
        sub NK_OFS
        ld h,a
        ld a,(hl)            ; tile
        or a
        jr nz,rs_raw
        ld (de),a
        inc d
        ld (de),a
        inc d
        ld (de),a
        inc d
        ld (de),a
        inc d
        ld (de),a
        inc d
        ld (de),a
        inc d
        ld (de),a
        inc d
        ld (de),a
        ld a,d
        sub 7
        ld d,a
rs_next:
        inc ix
        inc e
        inc l
        ld a,l
        and 1Fh
        jr nz,rs_nw
        ld a,l
        sub 20h
        ld l,a
rs_nw:  dec c
        jr nz,rs_cell
        ld a,(rr_r)
        ld d,a
        ld a,(rr_r1)
        cp d
        jr z,rs_out
        inc d
        jp rs_row
rs_out: pop ix
        ret
rs_raw: push hl
        ld l,a
        ld h,TGL_H
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        jr rs_cp
rs_mov: ex af,af'
        ld a,h
        sub NK_OFS
        ld h,a
        ex af,af'
        cp 0FFh
        jr z,rs_slow
        push hl
        ld l,a
        ld h,VPG_H
        ld a,(sh8)
        or (hl)
        set 6,l
        ld h,(hl)
        ld l,a
rs_cp:  ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        ld a,d
        sub 7
        ld d,a
        pop hl
        jr rs_next
rs_slow:
        push hl
        push de
        push bc
        push ix
        ld a,l
        and 31
        ld (cur_p),a
        ld a,(rr_r)
        ld (cur_r),a
        call slow_shift
        pop ix
        pop bc
        pop de
        pop hl
        jp rs_next

; Sin scroll: repone desde frame_buf (con atributo) y apunta el tile en la sombra.
rr_fb:
        ld a,e
        ld (rr_r1),a
        ld a,(rc_hi)
        ld l,a
        ld a,b
        add a,c
        cp l
        jr c,.e
        ld a,l
.e:     ld (rr_end),a
        ld a,(rc_lo)
        cp b
        jr nc,.s
        ld a,b
.s:     ld (rr_c0),a
        ld hl,rr_end
        cp (hl)
        ret nc
.row:   ld a,d
        ld (rr_r),a
        add a,a
        add a,a
        ld (rr_r4),a
        ld h,ROWPG_H
        ld a,d
        add a,RP_SCH
        ld l,a
        ld a,(hl)
        ld (rr_sh),a
        res 5,l
        ld a,(hl)
        ld (rr_sl),a
        ld l,d
        ld a,(hl)            ; RP_SHL
        ld (rr_shl),a
        set 5,l
        ld a,(hl)
        ld (rr_shh),a
        ld h,VPG_H
        ld a,d
        add a,VP_NL
        ld l,a
        ld a,(hl)
        ld (rr_nl),a
        set 5,l
        ld a,(hl)
        ld (rr_nh),a
        ld a,(rr_c0)
        ld c,a
.cell:

        ld a,c
        rrca
        rrca
        rrca
        and 3
        ld l,a
        ld a,(rr_r4)
        add a,l
        ld l,a
        ld h,fresh/256
        ld a,c
        and 7
        add a,bitm&255
        ld e,a
        ld d,bitm/256
        ld a,(de)
        ld e,a
        and (hl)
        jp nz,.nx
        ld a,e
        or (hl)
        ld (hl),a
        jp .fb
.nx:    inc c
        ld a,(rr_end)
        cp c
        jp nz,.cell
.nr:    ld a,(rr_r)
        ld d,a
        ld a,(rr_r1)
        cp d
        ret z
        inc d
        jp .row
        ; sin scroll: el tile de frame_buf, con su atributo; la sombra lo apunta
.fb:    push bc
        ld a,c
        ld (cur_col),a
        ld a,(rr_r)
        ld (cur_r),a
        ld c,a
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(cur_col)
        or l
        ld l,a
        ld de,frame_buf
        add hl,de
        ld a,(hl)
        ld (cur_t),a
        ld de,SH2_OFS
        add hl,de
        ld (hl),a
        call row_setup
        call draw_raw
        pop bc
        jr .nx

; ---------------------------------------------------------------- desplazamiento 0: comparación
mode_a:
        xor a
        ld (last_fine),a
        ld c,0               ; fila
ma_row: ld a,c
        ld (cur_r),a
        ; HL = frame_buf + fila*32 + 1
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(ma_c0)
        or l
        ld l,a
        ld de,frame_buf
        add hl,de
        ld a,l
        ld (fb_lo),a
        ; ¿fila vacía?
        ld a,(ma_n)
        ld b,a
        xor a
ma_or:  or (hl)
        inc l
        djnz ma_or
        ld (row_or),a
        ld a,(fb_lo)
        ld l,a
        ex de,hl             ; DE = frame_buf
        ld h,ROWPG_H
        ld a,c
        add a,RP_CLN
        ld l,a
        ld a,(row_or)
        or a
        jr nz,ma_work
        or (hl)
        jp nz,ma_next        ; vacía y limpia
ma_work:
        push bc
        call row_setup
        ; HL = sombra de la columna 1
        ld h,ROWPG_H
        ld a,(cur_r)
        ld l,a
        ld a,(ma_c0)
        add a,(hl)
        set 5,l
        ld h,(hl)
        ld l,a
        ld a,(ma_n)
        ld b,a
ma_cl:  ld a,(de)
        cp (hl)
        call nz,diff_chg
        inc e
        inc l
        djnz ma_cl
        pop bc
        ; la fila queda limpia si no tenía nada
        ld h,ROWPG_H
        ld a,c
        add a,RP_CLN
        ld l,a
        ld a,(row_or)
        or a
        ld a,0
        jr nz,ma_rs
        inc a
ma_rs:  ld (hl),a
ma_next:
        inc c
        ld a,c
        cp ROWS
        jp nz,ma_row
        ret

; Celda distinta: A = tile, DE = frame_buf, HL = sombra. Conserva BC, DE, HL.
diff_chg:
        ld (hl),a
        push hl
        push de
        push bc
        ld (cur_t),a
        ld a,(fb_lo)
        ld c,a
        ld a,(ma_c0)
        add a,e
        sub c
        ld (cur_col),a
        call draw_raw
        pop bc
        pop de
        pop hl
        ret

; Variables de la fila C: pantalla, atributos, color. Conserva BC, DE.
row_setup:
        ld h,ROWPG_H
        ld a,c
        add a,RP_SCH
        ld l,a
        ld a,(hl)
        ld (cur_sh),a
        ld a,c
        add a,RP_SCL
        ld l,a
        ld a,(hl)
        ld (cur_sl),a
        ld a,c
        add a,RP_ATR
        ld l,a
        ld a,(hl)
        ld (cur_rattr),a
        ld a,c
        add a,RP_AL
        ld l,a
        ld a,(hl)
        ld (cur_attr),a
        ld a,c
        add a,RP_AH
        ld l,a
        ld a,(hl)
        ld (cur_attr+1),a
        ret

; Dibuja el tile cur_t sin desplazar en la columna cur_col de la fila actual (y su atributo
; si hay jefe). Destruye todo menos IX/IY.
draw_raw:
        ld a,(cur_col)
        ld e,a
        ld a,(cur_sl)
        add a,e
        ld l,a
        ld a,(cur_sh)
        ld h,a
        ld a,(cur_t)
        ld e,a
        ld d,TGL_H
        ld a,(de)
        ld c,a
        inc d
        ld a,(de)
        ld b,a
        ld a,(bc)
        ld (hl),a
        inc c
        inc h
        ld a,(bc)
        ld (hl),a
        inc c
        inc h
        ld a,(bc)
        ld (hl),a
        inc c
        inc h
        ld a,(bc)
        ld (hl),a
        inc c
        inc h
        ld a,(bc)
        ld (hl),a
        inc c
        inc h
        ld a,(bc)
        ld (hl),a
        inc c
        inc h
        ld a,(bc)
        ld (hl),a
        inc c
        inc h
        ld a,(bc)
        ld (hl),a
        ld a,(attr_on)
        or a
        ret z
        ; atributo: el del jefe (por zonas) o el de la fila
        ld a,(cur_rattr)
        ld c,a
        ld a,(cur_t)
        cp 128
        jr c,.a
        ld a,(cur_r)
        ld b,a
        ld a,(cur_col)
        ld e,a
        call boss_attr
.a:     ld hl,(cur_attr)
        ld a,(cur_col)
        add a,l
        ld l,a
        ld (hl),c
        ret

; ---------------------------------------------------------------- desplazamiento 2/4/6
mode_b:
        ld a,(fine)
        ld hl,last_fine
        cp (hl)
        jr z,.nm
        ld (hl),a
        call mask_pass
        if TIMING
        ld a,9
        out (0FFh),a
        endif
.nm:    jp ovl_draw

; Celdas cuyo par cambia con el desplazamiento: lista (pantalla alta, pantalla baja, par)
; por columna física. No toca la sombra (con scroll no se usa para comparar).
mask_pass:
        ld a,(sh8)
        ld (mp_sh+1),a
        ld a,1               ; columna lógica
mp_col: ld (mp_c+1),a
        ld (mp_c2+1),a
        ld (mp_c3+1),a
        ld hl,zx_head
        add a,(hl)
        and 31
        ld (cur_p),a
        add a,a
        ld l,a
        ld h,0
        ld de,colptr
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,(hl)
        or a
        jr z,mp_next
        exx
        ld b,a
        exx
        inc hl
        ld b,h
        ld c,l               ; BC = lista
        ld a,(mp_c2+1)
mpk_c0: sub 0
mpk_cn: cp 0
        jp c,mp_e2           ; columna dentro de la caja del robot
mp_e:   ld a,(bc)            ; pantalla alta
        ld d,a
        inc bc
        ld a,(bc)
mp_c:   add a,0
        ld e,a               ; DE = pantalla
        inc bc
        ld a,(bc)            ; gráfico del par
mp_sh:  or 0
        ld l,a
        inc bc
        ld a,(bc)
        inc bc
        or a
        jp z,mp_slow
        ld h,a
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
mp_nx:  exx
        dec b
        exx
        jr nz,mp_e
mp_next:
mp_c2:  ld a,0
        inc a
        cp 31
        jp nz,mp_col
        ret
; Igual, pero sin tocar las celdas de la caja del robot (las repone él justo antes de pintarse).
mp_e2:  ld a,(bc)            ; pantalla alta
        ld d,a
        inc bc
        and 18h
        ld h,a
        ld a,(bc)            ; pantalla baja
        ld e,a
        rlca
        rlca
        rlca
        and 7
        or h
        sub 3
mpk_r0: sub 0
mpk_rn: cp 0
        jr c,mp_in
        ld a,e
mp_c3:  add a,0
        ld e,a
        inc bc
        ld a,(bc)
        ld l,a
        ld a,(sh8)
        or l
        ld l,a
        inc bc
        ld a,(bc)
        inc bc
        or a
        jr z,mp_slow2
        ld h,a
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        jr mp_nx2
mp_in:  inc bc
        inc bc
        inc bc
mp_nx2: exx
        dec b
        exx
        jr nz,mp_e2
        jp mp_next
mp_slow2:
        push bc
        ld a,d
        and 18h
        ld l,a
        ld a,e
        rlca
        rlca
        rlca
        and 7
        or l
        sub 3
        ld (cur_r),a
        call slow_shift
        pop bc
        jr mp_nx2
mp_slow:
        push bc
        ; fila = fila de pantalla - 3, a partir de la dirección
        ld a,d
        and 18h
        ld l,a
        ld a,e
        rlca
        rlca
        rlca
        and 7
        or l
        sub 3
        ld (cur_r),a
        call slow_shift
        pop bc
        jp mp_nx

; Al avanzar el anillo una columna, cada celda de las listas (cabeza anterior) pasa a mostrar
; su tile derecho sin desplazar; las celdas estáticas y vacías ya están bien.
mask_step:
        ld a,1
ms_col: ld (ms_c+1),a
        ld (ms_c2+1),a
        ; ¿columna dentro de la caja del robot?
        ld hl,sk_c0
        sub (hl)
        ld hl,sk_cn
        cp (hl)
        ld a,0
        jr nc,.nb
        ld a,(sk_rn)
.nb:    ld (ms_kn+1),a
        ld a,(sk_r0)
        ld (ms_k0+1),a
        ld (ms_k0b+1),a
        ld a,(ms_c2+1)
        ld hl,ms_head
        add a,(hl)
        and 31
        ld e,a
        inc a
        and 31
        ld (ms_p1+1),a
        ld a,e
        add a,a
        ld l,a
        ld h,0
        ld de,colptr
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,(hl)
        or a
        jr z,ms_next
        exx
        ld b,a
        exx
        inc hl
        ld b,h
        ld c,l
ms_e:   ld a,(bc)            ; pantalla alta
        ld d,a
        inc bc
        and 18h
        ld h,a
        ld a,(bc)            ; pantalla baja
        inc bc
        inc bc
        inc bc
        ld e,a
        rlca
        rlca
        rlca
        and 7
        or h
        sub 3                ; fila del área
ms_k0:  sub 0
ms_kn:  cp 0
        jr c,ms_in
ms_k0b: add a,0
        add a,VP_NL
        ld l,a
        ld h,VPG_H
        ld a,e
ms_c:   add a,0
        ld e,a               ; DE = pantalla
        ld a,(hl)
ms_p1:  or 0
        set 5,l
        ld h,(hl)
        ld l,a
        ld l,(hl)            ; tile derecho
        ld h,TGL_H
        ld a,(hl)
        inc h
        ld h,(hl)
        ld l,a
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
        inc l
        inc d
        ld a,(hl)
        ld (de),a
ms_nx:  exx
        dec b
        exx
        jr nz,ms_e
ms_next:
ms_c2:  ld a,0
        inc a
        cp 31
        jp nz,ms_col
        ret
ms_in:  jr ms_nx

; Caja del robot (rectángulo de este cuadro unido al del anterior): el fondo de esas celdas
; no se toca en las pasadas de scroll; lo repone el propio robot justo antes de pintarse.
robot_box:
        ld a,0FFh
        ld (rb_new),a
        ld a,(game_state)
        cp GS_PLAY
        jr z,.ok
        cp GS_CLEAR
        jr nz,.old
.ok:    ld a,(pdead)
        or a
        jr nz,.old
        ld a,(pinv)
        and 4
        jr nz,.old
        ld a,(py+1)
        add a,PF_Y
        ld (spr_y),a
        ld a,SP_ROBOT_RA
        call spr_load
        ld a,(px+1)
        ld (spr_x),a
        call spr_rect        ; D, E = filas; B = columna; C = columnas (Z: nada)
        jr z,.old
        ld a,d
        ld (rb_new),a
        ld a,e
        ld (rb_new+1),a
        ld a,b
        ld (rb_new+2),a
        ld a,c
        ld (rb_new+3),a
.old:   ; caja = nuevo ∪ anterior
        ld hl,rb_new
        ld de,rb_old
        call .union
        ; anterior = nuevo
        ld hl,rb_new
        ld de,rb_old
        ld bc,4
        ldir
        ; parches de la pasada de scroll
        ld a,(sk_c0)
        ld (mpk_c0+1),a
        ld a,(sk_cn)
        ld (mpk_cn+1),a
        ld a,(sk_r0)
        ld (mpk_r0+1),a
        ld a,(sk_rn)
        ld (mpk_rn+1),a
        ret
; sk_* = unión de los rectángulos (fila0, fila1, col, ncols) de HL y DE (FFh = ninguno)
.union: ld a,(hl)
        cp 0FFh
        jr nz,.u1
        ex de,hl
        ld a,(hl)
        cp 0FFh
        jr nz,.one
        xor a
        ld (sk_cn),a
        ld (sk_rn),a
        ret
.u1:    ld a,(de)
        cp 0FFh
        jr z,.one
        ; dos rectángulos
        ld a,(de)            ; fila0 = min
        cp (hl)
        jr c,.r0
        ld a,(hl)
.r0:    ld (sk_r0),a
        inc hl
        inc de
        ld a,(de)            ; fila1 = max
        cp (hl)
        jr nc,.r1
        ld a,(hl)
.r1:    ld b,a
        ld a,(sk_r0)
        ld c,a
        ld a,b
        sub c
        inc a
        ld (sk_rn),a
        inc hl
        inc de
        ; columnas: c0 = min, c1 = max(c+n-1)
        ld a,(de)
        cp (hl)
        jr c,.c0
        ld a,(hl)
.c0:    ld (sk_c0),a
        ld a,(de)
        inc de
        ex de,hl
        add a,(hl)
        dec a
        ld b,a               ; fin del segundo
        ex de,hl
        ld a,(hl)
        inc hl
        add a,(hl)
        dec a                ; fin del primero
        cp b
        jr nc,.c1
        ld a,b
.c1:    ld b,a
        ld a,(sk_c0)
        ld c,a
        ld a,b
        sub c
        inc a
        ld (sk_cn),a
        ret
.one:   ld a,(hl)
        ld (sk_r0),a
        ld b,a
        inc hl
        ld a,(hl)
        sub b
        inc a
        ld (sk_rn),a
        inc hl
        ld a,(hl)
        ld (sk_c0),a
        inc hl
        ld a,(hl)
        ld (sk_cn),a
        ret

; Pantalla de la celda (cur_r, cur_col) -> DE. Destruye A, HL.
cell_scr:
        ld h,ROWPG_H
        ld a,(cur_r)
        add a,RP_SCL
        ld l,a
        ld a,(cur_col)
        add a,(hl)
        ld e,a
        set 5,l
        ld d,(hl)
        ret

; Par sin gráfico preparado: se desplaza al vuelo desde los tiles del anillo.
; DE = pantalla, cur_r, cur_p. Destruye todo menos IX/IY.
slow_shift:
        push de
        ld h,VPG_H
        ld a,(cur_r)
        add a,VP_NL
        ld l,a
        ld e,(hl)
        set 5,l
        ld d,(hl)            ; DE = nt_buf + fila*32
        ld a,(cur_p)
        or e
        ld l,a
        ld h,d
        ld a,(hl)            ; tile izquierdo
        ld l,a
        ld h,TGL_H
        ld c,(hl)
        inc h
        ld b,(hl)
        ld (ss_a),bc
        ld a,(cur_p)
        inc a
        and 31
        or e
        ld l,a
        ld h,d
        ld a,(hl)            ; tile derecho
        ld l,a
        ld h,TGL_H
        ld c,(hl)
        inc h
        ld b,(hl)
        ld (ss_b),bc
        pop de
        ld b,8
.l:     push bc
        ld hl,(ss_a)
        ld b,(hl)
        inc hl
        ld (ss_a),hl
        ld hl,(ss_b)
        ld c,(hl)
        inc hl
        ld (ss_b),hl
        ld h,b
        ld l,c
        ld a,(ss_n)
        or a
        jr z,.n
.s:     add hl,hl
        dec a
        jr nz,.s
.n:     ld a,h
        ld (de),a
        inc d
        pop bc
        djnz .l
        ret

; ---------------------------------------------------------------- textos y disparos (capa superior)
; Rectángulos (fila, fila, columna, ancho) que ocupan ahora los disparos y los mensajes -> ovl_cur.
ovl_build:
        ld ix,ovl_cur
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
        ; fila = desplazamiento / 32, columna = desplazamiento % 32
        ld a,e
        and 31
        ld (ix+2),a
        ld (ix+3),1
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
        ld (ix+1),a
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
        ld (ovl_cn),a
        ret
; HL = texto, D = fila, A = columna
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
        ld (ix+1),d
        ld (ix+2),e
        ld (ix+3),a
.add:   ld a,c
        cp OVL_MAX
        ret nc
        inc ix
        inc ix
        inc ix
        inc ix
        inc c
        ret

; Dibuja los textos/disparos actuales sin desplazar (con scroll), los marca como repuestos
; y los apunta para reponer su fondo en el cuadro siguiente.
ovl_draw:
        call ovl_build
        ld a,(ovl_cn)
        or a
        ret z
        ld b,a
        ld ix,ovl_cur
.l:     push bc
        ld d,(ix+0)
        ld e,(ix+1)
        ld b,(ix+2)
        ld c,(ix+3)
        call new_rect
        ld a,d
        ld c,a
        ld (cur_r),a
        add a,a
        add a,a
        ld (rr_r4),a
        call row_setup
        ld a,(ix+2)
        ld b,(ix+3)
.c:     push bc
        ld (cur_col),a
        or a
        jr z,.sk
        cp 31
        jr nc,.sk
        ld c,a
        ; tile = frame_buf[fila*32 + columna]
        ld a,(cur_r)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,c
        or l
        ld l,a
        ld de,frame_buf
        add hl,de
        ld a,(hl)
        ld (cur_t),a
        ; marcar repuesta (con scroll, la marca del cuadro en la sombra)
        ld de,SH2_OFS
        add hl,de
        ld a,(stamp)
        ld (hl),a
        call draw_raw
.sk:    pop bc
        ld a,(cur_col)
        inc a
        djnz .c
        ld de,4
        add ix,de
        pop bc
        djnz .l
        ret

; ---------------------------------------------------------------- claves de pares por columna
; Columna física E (D = 1 si es la última lógica: su vecina derecha aún no existe).
nk_col:
        ld a,e
        ld (nk_p),a
        inc a
        and 31
        ld (nk_pn),a
        ld a,d
        ld (nk_last),a
        ld a,e
        add a,a
        ld l,a
        ld h,0
        ld bc,colptr
        add hl,bc
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld (nk_list),hl
        ld (hl),0
        inc hl
        ld (nk_wp),hl
        ld hl,nt_buf
        ld a,(nk_p)
        ld l,a
        ld (nk_cur),hl
        ld c,0
.r:     ld hl,(nk_cur)
        ld a,(hl)            ; tile izquierdo
        ld (pb_a),a
        ld e,a
        ld d,KMB_H
        ld a,(de)
        rlca
        rlca
        rlca
        rlca
        ld b,a
        ld a,(nk_last)
        or a
        ld a,0
        jr nz,.tb
        ld a,l
        and 0E0h
        ld e,a
        ld a,(nk_pn)
        or e
        ld e,a
        ld d,h
        ld a,(de)            ; tile derecho
.tb:    ld (pb_b),a
        ld e,a
        ld d,KMB_H
        ld a,(de)
        or b
        ld e,a
        ld d,PT_H
        ld a,(de)            ; número de par
        cp 0FFh
        call z,dyn_pair
        cp 0FFh
        jr z,.v
        ld e,a
        set 7,e              ; VP_ST
        ld d,VPG_H
        ld b,a
        ld a,(de)
        or a
        ld a,b
        jr z,.v
        ld a,80h             ; par estático
.v:     ld b,a
        ld a,h
        add a,NK_OFS
        ld h,a
        ld (hl),b
        ld a,b
        cp 80h
        jr z,.nx
        ; entrada: pantalla alta, pantalla baja, gráfico del par (0 = vía lenta)
        ld h,ROWPG_H
        ld a,c
        add a,RP_SCH
        ld l,a
        ld d,(hl)
        res 5,l
        ld e,(hl)
        ld hl,(nk_wp)
        ld (hl),d
        inc hl
        ld (hl),e
        inc hl
        ld a,b
        cp 0FFh
        jr z,.sl
        push hl
        ld l,a
        ld h,VPG_H
        ld e,(hl)
        set 6,l
        ld d,(hl)
        pop hl
        jr .gw
.sl:    ld de,0
.gw:    ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (nk_wp),hl
        ld hl,(nk_list)
        inc (hl)
.nx:    ld hl,(nk_cur)
        ld de,32
        add hl,de
        ld (nk_cur),hl
        inc c
        ld a,c
        cp ROWS
        jp nz,.r
        ret

; Todas las columnas (al empezar la fase).
nk_all:
        ld c,0
.l:     push bc
        ld a,(zx_head)
        add a,c
        and 31
        ld e,a
        ld d,0
        ld a,c
        cp 31
        jr nz,.n
        inc d
.n:     call nk_col
        pop bc
        inc c
        ld a,c
        cp 32
        jr nz,.l
        ld a,0FFh
        ld (last_fine),a
        ret

; Tras avanzar el anillo una columna: recalcula las dos últimas columnas lógicas.
nk_advance:
        ld a,(nt_head)
        ld (zx_head),a
        add a,30
        and 31
        ld e,a
        ld d,0
        call nk_col
        ld a,(zx_head)
        add a,31
        and 31
        ld e,a
        ld d,1
        jp nk_col

; Par que no estaba en la lista de la fase (tiles poco frecuentes): se le da un hueco libre
; de pairbuf y se genera su gráfico la primera vez. pb_a/pb_b = tiles. Devuelve A = par o FFh.
dyn_pair:
        push bc
        push de
        push hl
        ld a,(dyn_n)
        or a
        jr z,.new
        ld b,a
        ld hl,dyn_keys
        ld c,0
.f:     ld a,(pb_a)
        cp (hl)
        inc hl
        jr nz,.n1
        ld a,(pb_b)
        cp (hl)
        jr z,.hit
.n1:    inc hl
        inc c
        djnz .f
.new:   ld a,(pairs_n)
        ld c,a
        ld a,(dyn_n)
        add a,c
        cp 62
        ld a,0FFh
        jr nc,.out           ; sin hueco: vía lenta
        ld a,(dyn_n)
        ld l,a
        inc a
        ld (dyn_n),a
        ld h,0
        add hl,hl
        ld de,dyn_keys
        add hl,de
        ld a,(pb_a)
        ld (hl),a
        inc hl
        ld a,(pb_b)
        ld (hl),a
        ld a,(dyn_n)
        dec a
        add a,c              ; número de par
        ld c,a
        ld l,a
        set 7,l
        ld h,VPG_H
        ld (hl),0            ; no estático
        push bc
        call pair_gfx
        pop bc
        ld a,c
        jr .out
.hit:   ld a,(pairs_n)
        add a,c
.out:   pop hl
        pop de
        pop bc
        ret

; ---------------------------------------------------------------- pares desplazados
; A = filtro (0 todos; 2 solo los que tocan un géiser). Rellena PT, VP_ST y pairbuf.
pairs_build:
        ld (pb_filter),a
        ld hl,(zph_pairs)
        ld c,0
.l:     ld a,(hl)
        cp 0FFh
        jr nz,.go
        ld a,(pb_filter)
        or a
        ret nz
        ld a,c
        ld (pairs_n),a
        xor a
        ld (dyn_n),a
        ret
.go:
        ld (pb_key),a
        inc hl
        ld a,(hl)
        ld (pb_a),a
        inc hl
        ld a,(hl)
        ld (pb_b),a
        inc hl
        ld a,(hl)
        ld (pb_f),a
        inc hl
        push hl
        push bc
        ld a,(pb_filter)
        or a
        jr z,.all
        ld b,a
        ld a,(pb_f)
        and b
        jr z,.sk
        jr .gfx
.all:   ld a,(pb_key)
        ld l,a
        ld h,PT_H
        ld (hl),c
        ld l,c
        set 7,l
        ld h,VPG_H
        ld a,(pb_f)
        and 1
        ld (hl),a
.gfx:   call pair_gfx
.sk:    pop bc
        pop hl
        inc c
        jr .l

; C = número de par: pairbuf + n*32 = 4 desplazamientos x 8 líneas.
pair_gfx:
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,pairbuf
        add hl,de
        ex de,hl
        ld a,(pb_a)
        ld l,a
        ld h,TGL_H
        ld c,(hl)
        inc h
        ld b,(hl)
        ld (pg_a),bc
        ld a,(pb_b)
        ld l,a
        ld h,TGL_H
        ld c,(hl)
        inc h
        ld b,(hl)
        ld (pg_b),bc
        ld b,0
.s:     ld ix,(pg_a)
        ld iy,(pg_b)
        ld c,8
.ln:    ld h,(ix+0)
        ld l,(iy+0)
        ld a,b
        or a
        jr z,.ns
.sh:    add hl,hl
        dec a
        jr nz,.sh
.ns:    ld a,h
        ld (de),a
        inc de
        inc ix
        inc iy
        dec c
        jr nz,.ln
        inc b
        inc b
        ld a,b
        cp 8
        jr nz,.s
        ret

; ---------------------------------------------------------------- géiseres (fase 3)
; Chorro (T_GEY) visible en el estado 2; boca (T_GEYT) desde el 1.
gey_change:
        xor a
        ld (gey_shown),a
        ld a,(phase)
        cp 3
        ret nz
        ld a,(gey_state)
        cp 2
        ccf
        ld hl,ph3_pat+(T_GEY-64)*8
        ld de,phgfx+(T_GEY-64)*8
        call .set
        ld a,(gey_state)
        cp 1
        ccf
        ld hl,ph3_pat+(T_GEYT-64)*8
        ld de,phgfx+(T_GEYT-64)*8
        call .set
        ld a,2
        call pairs_build
        jp inval_all
; C -> copia el gráfico, NC -> en blanco
.set:   ld bc,8
        jr nc,.z
        ldir
        ret
.z:     xor a
.zl:    ld (de),a
        inc de
        dec c
        jr nz,.zl
        ret

; ---------------------------------------------------------------- color de los jefes (sin animación)
; Los jefes son dibujos fijos; los estados se ven con color por zonas: núcleo u ojo, boca,
; compuertas, emisores. B = fila, E = columna (de pantalla) -> C = atributo. Conserva BC salvo C, DE.
boss_attr:
        push de
        push hl
        ld a,(boss_row)
        ld d,a
        ld a,b
        sub d
        ld d,a               ; fila relativa
        ld a,(boss_col)
        ld l,a
        ld a,e
        sub l
        ld e,a               ; columna relativa
        ld hl,(boss_zones)
.z:     ld a,(hl)
        or a
        jr z,.base
        inc hl
        ld a,d
        cp (hl)
        jr c,.n3
        inc hl
        cp (hl)
        jr z,.r
        jr nc,.n2
.r:     inc hl
        ld a,e
        cp (hl)
        jr c,.n1
        inc hl
        cp (hl)
        jr z,.in
        jr nc,.n0
.in:    dec hl
        dec hl
        dec hl
        dec hl
        ld a,(hl)            ; zona
        ld hl,zcol
        add a,l
        ld l,a
        jr nc,.c
        inc h
.c:     ld c,(hl)
        pop hl
        pop de
        ret
.n3:    inc hl
.n2:    inc hl
.n1:    inc hl
.n0:    inc hl
        jr .z
.base:  ld a,(zcol)
        ld c,a
        pop hl
        pop de
        ret

; Colores de este cuadro (zcol: base, zona 1..4) y si han cambiado (zrepaint).
boss_colors:
        xor a
        ld (zrepaint),a
        ld a,(boss_state)
        or a
        ret z
        ; destello al perder vida
        ld a,(boss_hp)
        ld hl,last_hp
        cp (hl)
        ld (hl),a
        jr nc,.nf
        ld a,3
        ld (flash_t),a
.nf:    ld a,(flash_t)
        or a
        jr z,.f0
        dec a
        ld (flash_t),a
        ld a,1
.f0:    ld b,a               ; B = destello
        ld a,(boss_kind)
        cp 5
        jr z,.tit
        ; Centinela: casco del color de cada Mk, núcleo rojo (oscuro cerrado), compuertas amarillas
        dec a
        ld e,a
        ld d,0
        ld hl,cen_ink
        add hl,de
        ld a,(hl)
        ld (zcol+0),a
        call .eye
        ld (zcol+1),a
        ld a,46h
        ld (zcol+2),a
        jr .sig
.tit:   ld a,47h
        ld (zcol+0),a
        call .eye
        ld (zcol+1),a
        ; boca: roja al rugir, amarilla con la llamarada
        ld a,(tit_jaw)
        or a
        ld a,47h
        jr z,.m
        ld a,(tit_flame)
        or a
        ld a,42h
        jr z,.m
        ld a,46h
.m:     ld (zcol+2),a
        ; emisores: cian vivos, azul oscuro destruidos
        ld a,(em_hp)
        or a
        ld a,45h
        jr nz,.e0
        ld a,01h
.e0:    ld (zcol+3),a
        ld a,(em_hp+1)
        or a
        ld a,45h
        jr nz,.e1
        ld a,01h
.e1:    ld (zcol+4),a
.sig:   ; firma: colores + posición
        ld hl,zcol
        ld b,5
        xor a
.s:     add a,(hl)
        rlca
        inc hl
        djnz .s
        ld hl,boss_row
        add a,(hl)
        rlca
        ld hl,boss_col
        add a,(hl)
        ld hl,zsig
        cp (hl)
        ret z
        ld (hl),a
        ld a,1
        ld (zrepaint),a
        ret
; núcleo/ojo: blanco con destello, rojo abierto, rojo oscuro cerrado
.eye:   ld a,b
        or a
        ld a,47h
        ret nz
        ld a,(core_open)
        or a
        ld a,42h
        ret nz
        ld a,02h
        ret

cen_ink: db 47h,45h,44h,43h

; Vuelve a pintar (con su color) las celdas de las zonas del jefe cuando cambia algún estado.
zone_paint:
        ld hl,(boss_zones)
.z:     ld a,(hl)
        or a
        ret z
        inc hl
        ld a,(boss_row)
        ld b,a
        add a,(hl)
        ld d,a               ; fila inicial
        inc hl
        ld a,b
        add a,(hl)
        ld e,a               ; fila final
        inc hl
        ld a,(boss_col)
        ld c,a
        add a,(hl)
        ld b,a               ; columna inicial
        inc hl
        ld a,c
        add a,(hl)
        sub b
        inc a
        ld c,a               ; columnas
        inc hl
        push hl
        call rr_fb
        pop hl
        jr .z

; La sala del jefe: sin scroll, se ven las 32 columnas; filas en blanco salvo las dos líneas.
arena_setup:
        ld a,1
        ld (arena_on),a
        xor a
        ld (ma_c0),a
        ld (rc_lo),a
        ld a,32
        ld (ma_n),a
        ld (rc_hi),a
        ld b,0
.r:     ld h,ROWPG_H
        ld a,b
        add a,RP_ATR
        ld l,a
        ld a,b
        or a
        jr z,.k
        cp ROWS-1
        jr z,.k
        ld (hl),47h
.k:     ld c,(hl)
        ld a,b
        add a,RP_AL
        ld l,a
        ld e,(hl)
        add a,RP_AH-RP_AL
        ld l,a
        ld d,(hl)
        ex de,hl
        ld e,32
.c:     ld (hl),c
        inc hl
        dec e
        jr nz,.c
        inc b
        ld a,b
        cp ROWS
        jr nz,.r
        ret
