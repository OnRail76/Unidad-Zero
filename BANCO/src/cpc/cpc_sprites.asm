; ================================================================ capa CPC: sprites por software
; Lista de sprites (formato MSX: y-1, x, número de sprite, -) construida igual que en el Spectrum.

spr_build:
        ld ix,spr_list
        ld b,0
        ; enemigos
        ld iy,enemies
        ld c,ENEMY_N
.e:     ld a,(iy+E_TYPE)
        cp 0FFh
        jr z,.en
        ; los anclados al escenario se mueven con el desplazamiento fino
        ld a,(iy+E_X)
        ld (ix+1),a
        ld a,(iy+E_Y)
        add a,PF_Y-1
        ld (ix+0),a
        ld a,(iy+E_TYPE)
        ld e,a
        ld d,0
        ld hl,fam_spr
        add hl,de
        ld e,(hl)
        cp FAM_FLOWER
        jr nz,.an
        ld a,(iy+E_STATE)
        jr .af
.an:    ld a,(iy+E_ANIM)
        rrca
        rrca
        rrca
.af:    and 1
        jr z,.fa
        ld a,e
        add a,4
        ld e,a
.fa:    ld (ix+2),e
        ; destello al recibir un impacto: parpadea
        bit 7,(iy+E_FLAGS)
        jr z,.ok
        ld a,(cpc_anim)
        and 1
        jr nz,.en
.ok:    inc b
        ld de,4
        add ix,de
.en:    ld de,ENEMY_SZ
        add iy,de
        dec c
        jr nz,.e
        ; balas
        ld iy,bullets
        ld c,BUL_N
.b:     ld a,(iy+B_ACT)
        or a
        jr z,.bn
        ld a,(iy+B_Y)
        add a,PF_Y-1
        ld (ix+0),a
        ld a,(iy+B_X)
        ld (ix+1),a
        ld (ix+2),SP_EBULLET
        inc b
        ld de,4
        add ix,de
.bn:    ld de,BUL_SZ
        add iy,de
        dec c
        jr nz,.b
        ; cápsula
        ld a,(cap_act)
        or a
        jr z,.cn
        ld a,(cap_y)
        add a,PF_Y-1
        ld (ix+0),a
        ld a,(cap_x)
        ld (ix+1),a
        ld a,(cap_type)
        add a,a
        add a,a
        add a,SP_CAPP
        ld (ix+2),a
        inc b
        ld de,4
        add ix,de
.cn:    ; explosiones
        ld iy,expls
        ld c,EXPL_N
.x:     ld a,(iy+0)
        or a
        jr z,.xn
        ld a,(iy+2)
        add a,PF_Y-1
        ld (ix+0),a
        ld a,(iy+1)
        ld (ix+1),a
        ld a,(iy+0)
        cp 13
        ld e,SP_EXPL0
        jr nc,.xs
        cp 7
        ld e,SP_EXPL1
        jr nc,.xs
        ld e,SP_EXPL2
.xs:    ld (ix+2),e
        inc b
        ld de,4
        add ix,de
.xn:    ld de,4
        add iy,de
        dec c
        jr nz,.x
        ; misil
        ld a,(mis_act)
        or a
        jr z,.mn
        ld a,(mis_y)
        add a,PF_Y-1
        ld (ix+0),a
        ld a,(mis_x)
        ld (ix+1),a
        ld a,(mis_state)
        or a
        ld a,SP_MISD
        jr z,.md
        ld a,SP_MISF
.md:    ld c,a
        ld a,(mis_dir)
        bit 7,a
        ld a,c
        jr z,.mr
        add a,SP_MISFL-SP_MISF
.mr:    ld (ix+2),a
        inc b
        ld de,4
        add ix,de
.mn:    call boss_sprites
        ; el jugador, encima de todo
        ld a,(pdead)
        or a
        jr nz,.np
        ld a,(pinv)          ; invulnerable: se ve un dibujo sí y otro no (parpadeo regular)
        or a
        jr z,.vis
        ld a,(cpc_anim)
        and 1
        jr nz,.np
.vis:
        ld a,(py+1)
        add a,PF_Y-1
        ld (ix+0),a
        ld a,(px+1)
        ld (ix+1),a
        ld a,(pdir)
        rlca
        ld a,SP_ROBOT_RA
        jr nc,.pr
        ld a,SP_ROBOT_LA
.pr:    ld (ix+2),a
        inc b
.np:    ld a,b
        ld (spr_n),a
        ret

; Pinta la lista (cada sprite repone antes su fondo) y repone lo que quedó del cuadro anterior.
fam_spr: db SP_BAT_A,SP_WASP_A,SP_WOLF_A,SP_SCORPION_A,SP_SERPENT_A,SP_LION_A,SP_FLOWER_A

