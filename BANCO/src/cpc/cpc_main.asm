; ================================================================
;  UNIDAD ZERO - Amstrad CPC 64K
;  2026 Tony C. Ware
;  Misma lógica que las versiones MSX y Spectrum (src/core); esta capa pone el modo 0 a 16
;  colores, scroll fino de 4 píxeles, sprites por software, la BSO del PSG y la entrada.
; ================================================================
ZX          equ 0
CPC         equ 1
STARS       equ 0
TIMING      equ 0               ; marcas de tiempo para el emulador de pruebas (0 en la versión final: el puerto FAxx es el del motor del disco)
FINE8       equ 1               ; scroll a saltos de 8 píxeles con R12/R13 (el fino por software no es compatible con el anillo)
        include "../cpc_cfg.inc"     ; ORACLE (pruebas; 0 en la versión final), lo escribe cpcmake
        include "../const.inc"

STACK_TOP   equ 3FF0h
PF_TOP      equ 24              ; primera línea de pantalla del área de juego
PF_BOT      equ 168             ; primera línea por debajo
RECT_MAX    equ 24
OVL_MAX     equ 12
blank_tile  equ cpc_common
BUF_SZ      equ buf_work_end-buf_work

        org 0040h
; ---------------------------------------------------------------- carga desde disco (RUN"UZ")
; Con el firmware aún vivo: lee los bancos 4 a 7 del 6128 (datos, música, fases) con AMSDOS y salta
; al arranque. La instantánea SNA ya trae la memoria cargada y empieza en «entry».
; RUN"UZ" de un binario reinicia el firmware sin las ROM de ampliación: sin esto, AMSDOS queda
; apagado y CAS IN OPEN va a la cinta ("Press PLAY then any key"). Se vuelve a encender la
; ROM 7 (AMSDOS) conservando la unidad desde la que se arrancó.
loader: ld hl,(0BE7Dh)       ; zona de trabajo de AMSDOS: el primer byte es la unidad
        ld a,(hl)
        push af
        ld c,7
        ld de,0040h
        ld hl,0ABFFh
        call 0BCCEh          ; KL INIT BACK
        pop af
        ld hl,(0BE7Dh)
        ld (hl),a
        ld b,4
        ld hl,ld_list
.f:     push bc
        ld c,(hl)            ; configuración de RAM
        inc hl
        push hl
        ld b,7Fh
        out (c),c
        ld hl,ld_name
        ld b,6
        ld de,0C000h         ; búfer de AMSDOS (en la pantalla)
        call 0BC77h          ; CAS IN OPEN
        ld hl,4000h
        call 0BC83h          ; CAS IN DIRECT
        call 0BC7Ah          ; CAS IN CLOSE
        ld hl,ld_name+5
        inc (hl)             ; UZB4 -> UZB5 -> ...
        pop hl
        pop bc
        djnz .f
        ld bc,7FC0h
        out (c),c
        jr entry
ld_list: db 0C4h,0C5h,0C6h,0C7h
ld_name: db "UZBK.4"

entry:  di
        ld sp,STACK_TOP
        im 1
        ld a,0C3h
        ld (0038h),a
        ld hl,isr
        ld (0039h),hl
        ld bc,7F9Ch          ; modo 0, ROM apagadas
        out (c),c
        ld bc,7FC4h          ; banco 4 en 4000h (datos y RAM) para siempre
        out (c),c
        ld bc,0F782h
        out (c),c
        ld hl,crtc_tab
        ld d,0
.cr:    ld a,(hl)
        cp 0FFh
        jr z,.cre
        ld b,0BCh
        out (c),d
        ld b,0BDh
        out (c),a
        inc hl
        inc d
        jr .cr
.cre:   ld hl,ram_start
        ld bc,cpc_ram_end-ram_start
        xor a
        call memset
        call pal_phase
        call mask_build
        call txt_tables
        ld hl,1234h
        ld (seed),hl
        ld hl,score_init
        ld de,hiscore
        ld bc,3
        ldir
        ld a,2
        ld (st_r),a
        inc a
        ld (st_d),a
        ld bc,7FC5h
        out (c),c
        call snd_init
        ld bc,7FC4h
        out (c),c
        ei
        call title_init
; ---------------------------------------------------------------- bucle principal
main_loop:
.w:     ld a,(vbl)
        cp 2
        jr nc,.go
        halt
        jr .w
