; ================================================================ capa MSX: vídeo del juego
; Cola de celdas, colores de los géiseres, tabla de sprites (SAT) y marcador.

; Vuelca la cola de celdas sueltas al VDP (en el retrazado). Destruye todo.
flush_cells:
        ld a,(cell_qn)
        or a
        ret z
        ld b,a
        ld hl,cell_q
.l:     ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,NT_PF
        add hl,de
        call vdp_waddr
        pop hl
        ld a,(hl)
        inc hl
        out (VDP_D),a
        djnz .l
        xor a
        ld (cell_qn),a
        ret

; Actualiza en VRAM los colores de los tiles del géiser (en el retrazado).
gey_vram:
        ld a,(gey_shown)
        or a
        ret z
        xor a
        ld (gey_shown),a
        ld de,VRAM_CT+T_GEY*8
        ld b,3
.bank:  push bc
        push de
        ld a,(gey_state)
        cp 2
        ld hl,ph3_col+(T_GEY-64)*8
        call .tile
        pop de
        push de
        ld hl,(T_GEYT-T_GEY)*8
        add hl,de
        ex de,hl
        ld a,(gey_state)
        cp 1
        ccf                  ; C si estado >= 1 -> visible
        ccf
        ld hl,ph3_col+(T_GEYT-64)*8
        call .tile2
        pop de
        ld a,d
        add a,8
        ld d,a
        pop bc
        djnz .bank
        ret
; Z -> copia los colores de HL; NZ -> en blanco. DE = VRAM.
.tile:  push af
        ex de,hl
        call vdp_waddr
        ex de,hl
        pop af
        ld b,8
        jr z,.cp
.bl:    ld a,11h
        out (VDP_D),a
        nop
        nop
        djnz .bl
        ret
.cp:    ld a,(hl)
        out (VDP_D),a
        inc hl
        djnz .cp
        ret
; NC -> copia (estado >= 1), C -> en blanco.
.tile2: jr c,.t2b
        xor a
        jr .tile
.t2b:   or 1
        jr .tile

; ---------------------------------------------------------------- sprites
; Construye sat_buf. El jugador va siempre primero; el resto rota cada cuadro.
build_sat:
        ld ix,spr_list
        ld b,0               ; cuenta
        ; enemigos
        ld iy,enemies
        ld c,ENEMY_N
.e:     ld a,(iy+E_TYPE)
        cp 0FFh
        jr z,.en
        ld a,(iy+E_Y)
        add a,PF_Y-1
        ld (ix+0),a
        ld a,(iy+E_X)
        ld (ix+1),a
        ld a,(iy+E_TYPE)
        ld e,a
        ld d,0
        ld hl,fam_spr
        add hl,de
        ld a,(hl)
        ; fotograma: flor por estado, resto cada 8 cuadros
        push af
        ld a,(iy+E_TYPE)
        cp FAM_FLOWER
        jr nz,.an
        ld a,(iy+E_STATE)
        jr .af
.an:    ld a,(iy+E_ANIM)
        rrca
        rrca
        rrca
        and 1
.af:    ld d,a
        pop af
        bit 0,d
        jr z,.fa
        add a,4
.fa:    ld (ix+2),a
        ld hl,fam_col
        add hl,de
        ld a,e
        ld hl,fam_col
        ld e,a
        ld d,0
        add hl,de
        ld a,(hl)
        bit 7,(iy+E_FLAGS)
        jr z,.cl
        ld a,15
.cl:    ld (ix+3),a
        inc b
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
        ld (ix+3),15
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
        ld a,(cap_type)
        ld e,a
        ld d,0
        ld hl,cap_cols
        add hl,de
        ld a,(hl)
        ld (ix+3),a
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
        ld d,SP_EXPL0
        ld e,11
        jr nc,.xs
        cp 7
        ld d,SP_EXPL1
        ld e,9
        jr nc,.xs
        ld d,SP_EXPL2
        ld e,6
.xs:    ld (ix+2),d
        ld (ix+3),e
        inc b
        ld de,4
        add ix,de
