; SysY2022 LLVM IR

declare void @putfloat(float)
declare void @putch(i32)
declare void @putint(i32)

define i32 @main() {
entry:
  %v0 = alloca float, align 4
  %v1 = alloca i32, align 4
  %t1 = sitofp i32 3 to float
  store float %t1, ptr %v0, align 4
  %t2 = fptosi float 0x3FFC000000000000 to i32
  store i32 %t2, ptr %v1, align 4
  %t3 = load float, ptr %v0, align 4
  %t4 = sitofp i32 2 to float
  %t5 = fadd float %t3, %t4
  call void @putfloat(float %t5)
  call void @putch(i32 32)
  %t6 = load i32, ptr %v1, align 4
  call void @putint(i32 %t6)
  call void @putch(i32 10)
  ret i32 0
}
