@ Variable-width text. Linked at the start of the extra autoload block (tools/hooks.py), called from the patch
@ sites listed there. Notes: docs/re/text-engine.md.
@
@ A "unit" is what the engine draws as one glyph record: a halfword whose low byte comes first in the string.
@ Double-byte character = one unit. Two ASCII letters = one unit (the SDK draws both). A lone ASCII letter = its
@ byte with a zero high byte.

@ width of the message character just stored: r5 = its 12-byte entry (code at +4, frames to wait at +6). Replaces
@ "font cell width". ASCII also waits half as long: English has about twice the letters.
char_width:
    push {r1, r2, r3, lr}
    ldrh r0, [r5, #4]
    cmp r0, #0x80
    ldrblo r1, [r5, #6]
    addlo r1, r1, #1
    lsrlo r1, r1, #1
    strblo r1, [r5, #6]
    mov r1, #0
    bl unit_width
    pop {r1, r2, r3, pc}

@ r0 = unit, r1 = font index -> r0 = pixels
unit_width:
    push {r4, lr}
    sub sp, sp, #8
    str r0, [sp]
    ldr r2, lit_fonts
    mov r3, #12
    mla r0, r1, r3, r2
    mov r1, #0
    mov r2, sp
    mov r3, #0
    ldr r12, lit_string_width
    blx r12
    add sp, sp, #8
    pop {r4, pc}

@ r0 = string -> r1 = next unit (0 at the end), r0 = the string after it
next_unit:
    ldrb r1, [r0]
    cmp r1, #0
    bxeq lr
    ldrb r2, [r0, #1]
    cmp r1, #0x80
    blo unit_ascii
    cmp r1, #0xa0
    blo unit_double
    cmp r1, #0xe0
    bhs unit_double
unit_single:
    add r0, r0, #1
    bx lr
unit_ascii:
    cmp r2, #0
    beq unit_single
    cmp r2, #0x80
    bhs unit_single
unit_double:
    orr r1, r1, r2, lsl #8
    add r0, r0, #2
    bx lr

@ string width: r0 = string (at most 64 bytes are read, as in the original), r2 = font index -> r0 = pixels
string_width:
    push {r4, r5, r6, r7, lr}
    mov r4, r0
    and r5, r2, #0xff
    mov r6, #0
    add r7, r0, #0x40
width_loop:
    cmp r4, r7
    bhs width_done
    mov r0, r4
    bl next_unit
    cmp r1, #0
    beq width_done
    mov r4, r0
    mov r0, r1
    mov r1, r5
    bl unit_width
    add r6, r6, r0
    b width_loop
width_done:
    mov r0, r6
    pop {r4, r5, r6, r7, pc}

@ stands in for strlen where the game takes 6 px a byte to centre or size a string:
@ r0 = string -> r0 = its width in units of 6 px, rounded up
six_pixels:
    push {r4, lr}
    mov r2, #1
    bl string_width
    add r0, r0, #5
    mov r1, #0x2a00
    add r1, r1, #0xab
    mul r2, r0, r1
    lsr r0, r2, #16
    pop {r4, pc}

@ draw one queued string: r0 = text object, r1 = record (s16 x, y, z; u8 font; s8 colour; char *text; 3 flag bytes)
draw_string:
    push {r4, r5, r6, r7, r8, r9, r10, r11, lr}
    sub sp, sp, #0x14
    mov r10, r0
    mov r9, r1
    ldrsh r8, [r9]
    ldrsh r5, [r9, #2]
    ldr r7, [r9, #8]
    add r6, r7, #0x40
    cmp r8, #0x140
    cmple r5, #0xee
    bgt draw_done
    cmn r5, #0x40
    blt draw_done
draw_loop:
    cmp r7, r6
    bhs draw_done
    mov r0, r7
    bl next_unit
    movs r4, r1
    beq draw_done
    mov r7, r0
    strh r8, [sp]
    strh r5, [sp, #2]
    ldrsh r0, [r9, #4]
    strh r0, [sp, #4]
    strh r4, [sp, #6]
    ldrsb r0, [r9, #7]
    strb r0, [sp, #0xc]
    ldrb r0, [r9, #6]
    strb r0, [sp, #0xd]
    ldrb r0, [r9, #0xc]
    strb r0, [sp, #0xe]
    ldrb r0, [r9, #0xd]
    strb r0, [sp, #0xf]
    ldrb r0, [r9, #0xe]
    strb r0, [sp, #0x10]
    mov r0, r10
    mov r1, sp
    ldr r12, lit_draw_unit
    blx r12
    mov r0, r4
    ldrb r1, [r9, #6]
    bl unit_width
    add r8, r8, r0
    b draw_loop
draw_done:
    add sp, sp, #0x14
    pop {r4, r5, r6, r7, r8, r9, r10, r11, pc}

@ message preview (save slots): append character r5/r8 (r8 = 0 for a single byte) at r7 + r4
preview_put:
    strb r5, [r7, r4]
    add r4, r4, #1
    cmp r8, #0
    strbne r8, [r7, r4]
    addne r4, r4, #1
    bx lr

@ encyclopedia body (r8 = line, r4 = index of the unit): its second byte in r2, zero after a lone single byte
body_trail:
    ldrb r2, [r8, r1]
    ldrb r12, [r8, r4]
    cmp r12, #0x80
    bxhs lr
    cmp r2, #0x80
    movhs r2, #0
    bx lr

@ the unit's width; the caller then adds 2 to r4, so take off what the unit does not use
body_width:
    push {r1, r2, r3, lr}
    add r0, r8, r4
    bl next_unit
    sub r0, r0, r8
    sub r4, r0, #2
    mov r0, r1
    mov r1, #1
    bl unit_width
    pop {r1, r2, r3, pc}

lit_fonts: .word 0x020f210c
lit_string_width: .word 0x02047cf4
lit_draw_unit: .word 0x02021b04
