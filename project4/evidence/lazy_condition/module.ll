; SysY2022 LLVM IR

@g.calls = internal global i32 0, align 4

declare void @putint(i32)
declare void @putch(i32)

define i32 @sysy.mark(i32 %arg0, i32 %arg1) {
entry:
  %v1 = alloca i32, align 4
  %v2 = alloca i32, align 4
  store i32 %arg0, ptr %v1, align 4
  store i32 %arg1, ptr %v2, align 4
  %t1 = load i32, ptr @g.calls, align 4
  %t2 = mul i32 %t1, 10
  %t3 = load i32, ptr %v1, align 4
  %t4 = add i32 %t2, %t3
  store i32 %t4, ptr @g.calls, align 4
  %t5 = load i32, ptr %v2, align 4
  ret i32 %t5
}

define i32 @main() {
entry:
  %t1 = call i32 @sysy.mark(i32 1, i32 0)
  %t2 = icmp ne i32 %t1, 0
  br i1 %t2, label %and.rhs.5, label %or.rhs.4
and.rhs.5:
  %t3 = call i32 @sysy.mark(i32 2, i32 1)
  %t4 = icmp ne i32 %t3, 0
  br i1 %t4, label %if.then.1, label %or.rhs.4
or.rhs.4:
  %t5 = call i32 @sysy.mark(i32 3, i32 1)
  %t6 = icmp ne i32 %t5, 0
  br i1 %t6, label %and.rhs.6, label %if.else.3
and.rhs.6:
  %t7 = call i32 @sysy.mark(i32 4, i32 0)
  %t8 = icmp ne i32 %t7, 0
  br i1 %t8, label %if.then.1, label %if.else.3
if.then.1:
  %t9 = sub i32 0, 1
  store i32 %t9, ptr @g.calls, align 4
  br label %if.end.2
if.else.3:
  %t10 = call i32 @sysy.mark(i32 5, i32 1)
  %t11 = icmp ne i32 %t10, 0
  br i1 %t11, label %if.else.9, label %if.then.7
if.then.7:
  %t12 = sub i32 0, 2
  store i32 %t12, ptr @g.calls, align 4
  br label %if.end.8
if.else.9:
  %t13 = load i32, ptr @g.calls, align 4
  call void @putint(i32 %t13)
  br label %if.end.8
if.end.8:
  br label %if.end.2
if.end.2:
  call void @putch(i32 10)
  ret i32 0
}