.go:    di
        ld a,(vbl)
        ld b,a
        xor a
        ld (vbl),a
        ei
        ld a,b
        cp 13
        jr c,.n
        ld a,12
.n:
        if ORACLE
        ld hl,(or_cnt)       ; pruebas: pasos fijos por dibujo (1-6), iguales en las dos construcciones
        inc hl
        ld (or_cnt),hl
        ld a,l
        and 7
        ld e,a
        ld d,0
        ld hl,or_ticks
        add hl,de
        ld a,(hl)
        endif
        ld (nticks),a
        ld e,a
        ld d,0
        ld hl,cnt_tk
        add hl,de
        inc (hl)
        cp 3
        jr c,.ok
        ld hl,(late_frames)
        inc hl
        ld (late_frames),hl
.ok:    ld a,(nticks)
.tk:    push af
        call tick
        pop af
        dec a
        jr nz,.tk
        ld a,(game_state)
        or a
        jr z,main_loop
        cp GS_VICTORY
        jr nc,main_loop
        call render_prep
        if ORACLE==2
        xor a                ; referencia: cada dibujo, la pantalla entera
        ld (buf0+BW_VALID),a
        ld (buf1+BW_VALID),a
        endif
        call render_draw
        jp main_loop
        if ORACLE
or_ticks: db 1,3,4,2,6,3,1,5
        endif

tick:   ld hl,(frame_cnt)
        inc hl
        ld (frame_cnt),hl
        call read_input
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
score_init: db 00h,50h,00h
crtc_tab: db 63,32,42,8Eh,38,0,24,30,0,7,0,0,30h,0,0FFh

; Interrupción (300 por segundo). La del VSYNC cuenta el cuadro y toca la música (banco 5).
isr:    push af
        push bc
        ld b,0F5h
        in a,(c)
        rra
        jr nc,.nv
        xor a
        ld (int_n),a
        ld a,(vbl)
        inc a
        ld (vbl),a
        ld a,(fcount)
        inc a
        ld (fcount),a
        push de
        push hl
        ld bc,7FC5h
        out (c),c
        call snd_tick
        ld bc,7FC4h
        out (c),c
        pop hl
        pop de
        pop bc
        pop af
        ei
        ret
.nv:    ld a,(int_n)
        inc a
        ld (int_n),a
        pop bc
        pop af
        ei
        ret

; ---------------------------------------------------------------- bloques de datos (bancos 6 y 7)
; A = bloque (0-4 fases, 5 título): se copia a WORK pasando por la pantalla 8000h (oculta).
load_blob:
        ld l,a
        add a,a
        add a,a
        add a,l              ; *5
        ld e,a
        ld d,0
        ld hl,blob_dir
        add hl,de
        ld c,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push de
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl               ; HL = origen, DE = longitud
        push de
        di
        ld b,7Fh
        out (c),c
        ld b,d
        ld c,e
        ld de,8000h
        ldir
        ld bc,7FC4h
        out (c),c
        pop bc
        ld hl,8000h
        ld de,WORK
        ldir
        ei
        ret

; ---------------------------------------------------------------- doble pantalla
; Bloque por pantalla (BUF_SZ bytes): se copia a las variables de trabajo al dibujar en ella.
buf_load:
        ld a,(bb)
        call buf_ptr
        ld de,buf_work
        ld bc,BUF_SZ
        ldir
        ld a,(bb)
        or a
        ld hl,fbs0
        jr z,.f
        ld hl,fbs1
.f:     ld (fbs_ptr),hl
        ret
buf_save:
        ld a,(bb)
        call buf_ptr
        ex de,hl
        ld hl,buf_work
        ld bc,BUF_SZ
        ldir
        ret
buf_ptr:
        or a
        ld hl,buf0
        ret z
        ld hl,buf1
        ret

; Las dos pantallas, sin nada: la próxima vez se dibujan enteras.
buf_inval:
        xor a
        ld (buf0+BW_VALID),a
        ld (buf1+BW_VALID),a
        ld a,0C0h
        ld (buf0+BW_PAGE),a
        ld a,80h
        ld (buf1+BW_PAGE),a
        ret

; Espera a que la pantalla oculta haya dejado de verse (el CRTC toma la base al empezar la imagen,
; 72 líneas después del VSYNC: interrupción 2 del cuadro siguiente al cambio).
wait_flip:
        ld a,(fcount)
        ld hl,flip_f
        sub (hl)
        cp 2
        ret nc
        or a
        jr z,.w
        ld a,(int_n)
        cp 2
        ret nc