.xn:    ld de,4
        add iy,de
        dec c
        jr nz,.x
        ; llama del propulsor (en la lista rotada: si parpadea, parece fuego)
        call flame_entry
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
        add a,SP_MISFL-SP_MISF   ; versiones mirando a la izquierda
.mr:    ld (ix+2),a
        ld (ix+3),11
        inc b
        ld de,4
        add ix,de
.mn:    ; chispa de aviso del jefe
        call boss_sprites
        ; ---- copia a sat_buf: jugador + lista rotada
        ld a,b
        ld (spr_n),a
        ld de,sat_buf
        ld a,(pdead)
        or a
        jr nz,.nop
        ld a,(pinv)
        and 4
        jr nz,.nop
        ld a,(py+1)
        add a,PF_Y-1
        ld (de),a
        inc de
        ld a,(px+1)
        ld (de),a
        inc de
        ld a,(pdir)
        rlca                 ; 1 -> 2, FFh -> FFh
        ld c,SP_ROBOT_RA
        jr nc,.pr
        ld c,SP_ROBOT_LA
.pr:    ld a,c
        ld (de),a
        inc de
        ld a,(shield)
        or a
        ld a,15
        jr z,.ps
        ld a,7
.ps:    ld (de),a
        inc de
.nop:   ld a,(spr_n)
        or a
        jr z,.end
        ld c,a
        ; inicio de la rotación = cuadro mod n
        ld a,(frame_cnt)
.mod:   cp c
        jr c,.m
        sub c
        jr .mod
.m:     ld b,c               ; B = cuenta restante
        ld c,a               ; C = índice actual
.cp:    push bc
        ld l,c
        ld h,0
        add hl,hl
        add hl,hl
        push de
        ld de,spr_list
        add hl,de
        pop de
        ld bc,4
        ldir
        pop bc
        inc c
        ld a,(spr_n)
        cp c
        jr nz,.cq
        ld c,0
.cq:    djnz .cp
.end:   ld a,208
        ld (de),a
        ret
; Añade la llama del propulsor a spr_list (IX destino, B cuenta). Conserva C.
flame_entry:
        ld a,(pdead)
        or a
        ret nz
        ld a,(pinv)
        and 4
        ret nz
        ld a,(game_state)
        cp GS_PLAY
        jr z,.ok
        cp GS_CLEAR
        ret nz
.ok:    ld a,(py+1)
        add a,PF_Y-1+9
        ld (ix+0),a
        ; fotograma 0-2 cada 3 cuadros
        ld a,(frame_cnt)
        ld e,0
.m3:    cp 9
        jr c,.f
        sub 9
        jr .m3
.f:     cp 3
        jr c,.g
        inc e
        cp 6
        jr c,.g
        inc e
.g:     ld a,(pdir)
        bit 7,a
        ld a,(px+1)
        jr nz,.left
        sub 4
        ld d,0
        jr nc,.x
        add a,32             ; borde izquierdo: bit EC (desplaza 32 a la izquierda)
        ld d,80h
.x:     ld (ix+1),a
        ld a,e
        add a,a
        add a,a
        add a,SP_FLAME1
        jr .pat
.left:  add a,12
        ld d,0
        ld (ix+1),a
        ld a,e
        add a,a
        add a,a
        add a,SP_FLAMEL1
.pat:   ld (ix+2),a
        push hl
        ld hl,flame_cols
        ld a,e
        add a,l
        ld l,a
        jr nc,.c
        inc h
.c:     ld a,(hl)
        pop hl
        or d
        ld (ix+3),a
        inc b
        ld de,4
        add ix,de
        ret
flame_cols: db 9,11,10

fam_spr: db SP_BAT_A,SP_WASP_A,SP_WOLF_A,SP_SCORPION_A,SP_SERPENT_A,SP_LION_A,SP_FLOWER_A
fam_col: db COL_BAT,COL_WASP,COL_WOLF,COL_SCORPION,COL_SERPENT,COL_LION,COL_FLOWER
cap_cols: db 9,5

