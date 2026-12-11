; ---------------------------------------------------------------- constantes
        if 1-ZX
STARS       equ 1
        endif
VDP_D       equ 98h
VDP_C       equ 99h
PSG_SEL     equ 0A0h
PSG_WR      equ 0A1h
PSG_RD      equ 0A2h
PPI_KB      equ 0A9h
PPI_C       equ 0AAh

VRAM_PT     equ 0000h
VRAM_NT     equ 1800h
VRAM_CT     equ 2000h
VRAM_SAT    equ 1B00h
VRAM_SPT    equ 3800h
NT_PF       equ VRAM_NT+3*32      ; fila de pantalla 3 = fila 0 del área de juego
NT_HUD1     equ VRAM_NT+1*32
NT_HUD2     equ VRAM_NT+22*32

PF_Y        equ 24                ; píxel de pantalla de la fila 0 del área de juego
ROWS        equ 18
PF_BYTES    equ 576               ; 18 x 32

ENEMY_N     equ 5
ENEMY_SZ    equ 16
BUL_N       equ 6
BUL_SZ      equ 10
SHOT_N      equ 3
SHOT_SZ     equ 8
EXPL_N      equ 4
EXPL_SZ     equ 4
SPAWN_N     equ 2
SPAWN_SZ    equ 8

SCROLL_N    equ 8                 ; cuadros por paso de scroll (8 px)

; campos de enemigo
E_TYPE      equ 0     ; FFh libre; 0-6 familia
E_STATE     equ 1
E_X         equ 2
E_XF        equ 3
E_Y         equ 4
E_YF        equ 5
E_VXL       equ 6
E_VXH       equ 7
E_VYL       equ 8
E_VYH       equ 9
E_HP        equ 10
E_TIMER     equ 11
E_ANIM      equ 12
E_FLAGS     equ 13    ; bit0 portador de cápsula, bit1 anclado al suelo, bit7 destello
E_P1        equ 14
E_P2        equ 15

FAM_BAT     equ 0
FAM_WASP    equ 1
FAM_WOLF    equ 2
FAM_SCORP   equ 3
FAM_SERP    equ 4
FAM_LION    equ 5
FAM_FLOWER  equ 6

; campos de bala enemiga
B_ACT       equ 0
B_X         equ 1
B_XF        equ 2
B_Y         equ 3
B_YF        equ 4
B_VXL       equ 5
B_VXH       equ 6
B_VYL       equ 7
B_VYH       equ 8

; campos de ráfaga del jugador
S_ACT       equ 0
S_COL       equ 1
S_DIR       equ 2
S_LVL       equ 3
S_R1        equ 4
S_O1        equ 5
S_R2        equ 6
S_O2        equ 7

; estados del juego
GS_TITLE    equ 0
GS_PLAY     equ 1
GS_DEAD     equ 2
GS_CLEAR    equ 3
GS_OVER     equ 4
GS_VICTORY  equ 5

; jefe
BS_NONE     equ 0
BS_WARN     equ 1
BS_ENTER    equ 2
BS_FIGHT    equ 3
BS_DYING    equ 4
BS_DONE     equ 5

; bits de entrada
IN_UP       equ 0
IN_DOWN     equ 1
IN_LEFT     equ 2
IN_RIGHT    equ 3
IN_FIRE     equ 4
IN_FIRE2    equ 5
IN_ESC      equ 6
