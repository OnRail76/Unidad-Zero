* = $2000
    jmp init
    jmp play
    jmp stop
init:
    cmp #10
    bcc valid
    lda #0
valid:
    tax
    lda tracklo,x
    sta startlo
    lda trackhi,x
    sta starthi
    jsr rewind
    lda #0
    sta wait
    sta done
    ldx #24
clear:
    sta $d400,x
    dex
    bpl clear
    lda #15
    sta $d418
    rts
play:
    lda done
    bne ret
    lda wait
    beq next
    dec wait
    rts
next:
    jsr fetch
    cmp #$ff
    beq loop
    cmp #$fe
    beq stop
    cmp #$80
    bcs delay
    tay
    beq ret
writes:
    jsr fetch
    tax
    jsr fetch
    sta $d400,x
    dey
    bne writes
ret:
    rts
delay:
    and #$7f
    sta wait
    rts
loop:
    jsr rewind
    jmp next
stop:
    lda #0
    sta $d404
    sta $d40b
    sta $d412
    sta $d418
    lda #1
    sta done
    rts
rewind:
    lda startlo
    sta fetch+1
    lda starthi
    sta fetch+2
    rts
fetch:
    lda $ffff
    inc fetch+1
    bne fetched
    inc fetch+2
fetched:
    rts
startlo:
    .byte $00
starthi:
    .byte $00
wait:
    .byte $00
done:
    .byte $00
tracklo:
    .byte <song0,<song1,<song2,<song3,<song4,<song5,<song6,<song7,<song8,<song9
trackhi:
    .byte >song0,>song1,>song2,>song3,>song4,>song5,>song6,>song7,>song8,>song9
song0:
    .binary "track_00.bin"
song1:
    .binary "track_01.bin"
song2:
    .binary "track_02.bin"
song3:
    .binary "track_03.bin"
song4:
    .binary "track_04.bin"
song5:
    .binary "track_05.bin"
song6:
    .binary "track_06.bin"
song7:
    .binary "track_07.bin"
song8:
    .binary "track_08.bin"
song9:
    .binary "track_09.bin"
