; ================================================================ capa ZX: sprites por software
; Gráficos predesplazados (0, 2, 4, 6 píxeles) con máscara; tras pintar, las celdas tocadas
; se marcan para restaurarlas en el cuadro siguiente.

; Lista de sprites en spr_list (formato MSX: y-1, x, número de sprite, color).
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
        bit 1,(iy+E_FLAGS)
        jr z,.ex
        ld hl,fine
        sub (hl)
        jr c,.en
.ex:    ld (ix+1),a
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
        ld a,(zx_anim)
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
        ld a,(pinv)
        and 4
        jr nz,.np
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
spr_draw_all:
        ld a,(spr_n)
        or a
        jp z,old_pass
        ld b,a
        ld ix,spr_list
.d:     push bc
        ld a,(ix+0)
        inc a
        ld (spr_y),a
        ld a,(ix+1)
        ld (spr_x),a
        ld a,(ix+2)
        call spr_load
        ex de,hl
        ; robot: fotograma de la llama
        ld a,(ix+2)
        cp SP_ROBOT_LB+1
        jr nc,.nr
        ld a,(zx_anim)
.m3:    sub 3
        jr nc,.m3
        add a,3
        jr z,.nr
        ld hl,ROBOT_FRAME
        dec a
        jr z,.r1
        add hl,hl
.r1:    add hl,de
        ex de,hl
.nr:    ex de,hl
        call spr_game
        ld de,4
        add ix,de
        pop bc
        djnz .d
        jp old_pass

; A = número de sprite MSX -> HL = gráficos; spr_h, spr_w, spr_str; spr_y += primera línea.
spr_load:
        ld l,a
        ld h,0
        add hl,hl            ; *2 -> 8 bytes por entrada
        ld de,zspr_tab
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(spr_y)
        add a,(hl)
        ld (spr_y),a
        inc hl
        ld a,(hl)
        and 7Fh
        ld (spr_h),a
        ld a,(hl)
        rlca
        ld a,8
        jr nc,.w
        add a,a
.w:     ld (spr_w),a
        inc hl
        ld a,(hl)
        inc hl
        push de
        ld e,a
        ld d,(hl)
        ld (spr_str),de
        inc hl
        ld a,(hl)
        ld (spr_xl),a
        inc hl
        ld a,(hl)
        ld (spr_xr),a
        pop de
        ex de,hl
        ret

fam_spr: db SP_BAT_A,SP_WASP_A,SP_WOLF_A,SP_SCORPION_A,SP_SERPENT_A,SP_LION_A,SP_FLOWER_A

; Sprite del juego: HL = gráficos, spr_x, spr_y (línea de pantalla), spr_w.
; Primero repone el fondo de las celdas que va a tapar (las que no se hayan repuesto ya en
; este cuadro) y lo pinta enseguida: así el borrado y el dibujo van seguidos.
spr_game:
        push hl
        call spr_rect
        jr z,.no
        ; el robot repone su caja entera (la pasada de scroll no la ha tocado)
        ld a,(ix+2)
        cp SP_ROBOT_LB+1
        jr nc,.r
        ld a,(sk_cn)
        or a
        jr z,.r
        ld c,a
        ld a,(sk_c0)
        ld b,a
        ld a,(sk_r0)
        ld d,a
        ld e,a
        ld a,(sk_rn)
        dec a
        add a,e
        ld e,a
.r:     call new_rect
        call rect_restore
        pop hl
        ld a,(spr_y)
        ld e,a
        ld a,(spr_x)
        ld c,a
        ld a,PF_TOP
        ld (spr_ymin),a
        ld a,PF_BOT
        ld (spr_ymax),a
        jp spr_draw
.no:    pop hl
        ret

; Rectángulo de celdas del sprite (spr_x, spr_y, spr_h, spr_xl, spr_xr) dentro del área:
; D = fila inicial, E = fila final, B = columna, C = nº de columnas. Z si no se ve.
spr_rect:
        ld a,(spr_h)
        ld b,a
        ld a,(spr_y)
        cp 192
        jr nc,.no
        ld e,a
        cp PF_TOP
        jr nc,.y0
        ld a,PF_TOP
.y0:    ld d,a               ; primera línea visible
        ld a,e
        add a,b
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
        ld e,a               ; fila final
        ld a,d
        sub PF_TOP
        rrca
        rrca
        rrca
        and 1Fh
        ld d,a               ; fila inicial
        ; columnas con píxeles: (x+xl)/8 .. (x+xr)/8
        ; (el sprite se dibuja en x par: x impar queda un píxel a la izquierda)
        ld a,(spr_x)
        and 0FEh
        ld (spr_xe),a
        ld a,(spr_xr)
        ld hl,spr_xe
        add a,(hl)
        ld c,31
        jr c,.xr
        rrca
        rrca
        rrca
        and 1Fh
        ld c,a
.xr:    ld a,(spr_xl)
        add a,(hl)
        rrca
        rrca
        rrca
        and 1Fh
        ld b,a               ; columna inicial
        ld a,c
        sub b
        inc a
        ld c,a               ; nº de columnas
        or a                 ; NZ
        ret