.w:     halt
        jr wait_flip

; Muestra la pantalla bb (página y base) y la siguiente vez se dibuja en la otra.
flip:   call crtc_base
        ld a,(fcount)
        ld (flip_f),a
        ld a,(bb)
        xor 1
        ld (bb),a
        ret

; ---------------------------------------------------------------- cuadro
render_prep:
        call compose
        ld a,(blit_full)
        or a
        jr z,.nf
        ld hl,fb_ver
        inc (hl)
.nf:    xor a
        ld (blit_full),a
        ld (cell_qn),a
        ld hl,cpc_anim
        inc (hl)
        ld a,(gey_shown)
        or a
        jr z,.ng
        xor a
        ld (gey_shown),a
        call gey_tiles
        ld hl,gey_ver
        inc (hl)
.ng:    ld a,(st_r)
        add a,2
        cp 0FEh
        jr c,.s
        ld hl,stamp
        ld bc,PF_BYTES
        xor a
        call memset
        ld a,2
.s:     ld (st_r),a
        inc a
        ld (st_d),a
        call boss_pal
        jp spr_build

render_draw:
        call wait_flip
        call buf_load
        ld a,(r_valid)
        or a
        jr z,.full
        ld a,(scroll_on)
        ld hl,d_scroll
        cp (hl)
        jr nz,.full
        or a
        jr z,.noscr
        ; pasos de scroll que le faltan a esta pantalla
        ld a,(d_head)
        ld b,a
        ld a,(nt_head)
        sub b
        and 1Fh
        jr z,.ovl
        cp 8
        jr nc,.full
        call scroll_k
        jr .ovl
.noscr: ld a,(fb_ver)
        ld hl,bf_fbv
        cp (hl)
        jr z,.ovl
        ld (hl),a
        call fbs_pass
        jr .ovl
.full:  call cpc_cls
        call hud_inval
        xor a
        ld (rn_old),a
        ld (ovl_cur),a
        call full_pass
        ld hl,frame_buf
        ld de,(fbs_ptr)
        ld bc,PF_BYTES
        ldir
        ld a,(fb_ver)
        ld (bf_fbv),a
        ld a,(gey_ver)
        ld (bf_geyv),a
        ld a,1
        ld (r_valid),a
.ovl:   ld a,(nt_head)
        ld (d_head),a
        ld a,(scroll_on)
        ld (d_scroll),a
        ; sprites viejos, textos y disparos
        call spr_restore
        call ovl_build
        ld hl,ovl_old
        call ovl_draw
        ld hl,ovl_cur
        call ovl_draw
        ld a,(gey_ver)
        ld hl,bf_geyv
        cp (hl)
        jr z,.g
        ld (hl),a
        call gey_cells
.g:     call spr_draw_all
        ld a,0FFh
        ld (hud_shift),a     ; (sin uso)
        xor a
        ld (hud_shift),a
        call hud_full
        call buf_save
        jp flip

; A = pasos de 8 píxeles que le faltan a esta pantalla.
scroll_k:
        ld (k_n),a
        add a,a
        ld e,a
        ld d,0
        ld hl,(sbase)
        add hl,de
        ld a,h
        and 7
        ld h,a
        ld (sbase),hl
        ; marcador quieto (la memoria de sus filas se corre 2k bytes)
        ld d,1
        call hud_shiftk
        ld d,22
        call hud_shiftk
        ; listas de esta pantalla: una columna menos por paso
        ld a,(k_n)
        ld c,a
        ld hl,rects_old+2
        ld a,(rn_old)
        ld b,a
        call lst_shift4
        ld a,(k_n)
        ld c,a
        ld hl,ovl_cur+2
        ld a,(ovl_cur)
        ld b,a
        call lst_shift3
        ; columnas nuevas: de 31-k a 30
        ld a,(k_n)
        ld b,a
        ld a,31
        sub b
        jr nc,.c0
        xor a
.c0:    ld (k_c),a
        ld b,0
.r:     ld a,(k_c)
        ld c,a
.c:     call cell_chk
        inc c
        ld a,c
        cp 31
        jr c,.c
        inc b
        ld a,b
        cp ROWS
        jr nz,.r
        ; bordes: columnas 0 y 31 del área; a la derecha de las filas 0, 2, 21 y 23, lo que entra
        ld d,3
