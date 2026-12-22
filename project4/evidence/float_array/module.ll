; SysY2022 LLVM IR

declare void @putfloat(float)
declare void @putch(i32)
declare void @llvm.memset.p0.i64(ptr, i8, i64, i1)

define float @sysy.sum(ptr %v0, i32 %arg1) {
entry:
  %v1 = alloca i32, align 4
  %v2 = alloca i32, align 4
  %v3 = alloca i32, align 4
  %v4 = alloca float, align 4
  store i32 %arg1, ptr %v1, align 4
  store i32 0, ptr %v2, align 4
  %t1 = sitofp i32 0 to float
  store float %t1, ptr %v4, align 4
  br label %while.cond.1
while.cond.1:
  %t2 = load i32, ptr %v2, align 4
  %t3 = load i32, ptr %v1, align 4
  %t4 = icmp slt i32 %t2, %t3
  %t5 = zext i1 %t4 to i32
  %t6 = icmp ne i32 %t5, 0
  br i1 %t6, label %while.body.2, label %while.end.3
while.body.2:
  store i32 0, ptr %v3, align 4
  br label %while.cond.4
while.cond.4:
  %t7 = load i32, ptr %v3, align 4
  %t8 = icmp slt i32 %t7, 3
  %t9 = zext i1 %t8 to i32
  %t10 = icmp ne i32 %t9, 0
  br i1 %t10, label %while.body.5, label %while.end.6
while.body.5:
  %t11 = load float, ptr %v4, align 4
  %t12 = load i32, ptr %v2, align 4
  %t13 = sext i32 %t12 to i64
  %t14 = mul i64 %t13, 3
  %t15 = getelementptr float, ptr %v0, i64 %t14
  %t16 = load i32, ptr %v3, align 4
  %t17 = sext i32 %t16 to i64
  %t18 = getelementptr float, ptr %t15, i64 %t17
  %t19 = load float, ptr %t18, align 4
  %t20 = fadd float %t11, %t19
  store float %t20, ptr %v4, align 4
  %t21 = load i32, ptr %v3, align 4
  %t22 = add i32 %t21, 1
  store i32 %t22, ptr %v3, align 4
  br label %while.cond.4
while.end.6:
  %t23 = load i32, ptr %v2, align 4
  %t24 = add i32 %t23, 1
  store i32 %t24, ptr %v2, align 4
  br label %while.cond.1
while.end.3:
  %t25 = load float, ptr %v4, align 4
  ret float %t25
}

define i32 @main() {
entry:
  %v5 = alloca [6 x float], align 4
  %v6 = alloca float, align 4
  call void @llvm.memset.p0.i64(ptr align 4 %v5, i8 0, i64 24, i1 false)
  %t1 = getelementptr float, ptr %v5, i64 0
  store float 0x3FF8000000000000, ptr %t1, align 4
  %t2 = getelementptr float, ptr %v5, i64 3
  store float 0x4004000000000000, ptr %t2, align 4
  %t3 = sitofp i32 3 to float
  %t4 = getelementptr float, ptr %v5, i64 4
  store float %t3, ptr %t4, align 4
  %t5 = call float @sysy.sum(ptr %v5, i32 2)
  store float %t5, ptr %v6, align 4
  %t6 = load float, ptr %v6, align 4
  call void @putfloat(float %t6)
  call void @putch(i32 10)
  ret i32 0
}
