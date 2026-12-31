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
    addiu at, s0, -32
    sltiu v0, at, 95
    beqz v0, counted
    addiu v0, zero, 30   ; fullwidth at-sign (also delay slot)
    lui v0, hi(widths)
    addu at, v0, at
    lbu v0, lo(widths)(at)
    addiu v0, v0, -5     ; raw glyph advance (strip the +5 baked into widths.bin)
counted:
    lui at, 1
    addu v1, v1, at      ; high 16 bits: character count
    addu v1, v1, v0      ; low 16 bits: sum of raw glyph widths
    j 0x484798
    sw v1, 0x840(a0)
center_tail:
    mtc1 v0, f0
    cvt.s.w f0, f0
    lui at, 0x3f00       ; 0.5f
    mtc1 at, f2
    mul.s f0, f0, f2
    mul.s f0, f0, f1     ; cnt * spacing * 0.5
    add.s f3, f3, f0     ; half total rendered line width
    lui at, 0x4381       ; 258.0f (256 + ~half trailing char spacing so ink centres to <=2 px)
    mtc1 at, f0
    jr v1
    sub.s f0, f0, f3
.endarea

; Accumulate proportional units and glyph count for each line instead of the cell count.
.org 0x4848d0
    j measure
    nop

; x = 256 - (raw_width * scaled_cell / 64 + char_count * spacing / 2). Exact at any scale.
.macro center, address, reg, ret_pc
    .org address
    andi v0, v1, 0xffff
    mtc1 v0, f0
    lwc1 f2, -0x6754(gp)
    cvt.s.w f3, f0
    lui v0, 0x3c80
    mtc1 v0, f1
    mul.s f2, f2, f1
    mul.s f3, f3, f2
    srl v0, v1, 16
    lwc1 f1, 0x1c(reg)
    lui v1, (ret_pc >> 16)
    j center_tail
    ori v1, v1, (ret_pc & 0xffff)
.endmacro
center 0x4839a4, s4, 0x4839d8
center 0x483bc0, s4, 0x483bf4

; Minigame tally, move the number and its unit together. Keep the 9-unit gap.
; The two item rows are constructed in a loop, then total and target separately.
.org 0x4c3bb0
    lui v0, 0x43c0  ; right edge 416 -> 384
.org 0x4c3d20
    lui v0, 0x43c0
.org 0x4c3ddc
    lui v1, 0x43c0
.org 0x4c3be8
    lui v0, 0x43c4  ; unit origin 425 -> 393 (ori 0x8000 follows)
.org 0x4c3cd8
    lui v0, 0x43c4
.org 0x4c3d90
    lui v0, 0x43c4
.close