.e:     ld e,0
        call blank_cell
        ld e,31
        call blank_cell
        inc d
        ld a,d
        cp 21
        jr nz,.e
        ; las celdas del marcador que entran en blanco se vuelven a escribir (cuando k es grande)
        ld a,(k_n)
        ld b,a
        ld a,32
        sub b
        jr nc,.h0
        xor a
.h0:    ld e,a
        ld d,0
        ld hl,hud_old1
        add hl,de
        ld b,a
        ld a,32
        sub b
        ld b,a
.h1:    ld (hl),0FFh
        push hl
        ld de,hud_old22-hud_old1
        add hl,de
        ld (hl),0FFh
        pop hl
        inc hl
        djnz .h1
        ld hl,k_rows
.kr:    ld a,(hl)
        cp 0FFh
        ret z
        ld d,a
        inc hl
        push hl
        ld a,(k_n)
        ld b,a
        ld a,32
        sub b
        jr nc,.k0
        xor a
.k0:    ld e,a
.kb:    call blank_cell
        inc e
        ld a,e
        cp 32
        jr c,.kb
        pop hl
        jr .kr
k_rows: db 0,1,2,21,22,23,0FFh

; Listas: B entradas, columna en (HL), C = columnas a restar (sin bajar de 0).
lst_shift4:
        ld de,4
        jr lst_sh
lst_shift3:
        ld de,3
lst_sh: ld a,b
        or a
        ret z
.l:     ld a,(hl)
        sub c
        jr nc,.s
        xor a
.s:     ld (hl),a
        add hl,de
        djnz .l
        ret

; D = fila del marcador: la memoria de la fila se corre 2k bytes para que siga en su sitio.
hud_shiftk:
        ld a,(k_n)
        add a,a
        ld (sk_b),a
        ld b,a
        ld a,64
        sub b
        ret c
        ret z
        ld (sm_n),a          ; bytes que se copian
        ld e,0
        call scr_addr        ; celda 0 con la base nueva
        ; = celda 0 vieja + 2k: la vieja está 2k más abajo
        ld a,(sk_b)
        ld c,a
        ld a,l
        sub c
        ld l,a
        jr nc,.a
        dec h
.a:     ld a,h
        and 7
        ld h,a
        ld a,(page_h)
        or h
        ld h,a
        ld b,8
.l:     push bc
        push hl
        ld a,h
        and 38h
        ld (sm_lb),a
        ; ¿cabe sin cruzar el final de los 2 KB? (desplazamiento + 64 <= 800h)
        ld a,h
        and 7
        ld d,a
        ld e,l
        push hl
        ld hl,64
        add hl,de
        ld a,h
        pop hl
        cp 8
        jr nc,.slow
        jr nz,.fast
        ld a,l               ; justo 800h: también cabe
.fast:  ld a,(sm_n)
        dec a
        ld e,a
        ld d,0
        add hl,de            ; último byte de origen
        push hl
        ld a,(sk_b)
        ld e,a
        add hl,de
        ex de,hl             ; DE = destino
        pop hl
        ld a,(sm_n)
        ld c,a
        ld b,0
        lddr
        jr .nx
.slow:  ld a,(sm_n)
        dec a
        ld e,a
        ld d,0
        add hl,de
        call sm_wrap
        ld a,(sm_n)
        ld b,a
.s:     ld a,(hl)
        push hl
        ld a,(sk_b)
        ld e,a
        ld d,0
        ld a,(hl)
        add hl,de
        call sm_wrap
        ld (hl),a
        pop hl
        dec hl
        call sm_wrap
        djnz .s
.nx:    pop hl
        ld a,h
        add a,8
        ld h,a
        pop bc
        djnz .l
        ret
sm_wrap:
        push af
        ld a,h
        and 7
        push hl
        ld hl,sm_lb
        or (hl)
        ld hl,page_h
        or (hl)
        pop hl
        ld h,a
        pop af
        ret

; ---------------------------------------------------------------- color de los jefes (paleta)
; Centinela: pluma 12 casco (librea del Mk), 13 núcleo, 14 compuertas.
; Titanio: 12 ojo, 13 boca, 14 y 15 emisores. Fuera de la pelea, las plumas de la fase.
boss_pal:
        ld a,(boss_state)
        or a
        jr nz,.on
        ld a,(pal_boss)
        or a
        ret z
        xor a
        ld (pal_boss),a
        jp pal_phase
