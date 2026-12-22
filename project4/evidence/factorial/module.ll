; SysY2022 LLVM IR

declare void @putint(i32)
declare void @putch(i32)

define i32 @sysy.fact(i32 %arg0) {
entry:
  %v0 = alloca i32, align 4
  store i32 %arg0, ptr %v0, align 4
  %t1 = load i32, ptr %v0, align 4
  %t2 = icmp sle i32 %t1, 1
  %t3 = zext i1 %t2 to i32
  %t4 = icmp ne i32 %t3, 0
  br i1 %t4, label %if.then.1, label %if.end.2
if.then.1:
  ret i32 1
if.end.2:
  %t5 = load i32, ptr %v0, align 4
  %t6 = load i32, ptr %v0, align 4
  %t7 = sub i32 %t6, 1
  %t8 = call i32 @sysy.fact(i32 %t7)
  %t9 = mul i32 %t5, %t8
  ret i32 %t9
}

define i32 @main() {
entry:
  %t1 = call i32 @sysy.fact(i32 5)
  call void @putint(i32 %t1)
  call void @putch(i32 10)
  ret i32 0
}
