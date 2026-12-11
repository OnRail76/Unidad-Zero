; ---------------------------------------------------------------- RAM propia del Spectrum (tras ram.inc)
; Las tablas de 256 bytes y la sombra van alineadas; lo demás, detrás.
        align 256
kmb_page:       ds 256
pt_page:        ds 256
tgl_page:       ds 256
tgh_page:       ds 256
rowpg:          ds 256          ; tablas por fila del área de juego (RP_x)
vpg:            ds 256          ; tablas por número de par (VP_x)
KMB_H       equ kmb_page/256
PT_H        equ pt_page/256
TGL_H       equ tgl_page/256
ROWPG_H     equ rowpg/256
VPG_H       equ vpg/256
RP_SHL      equ 0               ; sombra: byte bajo de la fila
RP_SHH      equ 32
RP_SCL      equ 64              ; pantalla: byte bajo (columna 0)
RP_SCH      equ 96
RP_CLN      equ 128             ; fila limpia (sin nada dibujado)
RP_ATR      equ 160             ; color de la fila
RP_AL       equ 192             ; atributos: dirección de la fila
RP_AH       equ 224
VP_L        equ 0               ; par v: byte bajo del gráfico ((v&7)*32)
VP_H        equ 64              ; par v: byte alto
VP_ST       equ 128             ; par v: estático
VP_NL       equ 192             ; fila r: nt_buf + r*32
VP_NH       equ 224
nkey:           ds PF_BYTES     ; por celda del anillo: nº de par, 80h estático, FFh lento
; sombra: lo que hay en pantalla en cada celda (mismo byte bajo que frame_buf)
        org frame_buf+(($-frame_buf+255)/256)*256
shadow2:        ds PF_BYTES
SH2_OFS     equ shadow2-frame_buf
NK_OFS      equ nkey/256-nt_buf/256
        align 256
pairbuf:        ds 62*32        ; pares desplazados: 4 x 8 bytes (los de la fase y los que aparezcan)
PAIRBUF_H   equ pairbuf/256
COLSTRIDE   equ 1+ROWS*4
colrows:        ds 32*COLSTRIDE
zx_vars:
vbl:            ds 1
fine:           ds 1            ; desplazamiento fino en píxeles (0, 2, 4, 6)
sh8:            ds 1            ; fine*4: desplazamiento dentro de un par
last_fine:      ds 1
zx_head:        ds 1
attr_on:        ds 1
zx_anim:        ds 1
row_or:         ds 1
cur_sh:         ds 1
cur_sl:         ds 1
cur_attr:       ds 2
cur_rattr:      ds 1
cur_t:          ds 1
cur_col:        ds 1
cur_r:          ds 1
cur_p:          ds 1
cur_v:          ds 1
ss_a:           ds 2
ss_b:           ds 2
old_n:          ds 1
new_n:          ds 1
rr_r4:          ds 1
rr_shl:         ds 1
rr_shh:         ds 1
stamp:          ds 1
rr_t:           ds 2
op_left:        ds 1
degrade:        ds 1
rmode:          ds 1
nticks:         ds 1
ms_head:        ds 1
rb_new:         ds 4
rb_old:         ds 4
sk_c0:          ds 1
sk_cn:          ds 1
sk_r0:          ds 1
sk_rn:          ds 1
pairs_n:        ds 1
dyn_n:          ds 1
dyn_keys:       ds 2*62
ovl_cn:         ds 1
fb_lo:          ds 1
mp_n:           ds 1
ss_n:           ds 1
last_scroll:    ds 1
colptr:         ds 64
zph_attr:       ds 2
zph_ktab:       ds 2
zph_pairs:      ds 2
boss_gfx:       ds 2
boss_zones:     ds 2
zcol:           ds 5
zsig:           ds 1
zrepaint:       ds 1
last_hp:        ds 1
flash_t:        ds 1
zp_n:           ds 1
arena_on:       ds 1
ma_c0:          ds 1
ma_n:           ds 1
rc_lo:          ds 1
rc_hi:          ds 1
nk_p:           ds 1
nk_pn:          ds 1
nk_last:        ds 1
nk_list:        ds 2
nk_wp:          ds 2
nk_cur:         ds 2
pb_filter:      ds 1
pb_key:         ds 1
pb_a:           ds 1
pb_b:           ds 1
pb_f:           ds 1
pg_a:           ds 2
pg_b:           ds 2
spr_x:          ds 1
spr_y:          ds 1
spr_w:          ds 1
spr_h:          ds 1
spr_nbf:        ds 1
spr_nb:         ds 1
spr_col:        ds 1
spr_y0:         ds 1
spr_y1:         ds 1
spr_skip:       ds 1
spr_str:        ds 2
spr_xl:         ds 1
spr_xe:         ds 1
spr_xr:         ds 1
spr_ymin:       ds 1
spr_ymax:       ds 1
rr_c0:          ds 1
rr_end:         ds 1
rr_r:           ds 1
rr_r1:          ds 1
rr_sh:          ds 1
rr_sl:          ds 1
rr_nl:          ds 1
rr_nh:          ds 1
s_on:           ds 1
s_ptr:          ds 2
s_pri:          ds 1
s_id:           ds 1
s_age:          ds 1
p_on:           ds 1
p_ptr:          ds 2
p_pri:          ds 1
p_t:            ds 1
beep_lvl:       ds 1
pn_n:           ds 2
pn_k:           ds 1
kemp_ok:        ds 1
fbus_ok:        ds 1
zx_ram_end:
        assert zx_ram_end <= 0FD00h

; ---------------------------------------------------------------- RAM alta (detrás de la tabla de IM 2)
        org 0FF01h
top_ram:
ovl_cur:        ds 4*OVL_MAX
new_list:       ds 4*DIRTY_MAX
top_ram_end:
        assert top_ram_end <= 10000h

; ---------------------------------------------------------------- RAM baja (5B00h-5DFFh: búfer de impresora,
; variables y programa BASIC; libres una vez arrancado el juego)
        org 5B00h
low_ram:
phgfx:          ds 64*8         ; gráficos de la fase (se modifican: géiseres)
        org 5D00h
fresh:          ds ROWS*4       ; celdas repuestas en este cuadro (bits)
old_list:       ds 4*DIRTY_MAX
low_ram_end:
        assert low_ram_end <= 5E00h
