; ---------------------------------------------------------------- RAM de la capa CPC 6128
; Lo de cada pantalla (se copia aquí al dibujar en ella y se guarda después)
buf_work:
page_h:         ds 1            ; página de la pantalla (C0h o 80h)
sbase:          ds 2            ; desplazamiento del CRTC en bytes (0-2046)
d_head:         ds 1            ; cabeza del anillo pintada
r_valid:        ds 1
d_scroll:       ds 1
bf_fbv:         ds 1            ; versión de frame_buf pintada (sin scroll)
bf_geyv:        ds 1            ; versión de los géiseres pintada
rn_old:         ds 1
rects_old:      ds RECT_MAX*4   ; cajas de sprites pintadas
ovl_cur:        ds OVL_MAX*3+1  ; textos y disparos pintados
hud_old1:       ds 32
hud_old22:      ds 32
buf_work_end:
BW_PAGE     equ page_h-buf_work
BW_VALID    equ r_valid-buf_work
buf0:           ds buf_work_end-buf_work
buf1:           ds buf_work_end-buf_work
bb:             ds 1            ; pantalla en la que se dibuja (0 = C000h, 1 = 8000h)
fcount:         ds 1
flip_f:         ds 1
fb_ver:         ds 1
gey_ver:        ds 1
fbs_ptr:        ds 2
k_n:            ds 1
k_c:            ds 1
sk_b:           ds 1
sm_n:           ds 1
sm_lb:          ds 1
st_r:           ds 1
st_d:           ds 1
vbl:            ds 1
int_n:          ds 1
nticks:         ds 1
cpc_anim:       ds 1
pal_boss:       ds 1
txt_page:       ds 1
gey_gfx:        ds 4
sp_ptr:         ds 2
sp_y:           ds 1
sp_h:           ds 1
sp_nb:          ds 1
sp_bx:          ds 1
sp_skip:        ds 1
sp_nbd:         ds 1
sp_ymin:        ds 1
sp_ymax:        ds 1
ix_tmp:         ds 4
rect_fn:        ds 2
re_row:         ds 1
ovl_old:        ds OVL_MAX*3+1
mp_rc:          ds 1
mp_scr:         ds 2
hud_line:       ds 32
hud_shift:      ds 1
cnt_tk:         ds 14
        align 256
stamp:          ds PF_BYTES
        align 256
tptr_lo:        ds 256
tptr_hi:        ds 256
mask_tbl:       ds 256
txt_id:         ds 256
txt_red:        ds 256
fbs0:           ds PF_BYTES
fbs1:           ds PF_BYTES
        if ORACLE
or_cnt:         ds 2
or_seed:        ds 2
or_in:          ds 1
        endif
cpc_ram_end:
