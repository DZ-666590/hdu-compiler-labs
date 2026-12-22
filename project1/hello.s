	.build_version macos, 27, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_add                            ; -- Begin function add
	.p2align	2
_add:                                   ; @add
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	str	w1, [sp, #8]
	ldr	w8, [sp, #12]
	ldr	w9, [sp, #8]
	add	w0, w8, w9
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
	.globl	_main                           ; -- Begin function main
	.p2align	2
_main:                                  ; @main
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #80
	stp	x29, x30, [sp, #64]             ; 16-byte Folded Spill
	add	x29, sp, #64
	.cfi_def_cfa w29, 16
	.cfi_offset w30, -8
	.cfi_offset w29, -16
	mov	w8, #0                          ; =0x0
	stur	w8, [x29, #-16]                 ; 4-byte Folded Spill
	stur	wzr, [x29, #-4]
	mov	w8, #2                          ; =0x2
	stur	w8, [x29, #-8]
	mov	w8, #3                          ; =0x3
	stur	w8, [x29, #-12]
	ldur	w8, [x29, #-8]
                                        ; kill: def $x8 killed $w8
	str	x8, [sp, #32]                   ; 8-byte Folded Spill
	ldur	w8, [x29, #-12]
                                        ; kill: def $x8 killed $w8
	stur	x8, [x29, #-24]                 ; 8-byte Folded Spill
	ldur	w0, [x29, #-8]
	ldur	w1, [x29, #-12]
	bl	_add
	ldr	x10, [sp, #32]                  ; 8-byte Folded Reload
	ldur	x8, [x29, #-24]                 ; 8-byte Folded Reload
	mov	x9, sp
	adrp	x11, l_.str.1@PAGE
	add	x11, x11, l_.str.1@PAGEOFF
	str	x11, [x9]
	str	x10, [x9, #8]
	str	x8, [x9, #16]
                                        ; implicit-def: $x8
	mov	x8, x0
	str	x8, [x9, #24]
	adrp	x0, l_.str@PAGE
	add	x0, x0, l_.str@PAGEOFF
	bl	_printf
	ldur	w0, [x29, #-16]                 ; 4-byte Folded Reload
	ldp	x29, x30, [sp, #64]             ; 16-byte Folded Reload
	add	sp, sp, #80
	ret
	.cfi_endproc
                                        ; -- End function
	.section	__TEXT,__cstring,cstring_literals
l_.str:                                 ; @.str
	.asciz	"%s %d + %d = %d\n"

l_.str.1:                               ; @.str.1
	.asciz	"Hello, Compiler!"

.subsections_via_symbols
