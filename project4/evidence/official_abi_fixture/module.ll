; SysY2022 LLVM IR

@.str.0 = private unnamed_addr constant [13 x i8] c"\25\64\20\25\63\20\25\66\20\25\25\0A\00", align 1

declare void @_sysy_starttime(i32)
declare void @putf(ptr, ...)
declare void @_sysy_stoptime(i32)

define i32 @main() {
entry:
  call void @_sysy_starttime(i32 2)
  %t1 = fpext float 0x3FF4000000000000 to double
  call void (ptr, ...) @putf(ptr @.str.0, i32 7, i32 65, double %t1)
  call void @_sysy_stoptime(i32 4)
  ret i32 0
}
