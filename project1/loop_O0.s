	.build_version macos, 27, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_main                           ; -- Begin function main
	.p2align	2
_main:                                  ; @main
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #64
	stp	x29, x30, [sp, #48]             ; 16-byte Folded Spill
	add	x29, sp, #48
	.cfi_def_cfa w29, 16
	.cfi_offset w30, -8
	.cfi_offset w29, -16
	stur	wzr, [x29, #-4]
	stur	xzr, [x29, #-16]
	bl	_clock
	str	x0, [sp, #24]
	str	xzr, [sp, #16]
	b	LBB0_1
LBB0_1:                                 ; =>This Inner Loop Header: Depth=1
	ldr	x8, [sp, #16]
	mov	x9, #38528                      ; =0x9680
	movk	x9, #152, lsl #16
	subs	x8, x8, x9
	b.ge	LBB0_4
	b	LBB0_2
LBB0_2:                                 ;   in Loop: Header=BB0_1 Depth=1
	ldr	x8, [sp, #16]
	lsl	x8, x8, #1
	add	x9, x8, #1
	ldur	x8, [x29, #-16]
	add	x8, x8, x9
	stur	x8, [x29, #-16]
	b	LBB0_3
LBB0_3:                                 ;   in Loop: Header=BB0_1 Depth=1
	ldr	x8, [sp, #16]
	add	x8, x8, #1
	str	x8, [sp, #16]
	b	LBB0_1
LBB0_4:
	bl	_clock
	str	x0, [sp, #8]
	ldr	x8, [sp, #24]
	adds	x8, x8, #1
	b.eq	LBB0_6
	b	LBB0_5
LBB0_5:
	ldr	x8, [sp, #8]
	adds	x8, x8, #1
	b.ne	LBB0_7
	b	LBB0_6
LBB0_6:
	adrp	x8, ___stderrp@GOTPAGE
	ldr	x8, [x8, ___stderrp@GOTPAGEOFF]
	ldr	x1, [x8]
	adrp	x0, l_.str@PAGE
	add	x0, x0, l_.str@PAGEOFF
	bl	_fputs
	mov	w8, #1                          ; =0x1
	stur	w8, [x29, #-4]
	b	LBB0_8
LBB0_7:
	ldur	x8, [x29, #-16]
	mov	x9, sp
	str	x8, [x9]
	adrp	x0, l_.str.1@PAGE
	add	x0, x0, l_.str.1@PAGEOFF
	bl	_printf
	ldr	x8, [sp, #8]
	ldr	x9, [sp, #24]
	subs	x8, x8, x9
	ucvtf	d0, x8
	mov	x8, #145685290680320            ; =0x848000000000
	movk	x8, #16686, lsl #48
	fmov	d1, x8
	fdiv	d0, d0, d1
	mov	x8, sp
	str	d0, [x8]
	adrp	x0, l_.str.2@PAGE
	add	x0, x0, l_.str.2@PAGEOFF
	bl	_printf
	stur	wzr, [x29, #-4]
	b	LBB0_8
LBB0_8:
	ldur	w0, [x29, #-4]
	ldp	x29, x30, [sp, #48]             ; 16-byte Folded Reload
	add	sp, sp, #64
	ret
	.cfi_endproc
                                        ; -- End function
	.section	__TEXT,__cstring,cstring_literals
l_.str:                                 ; @.str
	.asciz	"CPU time unavailable\n"

l_.str.1:                               ; @.str.1
	.asciz	"sum = %lld\n"

l_.str.2:                               ; @.str.2
	.asciz	"loop CPU time = %.6f s\n"

.subsections_via_symbols