.on:    ld a,1
        ld (pal_boss),a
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
.f0:    ; zona 1: núcleo / ojo
        ld c,26              ; blanco vivo
        or a
        jr nz,.z1
        ld a,(core_open)
        or a
        ld c,6               ; rojo vivo
        jr nz,.z1
        ld c,3               ; rojo
.z1:    ld a,(boss_kind)
        cp 5
        jr z,.tit
        ; Centinela
        ld a,c
        ld c,13
        call pal_fw
        ld a,(boss_kind)
        dec a
        and 3
        ld e,a
        ld d,0
        ld hl,livery_fw
        add hl,de
        ld a,(hl)
        ld c,12
        call pal_fw
        ld a,24              ; compuertas amarillas
        ld c,14
        jp pal_fw
.tit:   ld a,c
        ld c,12
        call pal_fw
        ; boca: blanca, roja al rugir, amarilla con la llamarada
        ld a,(tit_jaw)
        or a
        ld a,26
        jr z,.z2
        ld a,(tit_flame)
        or a
        ld a,6
        jr z,.z2
        ld a,24
.z2:    ld c,13
        call pal_fw
        ; emisores: cian vivos, azules destruidos
        ld a,(em_hp)
        or a
        ld a,20
        jr nz,.z3
        ld a,1
.z3:    ld c,14
        call pal_fw
        ld a,(em_hp+1)
        or a
        ld a,20
        jr nz,.z4
        ld a,1
.z4:    ld c,15
        jp pal_fw
livery_fw: db 24,8,18,20        ; Mk I amarillo, II magenta, III verde, IV cian

; ---------------------------------------------------------------- ganchos del flujo común
lay_phase_begin:
        call mus_stop
        call show0
        ld a,(phase)
        dec a
        call load_blob
        jp buf_inval

; Pantalla 0 (C000h) a la vista, sin desplazar y en negro; la siguiente se dibuja en la 1.
show0:  ld a,0C0h
        ld (page_h),a
        ld hl,0
        ld (sbase),hl
        call cpc_cls
        call crtc_base
        ld a,1
        ld (bb),a
        ld a,(fcount)
        ld (flip_f),a
        ret

; Tablas de la fase: dirección de los gráficos de cada tile y tiles lisos.
lay_phase_gfx:
        ; 0-63: comunes
        ld hl,cpc_common
        ld c,0
.a:     call .put
        ld de,16
        add hl,de
        inc c
        ld a,c
        cp 64
        jr nz,.a
        ; 64-127: la fase (los que no existan, vacíos)
        ld hl,(ph_pat)
        ld a,(tmp16)
        ld b,a
.b:     ld a,b
        or a
        jr z,.b0
        dec b
        call .put
        ld de,16
        add hl,de
        jr .bn
.b0:    push hl
        ld hl,cpc_common
        call .put
        pop hl
.bn:    inc c
        ld a,c
        cp 128
        jr nz,.b
        ; 128-255: el jefe de la fase
        ld hl,cen_gfx
        ld a,(phase)
        cp 5
        jr nz,.c
        ld hl,tit_gfx
.c:     call .put
        ld de,16
        add hl,de
        inc c
        jr nz,.c
.g:     ; gráficos de los géiseres (fase 3)
        ld a,(phase)
        cp 3
        ret nz
        ld a,(tptr_lo+T_GEY)
        ld (gey_gfx),a
        ld a,(tptr_hi+T_GEY)
        ld (gey_gfx+1),a
        ld a,(tptr_lo+T_GEYT)
        ld (gey_gfx+2),a
        ld a,(tptr_hi+T_GEYT)
        ld (gey_gfx+3),a
        ret
.put:   ld e,c
        ld d,tptr_lo/256
        ld a,l
        ld (de),a
        inc d
        ld a,h
        ld (de),a
        ret

lay_phase_show:
        call hud_inval
        call pal_phase
        xor a
        ld (pal_boss),a
        call render_prep
        jp render_draw

lay_frame:
        ret

; Marcador desconocido: la próxima vez se pinta entero.
hud_inval:
        ld hl,hud_old1
        ld bc,64
        ld a,0FFh
        jp memset

