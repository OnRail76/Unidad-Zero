; generado por tools/c64make.py: área de juego entera (frame_buf -> pantalla y RAM de color)
        ldx #31
.r0:   lda frame_buf+0,x
        sta PF_SCR+0,x
        beq .z0                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+0,x
.z0:   dex
        bpl .r0
        ldx #31
.r1:   lda frame_buf+32,x
        sta PF_SCR+40,x
        beq .z1                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+40,x
.z1:   dex
        bpl .r1
        ldx #31
.r2:   lda frame_buf+64,x
        sta PF_SCR+80,x
        beq .z2                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+80,x
.z2:   dex
        bpl .r2
        ldx #31
.r3:   lda frame_buf+96,x
        sta PF_SCR+120,x
        beq .z3                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+120,x
.z3:   dex
        bpl .r3
        ldx #31
.r4:   lda frame_buf+128,x
        sta PF_SCR+160,x
        beq .z4                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+160,x
.z4:   dex
        bpl .r4
        ldx #31
.r5:   lda frame_buf+160,x
        sta PF_SCR+200,x
        beq .z5                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+200,x
.z5:   dex
        bpl .r5
        ldx #31
.r6:   lda frame_buf+192,x
        sta PF_SCR+240,x
        beq .z6                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+240,x
.z6:   dex
        bpl .r6
        ldx #31
.r7:   lda frame_buf+224,x
        sta PF_SCR+280,x
        beq .z7                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+280,x
.z7:   dex
        bpl .r7
        ldx #31
.r8:   lda frame_buf+256,x
        sta PF_SCR+320,x
        beq .z8                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+320,x
.z8:   dex
        bpl .r8
        ldx #31
.r9:   lda frame_buf+288,x
        sta PF_SCR+360,x
        beq .z9                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+360,x
.z9:   dex
        bpl .r9
        ldx #31
.r10:   lda frame_buf+320,x
        sta PF_SCR+400,x
        beq .z10                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+400,x
.z10:   dex
        bpl .r10
        ldx #31
.r11:   lda frame_buf+352,x
        sta PF_SCR+440,x
        beq .z11                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+440,x
.z11:   dex
        bpl .r11
        ldx #31
.r12:   lda frame_buf+384,x
        sta PF_SCR+480,x
        beq .z12                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+480,x
.z12:   dex
        bpl .r12
        ldx #31
.r13:   lda frame_buf+416,x
        sta PF_SCR+520,x
        beq .z13                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+520,x
.z13:   dex
        bpl .r13
        ldx #31
.r14:   lda frame_buf+448,x
        sta PF_SCR+560,x
        beq .z14                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+560,x
.z14:   dex
        bpl .r14
        ldx #31
.r15:   lda frame_buf+480,x
        sta PF_SCR+600,x
        beq .z15                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+600,x
.z15:   dex
        bpl .r15
        ldx #31
.r16:   lda frame_buf+512,x
        sta PF_SCR+640,x
        beq .z16                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+640,x
.z16:   dex
        bpl .r16
        ldx #31
.r17:   lda frame_buf+544,x
        sta PF_SCR+680,x
        beq .z17                ; cielo: el color no importa
        tay
        lda tcol,y
        sta PF_COL+680,x
.z17:   dex
        bpl .r17
