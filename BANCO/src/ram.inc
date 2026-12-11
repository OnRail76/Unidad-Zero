; ---------------------------------------------------------------- RAM (C000h-F37Fh)
        org RAM_ORG
ram_start:
nt_buf:         ds PF_BYTES     ; fondo del área de juego
frame_buf:      ds PF_BYTES     ; fondo + jefe + disparos + mensajes (lo que se vuelca)
        if 1-ZX
sat_buf:        ds 128
        endif
boss_map:       ds 216
enemies:        ds ENEMY_N*ENEMY_SZ
bullets:        ds BUL_N*BUL_SZ
shots:          ds SHOT_N*SHOT_SZ
expls:          ds EXPL_N*EXPL_SZ
spawners:       ds SPAWN_N*SPAWN_SZ

frame_cnt:      ds 2
hz60:           ds 1
skip_cnt:       ds 1
late_frames:    ds 2
seed:           ds 2
game_state:     ds 1
state_timer:    ds 2
phase:          ds 1            ; 1-5
difficulty:     ds 1            ; 0 normal, 1 experto
lives:          ds 1
weapon:         ds 1            ; 1-3
shield:         ds 1
score:          ds 3            ; BCD, puntos/10
hiscore:        ds 3
next_extra:     ds 1            ; 0 -> 20000, 1 -> 60000, 2 -> ninguna
hud_dirty:      ds 1
joy:            ds 1
joy_prev:       ds 1
joy_new:        ds 1
paused:         ds 1

px:             ds 2            ; 8.8 (byte bajo fracción, alto píxel)
py:             ds 2
pdir:           ds 1            ; 1 derecha, FFh izquierda
pfire_cd:       ds 1
pinv:           ds 1            ; cuadros de invulnerabilidad
pdead:          ds 1            ; cuadros de explosión del jugador
panim:          ds 1

scroll_col:     ds 2            ; columna del mundo en el borde izquierdo
scroll_cnt:     ds 1
scroll_on:      ds 1
ph_pat:         ds 2
ph_col:         ds 2
ph_cols:        ds 2
ph_map:         ds 2
ph_waves:       ds 2
ph_len:         ds 2
wave_ptr:       ds 2
gey_timer:      ds 1
gey_state:      ds 1            ; 0 apagado, 1 aviso, 2 activo
gey_shown:      ds 1

cap_act:        ds 1
cap_x:          ds 1
cap_xf:         ds 1
cap_y:          ds 1
cap_type:       ds 1            ; 0 P, 1 S, 2 R
cap_seq:        ds 1

msg_ptr:        ds 2
msg_row:        ds 1
msg_col:        ds 1
msg_timer:      ds 1
msg2_ptr:       ds 2
msg2_row:       ds 1
msg2_col:       ds 1

boss_state:     ds 1
boss_kind:      ds 1            ; 1-4 Centinela Mk, 5 Titanio
boss_col:       ds 1            ; columna de pantalla del borde izquierdo
boss_row:       ds 1
boss_w:         ds 1
boss_h:         ds 1
boss_timer:     ds 2
boss_hp:        ds 1
boss_hpmax:     ds 1
gates_gone:     ds 1
gates_n:        ds 1
gate_hp:        ds 4
core_open:      ds 1
core_t:         ds 1
lance_t:        ds 1
extra_t:        ds 1
move_t:         ds 1
warn:           ds 1
boss_flash:     ds 1
tit_jaw:        ds 1
tit_jaw_t:      ds 1
tit_fire_t:     ds 1
tit_flame:      ds 1
tit_flame_t:    ds 1
em_hp:          ds 2
em_t:           ds 1
mk_tab_ptr:     ds 2

        if 1-ZX
mzcol:          ds 5            ; colores de las zonas del jefe (MSX)
mz_sig:         ds 1
mz_hp:          ds 1
mz_flash:       ds 1
pc_arena:       ds 1
mus_ptr:        ds 2            ; reproductor de la BSO (ver tools/uz_bso.py)
mus_start:      ds 2
mus_ret:        ds 2
mus_cnt:        ds 1
mus_wait:       ds 1
mus_loop:       ds 1
mus_sh:         ds 5            ; R4, R5, R6, R7 y volumen de C que pide la música
        endif
sfx_ptr:        ds 2
sfx_pri:        ds 1
mus_on:         ds 1
livery_tmp:     ds 1
livery:         ds 1
bul_fast:       ds 1
aim_dx:         ds 1
aim_dy:         ds 1
aim_ax:         ds 1
aim_ay:         ds 1
old_x:          ds 1
dash_x:         ds 1
dash_y:         ds 1
spr_n:          ds 1
spr_list:       ds 30*4
gs_tmp:         ds 1
pc_scr:         ds 1
pc_world:       ds 2
tmp16:          ds 2
lance_side:     ds 1
tit_alt:        ds 1
dbg_phase:      ds 1
dbg_inv:        ds 1
dbg_fast:       ds 1
ovl_dst:        ds 2
nt_head:        ds 1
rc_head:        ds 1
rc_tail:        ds 1
full_dirty:     ds 1
blit_full:      ds 1
q_on:           ds 1
cell_qn:        ds 1
cell_q:         ds 24*3
shot_savedn:    ds 1
shot_saved:     ds 6*3
put_off:        ds 2
put_tile:       ds 1
fire_alt:       ds 1
has_missile:    ds 1
mis_act:        ds 1
mis_state:      ds 1
mis_x:          ds 1
mis_y:          ds 1
mis_dir:        ds 1
digit_base:     ds 1
ram_end:
