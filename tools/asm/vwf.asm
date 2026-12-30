; Run from work/marker, with the staged game ELF and 95 advances in widths.bin.
.ps2
.open "tree/SLPS_204.17", 0x3fff80

; ASCII always uses the proportional font. Keep the high half of the original
; halfwidth -> fullwidth table for kana. Reuse the ASCII half for widths and code.
.org 0x484864
    slti v1, s0, 0x80
.org 0x5c3c80
.area 0xc0, 0
widths:
    .incbin "widths.bin"
.align 4
measure:
    addiu v0, s0, -32
    sltiu at, v0, 95
    beqz at, double_byte
    lui at, hi(widths)
    addu at, at, v0
    lbu v0, lo(widths)(at)
    b counted
    nop
double_byte:
    addiu v0, zero, 30   ; fullwidth at-sign
counted:
    addu v1, v1, v0
    j 0x484798
    sw v1, 0x840(a0)
.endarea

; Accumulate proportional units for each line instead of the glyph count.
.org 0x4848d0
    j measure
    nop

; x = 256 - width * scaled cell / 64. Keep the original EE accumulator operations.
.macro center, address
    .org address
    mtc1 v1, f0
    lwc1 f2, -0x6754(gp)
    cvt.s.w f3, f0
    lui v0, 0x3c80
    mtc1 v0, f1
    mul.s f2, f2, f1
.endmacro
center 0x4839a4
center 0x483bc0

; Minigame tally, move the number and its unit together. Keep the 9-unit gap.
; The two item rows are constructed in a loop, then total and target separately.
.org 0x4c3bb0
    lui v0, 0x43a5  ; right edge 416 -> 330
.org 0x4c3d20
    lui v0, 0x43a5
.org 0x4c3ddc
    lui v1, 0x43a5
.org 0x4c3be8
    lui v0, 0x43a9  ; unit origin 425 -> 339 (ori 0x8000 follows)
.org 0x4c3cd8
    lui v0, 0x43a9
.org 0x4c3d90
    lui v0, 0x43a9
.close
