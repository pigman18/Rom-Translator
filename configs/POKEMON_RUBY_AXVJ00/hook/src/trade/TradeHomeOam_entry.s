.section .text
.thumb
.global TradeHomeOam_Entry

@ Hook at 0x080450DA, right after the screen-local text renderer returns.
@ The 4-byte patch replaces 0x080450DA..0x080450DF:
@   0x080450DA  add  r0, sp, #0x28
@   0x080450DC  strh r4, [r0]
@   0x080450DE  movs r4, #0xC0
@ and the original 0x080450E0 (lsls r4, r4, #7) stays in place.
@ Replay the three replaced instructions, then continue at 0x080450E0.
@ r4 must still hold its pre-hook value when strh runs; the C ABI preserves it.

TradeHomeOam_Entry:
    push {r0, r1, r2, r3, lr}
    sub  sp, #4                 @ 24B total: keep 8-byte alignment for the C call
    bl   TradeHomeOam_Apply
    add  sp, #4
    pop  {r0, r1, r2, r3}
    pop  {r3}                   @ original lr
    mov  lr, r3

    add  r0, sp, #0x28
    strh r4, [r0]
    movs r4, #0xC0
    ldr  r3, =0x080450E1        @ 0x080450E0 | 1 (Thumb)
    bx   r3

    .ltorg

@ Indexed 4bpp assets generated from the pinned normal.bdf.  Keeping these in
@ game.bin avoids PNG palette/index round-trips and exports link-time symbols.
.align 2
.global TradeHomeCancelTiles
TradeHomeCancelTiles:
    .incbin "C:/code/GBA-Rom-Translator/configs/POKEMON_RUBY_AXVJ00/hook/assets/trade_cancel.bin"
.align 2
.global TradeHomePromptTiles
TradeHomePromptTiles:
    .incbin "C:/code/GBA-Rom-Translator/configs/POKEMON_RUBY_AXVJ00/hook/assets/trade_prompt.bin"
.align 2
.global TradeHomeTrainerYukiTiles
TradeHomeTrainerYukiTiles:
    .incbin "C:/code/GBA-Rom-Translator/configs/POKEMON_RUBY_AXVJ00/hook/assets/trade_trainer_yuki.bin"