; Columna 0 del área de juego y esquina de abajo a la derecha en negro.
edge_blank:
        ld d,3
.r:     ld e,0
        call blank_cell
        inc d
        ld a,d
        cp 21
        jr nz,.r
        ld de,171Fh
        ; sigue
; D = fila, E = columna: celda negra.
blank_cell:
        call scr_addr
        push de
        ld de,cpc_common
        call put_tile16
        pop de
        ret

; ---------------------------------------------------------------- título
title_init:
        xor a
        ld (game_state),a
        ld (paused),a
        call mus_stop
        call pal_phase
        call show0
        ld a,5               ; logotipo (bloque del título)
        call load_blob
        ; récord en rojo y centrado: "HI 0050000" (10 columnas -> columna 11)
        ld a,txt_red/256
        ld (txt_page),a
        ld hl,str_h_hi
        ld de,000Bh
        call print_at
        ld hl,hiscore
        ld de,000Eh
        call print_score
        ld a,txt_id/256
        ld (txt_page),a
        ; logotipo
        ld hl,logo0_map
        ld de,020Ah
        ld bc,2*256+LOGO0_W
        call draw_logo
        ld hl,logo1_map
        ld de,040Ch
        ld bc,2*256+LOGO1_W
        call draw_logo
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
        ld de,1305h
        call print_at
        call title_diff
        ld hl,str_press
        ld b,21
        call print_center
        ld hl,str_copy
        ld b,23
        call print_center
        ld c,40
        ld e,24
        call spr_plain
        ; la melodía del título suena una vez al llegar
        ld a,MUS_TITLE
        call mus_play
.p:     halt
        call title_input
        jr nc,.p
        jp new_game

; Devuelve C si hay que empezar. Cambia la dificultad con izquierda/derecha.
title_input:
        call read_input
        ld a,(joy_new)
        and (1<<IN_LEFT)|(1<<IN_RIGHT)
        jr z,.nd
        ld a,(difficulty)
        xor 1
        ld (difficulty),a
        call title_diff
.nd:    ld a,(joy_new)
        and (1<<IN_FIRE)|(1<<IN_FIRE2)
        ret z
        scf
        ret

title_diff:
        ld hl,str_normal
        ld a,(difficulty)
        or a
        jr z,.n
        ld hl,str_expert
.n:     ld de,1311h
        jp print_at

; HL = mapa, D = fila, E = columna, B = filas, C = ancho.
draw_logo:
.r:     push bc
        push de
.c:     push bc
        push de
        ld a,(hl)
        inc hl
        push hl
        or a
        jr z,.e
        sub 64
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,logo_gfx
        add hl,bc
        push hl
        call scr_addr
        pop de
        call put_tile16
.e:     pop hl
        pop de
        inc e
        pop bc
        dec c
        jr nz,.c
        pop de
        inc d
        pop bc
        djnz .r
        ret

st_title:
        ret

; ---------------------------------------------------------------- victoria
victory:
        call update_hiscore
        ld a,GS_VICTORY
        ld (game_state),a
        xor a
        ld (pal_boss),a
        call pal_phase
        call show0
        call cpc_cls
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
        ld de,0E09h
        call print_at
        ld hl,score
        ld de,0E10h
        call print_score
        ld hl,str_v5
        ld b,17
        call print_center
        ld hl,str_copy
        ld b,21
        call print_center
        ld c,120
        ld e,19*8
        call spr_plain
        ld a,MUS_VICTORY
        jp mus_play

st_victory:
.w:     halt
        call read_input
        ld a,(joy_new)
        and (1<<IN_FIRE)|(1<<IN_FIRE2)
        jr z,.w
        jp title_init

        include "cpc_io.asm"
        include "cpc_sound.asm"
        include "cpc_render.asm"
        include "cpc_sprites.asm"
        include "../cpc_boss_geo.inc"
        include "../core/flow.asm"
        include "../core/game.asm"
        include "../core/boss.asm"
        include "../cpc_text.inc"
        include "../cpc_music.inc"
code_end:
        assert code_end <= 3E00h

; ---------------------------------------------------------------- banco 4 (4000h-7FFFh, siempre a la vista)
        org 4000h
bank4_start:
        include "../cpc_data.inc"
bank4_data_end:
        align 256
RAM_ORG     equ $
        include "../ram.inc"
        include "cpc_ram.inc"
        assert cpc_ram_end <= WORK