; ---------------------------------------------------------------- HUD
hud_draw:
        ld a,(hud_dirty)
        or a
        ret z
        xor a
        ld (hud_dirty),a
        ld hl,str_h_pts
        ld de,NT_HUD1+4
        call print_at
        ld hl,score
        ld de,NT_HUD1+8
        call print_score
        ld hl,str_h_hi
        ld de,NT_HUD1+18
        call print_at
        ld hl,hiscore
        ld de,NT_HUD1+21
        call print_score
        ld hl,str_h_vid
        ld de,NT_HUD2+3
        call print_at
        ld hl,NT_HUD2+9
        ld a,(lives)
        call .digit
        ld hl,str_h_arma
        ld de,NT_HUD2+12
        call print_at
        ld hl,NT_HUD2+17
        ld a,(weapon)
        call .digit
        ld hl,str_h_fase
        ld de,NT_HUD2+20
        call print_at
        ld hl,NT_HUD2+25
        ld a,(phase)
        call .digit
        ld hl,NT_HUD2+27
        call vdp_waddr
        ld a,(shield)
        or a
        ld a,FONT_BASE
        jr z,.sh
        ld a,FONT_BASE+29    ; "S"
.sh:    out (VDP_D),a
        ld a,(has_missile)
        or a
        ld a,FONT_BASE
        jr z,.ms
        ld a,FONT_BASE+23    ; "M"
.ms:    nop
        out (VDP_D),a
        ret
.digit: push af
        call vdp_waddr
        pop af
        add a,FONT_BASE+1
        out (VDP_D),a
        ret

; ---------------------------------------------------------------- color de los jefes (sin animación)
; Los jefes son dibujos fijos; los estados se ven recoloreando en VRAM los tiles de cada zona:
; núcleo u ojo (rojo oscuro cerrado, rojo abierto, blanco al recibir un impacto), boca (roja
; al rugir, amarilla con la llamarada), emisores (cian vivos, azul oscuro destruidos).
boss_vram:
        ld a,(boss_state)
        or a
        ret z
        ; destello al perder vida
        ld a,(boss_hp)
        ld hl,mz_hp
        cp (hl)
        ld (hl),a
        jr nc,.nf
        ld a,4
        ld (mz_flash),a
.nf:    ld a,(mz_flash)
        or a
        jr z,.f0
        dec a
        ld (mz_flash),a
        ld a,1
.f0:    ld b,a
        ; zona 1: núcleo / ojo
        ld c,0F1h
        or a
        jr nz,.z1
        ld a,(core_open)
        or a
        ld c,81h
        jr nz,.z1
        ld c,61h
.z1:    ld a,c
        ld (mzcol+1),a
        ; zona 2: boca
        ld a,(tit_jaw)
        or a
        ld c,0F1h
        jr z,.z2
        ld a,(tit_flame)
        or a
        ld c,81h
        jr z,.z2
        ld c,0B1h
.z2:    ld a,c
        ld (mzcol+2),a
        ; zonas 3 y 4: emisores
        ld a,(em_hp)
        or a
        ld a,71h
        jr nz,.z3
        ld a,41h
.z3:    ld (mzcol+3),a
        ld a,(em_hp+1)
        or a
        ld a,71h
        jr nz,.z4
        ld a,41h
.z4:    ld (mzcol+4),a
        ; ¿ha cambiado algo?
        ld hl,mzcol+1
        ld b,4
        xor a
.s:     add a,(hl)
        rlca
        inc hl
        djnz .s
        ld hl,mz_sig
        cp (hl)
        ret z
        ld (hl),a
        ; recolorear: tabla por zona (nº, direcciones), FFh al final
        ld hl,cen_fxt
        ld a,(boss_kind)
        cp 5
        jr nz,.t
        ld hl,tit_fxt
.t:     ld c,1
.z:     ld a,(hl)
        cp 0FFh
        ret z
        inc hl
        or a
        jr z,.nz
        ld b,a
.a:     push bc
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ex de,hl
        ld a,c
        ld de,mzcol
        add a,e
        ld e,a
        jr nc,.c
        inc d
.c:     ld a,(de)
        ld e,a
        ld bc,8
        call vdp_fill
        pop hl
        pop bc
        djnz .a
.nz:    inc c
        jr .z
