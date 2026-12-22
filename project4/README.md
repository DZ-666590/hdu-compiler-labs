# 项目四 · SysY2022 编译器综合实验

工程实现 4.1–4.4，附 4.5 共同分析。前端采用 Python 标准库，生成可由 Clang 解析及编译的 LLVM IR。4.5 的选做自写后端与优化实现未选做。

## 构建与执行

在仓库根目录执行 `make lab4`，或进入 `project4/` 后执行下列命令。

使用 Python 3.9+、Make 和支持 LLVM opaque pointer 的 Clang 15+。已在 Apple Silicon macOS、Python 3.9.6、Apple Clang 21.0.0 实测。Python 模块直接运行。

```bash
make
make check
make reference
make learn45
```

`make check` 分阶段验证 Token、AST、诊断、LLVM IR 的结构和本机执行结果。在 `build/verify/` 生成完整阶段产物与记录。可设置 `PYTHON`、`CLANG`、`CC`。其中 `CLANG` 编译 LLVM IR 和课程运行库，`CC` 独立编译 C 参考程序，均应使用本机目标。教师配套的 `make reference` 和 `make learn45` 直接验证课程参考源码。

## 从一个样例走完整流程

在本项目根目录运行以下命令。取样例路径也可换成其他 UTF-8 的 `.sy` 文件。

```bash
src=course/testbench/testcases/student/factorial.sy
mkdir -p build/demo
python3 -B sysyc.py "$src" --emit tokens -o build/demo/factorial.tokens.json
python3 -B sysyc.py "$src" --emit ast -o build/demo/factorial.ast.json
python3 -B sysyc.py "$src" --emit check -o build/demo/factorial.symbols.json
python3 -B sysyc.py "$src" --emit llvm -o build/demo/factorial.ll
clang -Wno-override-module -x ir -O0 -c build/demo/factorial.ll -o build/demo/factorial.o
clang build/demo/factorial.o course/sylib-mini.c -o build/demo/factorial
build/demo/factorial < course/testbench/testcases/student/factorial.in
```

预期 stdout 是 `120\n`，退出状态是 0。默认阶段为 `llvm`。省略 `-o` 时输出到 stdout。源码诊断写到 stderr，退出状态为 1。调用或文件错误退出 2。指定输出文件时先完整编译，再原子替换。编译失败时不会创建新的 IR，若路径已有上次产物，需通过本次退出码判断其有效性。

## 实现和证据

| 位置 | 用途 |
| --- | --- |
| `sysy/lexer.py` | 正则规则、最长匹配、Token、行列号 |
| `sysy/parser.py`、`docs/语法规则.ebnf` | 递归下降、运算优先级、AST、EBNF |
| `sysy/semantic.py`、`sysy/numbers.py` | 作用域、类型、常量折叠用于必需常量表达式、数组初始化、A/B/1–13 中的语义诊断 |
| `sysy/llvm.py` | SSA 临时值、基本块、分支、数组布局与 GEP、函数和运行时 ABI |
| `course/` | 教师参考运行库、公开样例与 4.5 原始材料 |
| `testbench/` | 阶段断言、8 个自编样例、19 个从任务书附录转录的教学样例和 ABI 验证夹具 |
| `docs/`、`evidence/` | 规范覆盖、项目计划、4.5 共同分析和已保存的测试证据 |

## 规范细节与验证范围

- 完整编译要求唯一的无参 `int main()`。变量、全局对象和函数按源码顺序可见，函数在检查自身函数体之前登记以支持递归。同层变量重名及全局标识符冲突会报错。内层块可遮蔽外层变量，函数调用通过已登记的函数签名查找。
- 普通 `Exp` 与 `Cond` 用不同的运算符表。括号内按 V1 的 `PrimaryExp -> '(' Exp ')'` 限制为算术层级。赋值、标量初始化和返回支持数值转换。普通调用按 V1 检查实参与形参类型精确匹配。数组参数匹配元素类型、秩和首维之后的长度，可传兼容子数组。
- 初始化列表允许省略元素，缺失位置补零。全局无初始化对象也补零。未初始化局部、执行到非 void 函数末尾、有符号除零或数组下标在运行时越界属于程序需避免的行为，项目不做通用运行时检查。对编译期必需常量求值时，检查可判定的非法索引、非法除法及转换范围。
- 整数以 int32 生成。非十进制整数可写 32 位位模式，十进制字面量范围至 2147483647，另支持字面写法 `-2147483648`。LLVM 的整数加减乘不附加 `nsw`，按 32 位生成。float 字面量按 IEEE 754 binary32 最近偶数舍入，运算使用无 fast-math 标记的 LLVM 浮点指令。
- 常规回归链接教师的 10 接口简化库。特殊接口的 IR 保留 `putf(ptr, ...)`，对数值变参应用 ABI 提升，并将计时调用改写为 `_sysy_starttime(i32 行号)` 和 `_sysy_stoptime(i32 行号)`。测试夹具验证本机变参、格式字符串和行号传递。正式库的链接、计时输出和目标 ABI 仍待验证，使用课程指定的同目标 `libsysy.a` 时需以发放版本为准。
- `make check` 本次通过 142 条断言/运行记录，包括 42 次由生成 IR 得到的程序运行、37 次独立 C 对照。4.5 使用人工跟踪和 4 组 C 参考结果，RV64 汇编的汇编和目标运行待验证。

规范来源：[SysY2022 V1 语言定义副本](https://bdgit.educoder.net/prxpafhei/SysyCompiler_Arm/raw/branch/main/doc/sysy-2022-spec.pdf)、[SysY2022 V1 运行时库文档副本](https://bdgit.educoder.net/prxpafhei/SysyCompiler_Arm/raw/branch/main/doc/sysy-2022-runtime.pdf)。原材料及案例署名见课程配套说明和实验报告。

答辩演示见 [项目四 · SysY2022 编译器综合实验答辩](page://page_90ebc9eb88988191bff2c818ab6ee514)。全 9 页用于综合演示，前 6 页可用于 4.1 规范汇报。查看器可导出 PowerPoint。