; ---------------------------------------------------------------- datos de un sprite
; IX = entrada de la lista. Deja sp_ptr, sp_y (línea de pantalla), sp_h, sp_nb, sp_bx (byte),
; sp_skip y sp_nbd (bytes que se ven por línea). Devuelve NZ si algo se ve.
spr_info:
        ld a,(ix+2)
        cp SP_ROBOT_LB+1
        jr nc,.tab
        ; robot: llama dentro del sprite, 3 fotogramas
        ld c,0
        cp SP_ROBOT_LA
        jr c,.rs
        ld c,3
.rs:    ld a,(cpc_anim)
.m3:    sub 3
        jr nc,.m3
        add a,3
        add a,c
        add a,a
        add a,a
        add a,a
        ld l,a
        ld h,0
        ld de,robot_frames
        jr .ent
.tab:   ld l,a
        ld h,0
        add hl,hl
        ld de,cspr_tab
.ent:   add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(ix+0)
        inc a
        add a,(hl)
        ld (sp_y),a
        inc hl
        ld a,(hl)
        ld (sp_h),a
        inc hl
        ld c,(hl)            ; bytes alineación 0
        inc hl
        ld b,(hl)            ; bytes alineación 1
        ld a,(ix+1)
        and 2
        ld a,c
        jr z,.a0
        ; alineación 1: detrás de las líneas de la alineación 0 (h * nb0 bytes)
        push bc
        ld a,(sp_h)
        ld b,a
        ld hl,0
        push de
        ld d,0
        ld e,c
.mu:    add hl,de
        djnz .mu
        pop de
        add hl,de
        ex de,hl
        pop bc
        ld a,b
.a0:    ld (sp_nb),a
.st:    ld (sp_ptr),de
        ; columna en bytes y recorte horizontal (bytes 2-61 visibles)
        ld a,(ix+1)
        rrca
        rrca
        and 3Fh
        ld c,a               ; primer byte
        xor a
        ld (sp_skip),a
        ld a,c
        cp 2
        jr nc,.l0
        ld a,2
        sub c
        ld (sp_skip),a
        ld c,2
.l0:    ld a,c
        ld (sp_bx),a
        ld a,(sp_skip)
        ld b,a
        ld a,(sp_nb)
        sub b
        jr c,.no
        jr z,.no
        ld b,a               ; bytes que quedan
        ld a,62
        sub c
        jr c,.no
        jr z,.no
        cp b
        jr nc,.w
        ld b,a
.w:     ld a,b
        ld (sp_nbd),a
        or a
        ret
.no:    xor a
        ret

; Rectángulo de celdas (dentro de las líneas sp_ymin..sp_ymax): D = fila inicial, E = fila final,
; B = columna, C = nº de columnas. Z si no se ve.
spr_rect:
        ld a,(sp_y)
        ld e,a
        cp PF_TOP
        jr nc,.y0
        ld a,PF_TOP
.y0:    ld d,a
        ld a,(sp_h)
        add a,e
        jr c,.no
        cp PF_BOT
        jr c,.y1
        ld a,PF_BOT
.y1:    cp d
        jr c,.no
        jr z,.no
        dec a
        sub PF_TOP
        rrca
        rrca
        rrca
        and 1Fh
        ld e,a
        ld a,d
        sub PF_TOP
        rrca
        rrca
        rrca
        and 1Fh
        ld d,a
        ld a,(sp_bx)
        srl a
        ld b,a
        ld a,(sp_nbd)
        ld c,a
        ld a,(sp_bx)
        add a,c
        dec a
        srl a
        sub b
        inc a
        ld c,a
        or a
        ret
.no:    xor a
        ret

; ---------------------------------------------------------------- pasadas (pantalla oculta)
; Recorre el rectángulo D..E x B..B+C-1 llamando a (rect_fn) con B = fila, C = columna.
; La función puede destruir A, DE, HL (no IX).
rect_each:
        ld a,c
        or a
        ret z
        ld a,d
.r:     ld (re_row),a
        push bc
.c:     push bc
        push de
        ld a,b
        ld c,a
        ld a,(re_row)
        ld b,a
        call rect_call
        pop de
        pop bc
        inc b
        dec c
        jr nz,.c
        pop bc
        ld a,(re_row)
        inc a
        cp e
        jr z,.r
        jr c,.r
        ret
rect_call:
        ld hl,(rect_fn)
        jp (hl)

cell_res:
        jp cell_chk
; B = fila, C = columna -> HL = r*32+c
cell_ofs:
        ld a,b
        rrca
        rrca
        rrca
        ld l,a
        and 1Fh
        ld h,a
        ld a,l
        and 0E0h
        or c
        ld l,a
        ret