.no:    xor a
        ret

; Sprite sin recorte ni marcas (título y victoria): A = número de sprite, C = x, E = y.
spr_plain:
        push bc
        ld a,e
        ld (spr_y),a
        ld a,SP_ROBOT_RA
        call spr_load
        pop bc
        ld a,(spr_y)
        ld e,a
        xor a
        ld (spr_ymin),a
        ld a,192
        ld (spr_ymax),a
        jp spr_draw

; HL = gráficos predesplazados, C = x, E = y de pantalla; spr_w, spr_h, spr_str.
; Devuelve C si se ha pintado algo.
spr_draw:
        ld a,(spr_w)
        cp 16
        ld a,3
        jr z,.w
        ld a,2
.w:     ld (spr_nbf),a
        ld a,(spr_h)
        ld d,a
        ; desplazamiento (x>>1)&3 -> + k*bloque
        ld a,c
        rrca
        and 3
        jr z,.k0
        push de
        ld de,(spr_str)
.k:     add hl,de
        dec a
        jr nz,.k
        pop de
.k0:    ; columna y bytes visibles
        ld a,c
        rrca
        rrca
        rrca
        and 1Fh
        ld (spr_col),a
        ld c,a
        ld a,32
        sub c
        ld c,a
        ld a,(spr_nbf)
        cp c
        jr c,.nb
        ld a,c
.nb:    ld (spr_nb),a
        ; líneas visibles [y0, y1)
        ld a,(spr_ymin)
        sub e
        jr c,.top            ; empieza dentro
        jr z,.top
        ; recorte arriba: saltar A líneas
        cp d
        ret nc               ; todo por encima
        ld c,a
        ld a,d
        sub c
        ld d,a               ; líneas restantes
        ld a,(spr_nbf)
        add a,a
        push de
        ld e,a
        ld d,0
.sk:    add hl,de
        dec c
        jr nz,.sk
        pop de
        ld a,(spr_ymin)
        ld e,a
.top:   ld a,e
        ld (spr_y0),a
        ; recorte abajo
        ld a,(spr_ymax)
        sub e
        jp c,.none
        ret z
        cp d
        jr nc,.nl
        ld d,a
.nl:    ld a,e
        add a,d
        ld (spr_y1),a
        ; dirección de pantalla de la línea E y columna
        ld a,e
        and 38h
        rlca
        rlca
        ld c,a
        ld a,(spr_col)
        or c
        ld c,a
        ld a,e
        and 0C0h
        rrca
        rrca
        rrca
        ld b,a
        ld a,e
        and 7
        or b
        or 40h
        ld b,a               ; BC = pantalla
        ld a,(spr_nb)
        cp 3
        jr z,.l3
        cp 2
        jr z,.l2
        ; ---- 1 byte por línea (borde derecho)
        ld a,(spr_nbf)
        add a,a
        dec a
        ld e,a
.l1:    ld a,(bc)
        and (hl)
        inc hl
        or (hl)
        ld (bc),a
        ld a,e
        add a,l
        ld l,a
        jr nc,.l1a
        inc h
.l1a:   inc b
        ld a,b
        and 7
        jr nz,.l1b
        ld a,c
        add a,32
        ld c,a
        jr c,.l1b
        ld a,b
        sub 8
        ld b,a
.l1b:   dec d
        jr nz,.l1
        scf
        ret
        ; ---- 2 bytes por línea
.l2:    ld a,(spr_nbf)
        cp 2
        ld a,0
        jr z,.l2s
        ld a,2               ; 16 de ancho recortado: saltar el tercer byte
.l2s:   ld (spr_skip),a
.l2l:   ld e,c
        ld a,(bc)
        and (hl)
        inc hl
        or (hl)
        inc hl
        ld (bc),a
        inc c
        ld a,(bc)
        and (hl)
        inc hl
        or (hl)
        inc hl
        ld (bc),a
        ld c,e
        ld a,(spr_skip)
        add a,l
        ld l,a
        jr nc,.l2a
        inc h
.l2a:   inc b
        ld a,b
        and 7
        jr nz,.l2b
        ld a,c
        add a,32
        ld c,a
        jr c,.l2b
        ld a,b
        sub 8
        ld b,a
.l2b:   dec d
        jr nz,.l2l
        scf
        ret
        ; ---- 3 bytes por línea
.l3:    ld e,c
        ld a,(bc)
        and (hl)
        inc hl
        or (hl)
        inc hl
        ld (bc),a
        inc c
        ld a,(bc)
        and (hl)
        inc hl
        or (hl)
        inc hl
        ld (bc),a
        inc c
        ld a,(bc)
        and (hl)
        inc hl
        or (hl)
        inc hl
        ld (bc),a
        ld c,e
        inc b
        ld a,b
        and 7
        jr nz,.l3b
        ld a,c
        add a,32
        ld c,a
        jr c,.l3b
        ld a,b
        sub 8
        ld b,a
.l3b:   dec d
        jr nz,.l3
        scf
        ret
.none:  or a
        ret