; Repone el fondo de las cajas que se pintaron en esta pantalla la última vez.
spr_restore:
        ld hl,cell_res
        ld (rect_fn),hl
        ld a,(rn_old)
        or a
        ret z
        ld b,a
        ld hl,rects_old
.o:     push bc
        ld d,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        push hl
        call rect_each
        pop hl
        pop bc
        djnz .o
        ret

; Pinta los sprites (en orden: el robot, último, encima) y apunta sus cajas para la próxima vez.
spr_draw_all:
        xor a
        ld (rn_old),a
        ld a,(spr_n)
        or a
        ret z
        ld b,a
        ld ix,spr_list
.l:     push bc
        call spr_info
        jr z,.n
        call spr_rect
        jr z,.n
        ld a,(rn_old)
        cp RECT_MAX
        jr nc,.d
        inc a
        ld (rn_old),a
        add a,a
        add a,a
        ld l,a
        ld h,0
        push de
        ld de,rects_old-4
        add hl,de
        pop de
        ld (hl),d
        inc hl
        ld (hl),e
        inc hl
        ld (hl),b
        inc hl
        ld (hl),c
.d:     ld a,PF_TOP
        ld (sp_ymin),a
        ld a,PF_BOT
        ld (sp_ymax),a
        call spr_blit
.n:     ld de,4
        add ix,de
        pop bc
        djnz .l
        ret

; C = línea de pantalla, A = byte -> HL (página y base de la pantalla oculta). Conserva BC, DE.
line_addr:
        push de
        push af
        srl a
        ld e,a
        ld a,c
        rrca
        rrca
        rrca
        and 1Fh
        ld d,a
        call scr_addr
        ld a,c
        and 7
        add a,a
        add a,a
        add a,a
        add a,h
        ld h,a
        pop af
        and 1
        add a,l
        ld l,a
        pop de
        ret

; HL = línea siguiente (la fila de 64 bytes da la vuelta dentro de los 2 KB).
next_line:
        ld a,h
        add a,8
        ld h,a
        and 38h              ; ¿vuelve a la línea 0? (vale para las dos páginas)
        ret nz
        ld a,l
        add a,64
        ld l,a
        ld a,h
        adc a,0
        and 7
        push hl
        ld hl,page_h
        or (hl)
        pop hl
        ld h,a
        ret

; Pinta el sprite de sp_* recortado a las líneas sp_ymin..sp_ymax-1.
spr_blit:
        ld de,(sp_ptr)
        ld a,(sp_y)
        ld c,a
        ld a,(sp_h)
        ld b,a
.sk:    ld a,(sp_ymin)
        cp c
        jr z,.go
        jr c,.go
        ld a,(sp_nb)
        add a,e
        ld e,a
        jr nc,.s1
        inc d
.s1:    inc c
        djnz .sk
        ret
.go:    ld a,(sp_bx)
        call line_addr
.line:  ld a,(sp_ymax)
        cp c
        ret z
        ret c
        push bc
        push hl
        ld a,(sp_skip)
        add a,e
        ld e,a
        jr nc,.n0
        inc d
.n0:    ld a,(sp_nbd)
        ld b,a
.by:    ld a,(de)
        inc de
        or a
        jr z,.t
        push bc
        ld c,a
        ld b,mask_tbl/256
        ld a,(bc)
        and (hl)
        or c
        ld (hl),a
        pop bc
.t:     inc l            ; byte siguiente: si L da la vuelta, sube H dentro de los 2 KB de la línea
        jr nz,.t2
        ld a,h
        inc a
        xor h
        and 7
        xor h
        ld h,a
.t2:    djnz .by
        ld a,(sp_skip)
        ld b,a
        ld a,(sp_nbd)
        add a,b
        ld b,a
        ld a,(sp_nb)
        sub b
        add a,e
        ld e,a
        jr nc,.n1
        inc d
.n1:    pop hl
        call next_line
        pop bc
        inc c
        djnz .line
        ret

; Sprite sin recorte ni marcas (título y victoria): C = x, E = y de pantalla.
spr_plain:
        push bc
        ld a,e
        dec a
        ld (ix_tmp+0),a
        ld a,c
        ld (ix_tmp+1),a
        ld a,SP_ROBOT_RA
        ld (ix_tmp+2),a
        ld ix,ix_tmp
        call spr_info
        pop bc
        ret z
        xor a
        ld (sp_ymin),a
        ld a,192
        ld (sp_ymax),a
        jp spr_blit

; Tabla de máscaras: píxel de pluma 0 = transparente.
mask_build:
        ld hl,mask_tbl
.l:     ld a,l
        ld c,0
        and 0AAh
        jr nz,.p0
        ld c,0AAh
.p0:    ld a,l
        and 55h
        jr nz,.p1
        ld a,c
        or 55h
        ld c,a
.p1:    ld (hl),c
        inc l
        jr nz,.l
        ret
