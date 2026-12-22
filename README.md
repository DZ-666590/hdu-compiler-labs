# 杭电编译原理课程实践

| 实验 | 主要内容 | 材料 |
| --- | --- | --- |
| [一 · 预备实验](project1/) | C 编译、链接、调试、优化与 Flex | [实验报告](project1/项目1-预备实验报告.md) |
| [二 · 词法分析器](project2/) | Thompson 构造、子集构造、DFA 最小化与状态图 | [运行说明](project2/README.md) |
| [三 · 语法分析器](project3/) | 文法变换、FIRST / FOLLOW 集合与 LL(1) 分析 | [运行说明](project3/README.md) |
| [四 · SysY2022 编译器](project4/) | 词法、AST、语义检查、LLVM IR 和 RV64 共同分析 | [运行说明](project4/README.md) |

## 克隆和运行

在 macOS、Ubuntu 24.04 或 Windows 的 WSL2 Ubuntu 终端使用 Git、GNU Make、C11 编译器、Flex、Python 3.9+ 和支持 LLVM 不透明指针的 Clang（建议 15+）。Python 只使用标准库。

### Ubuntu 24.04 / WSL2

```sh
sudo apt update
sudo apt install -y git build-essential flex python3 clang
```

### macOS

通过 `xcode-select --install` 安装命令行开发工具。已有工具时可直接继续。若系统 Python 低于 3.9，可通过 Homebrew 安装 `brew install python`。若系统 Clang 无法通过 IR 探测，可安装 `brew install llvm`，随后使用 `make check CLANG="$(brew --prefix llvm)/bin/clang"`。

### 首次运行

```sh
git clone https://github.com/DZ-666590/hdu-compiler-labs.git
cd hdu-compiler-labs
make check
```

最后出现 `PASS: all four labs` 表示四个实验的检查均通过。单独执行 `make doctor` 可检查工具和 LLVM IR 支持。核心检查不需要安装 Graphviz、下载测试数据或配置本机绝对路径。用 `make clean` 清理本次构建生成的程序和 build 目录。

## 分实验运行

下列命令都从仓库根目录执行。仅运行单个实验时，只需安装对应工具和 Make。

| 命令 | 依赖 | 检查范围 |
| --- | --- | --- |
| `make lab1` | C 编译器、Flex | 从 .c 和 .l 构建 12 个程序并核对输出 |
| `make lab2` | C 编译器、Python | 自动机算法、独立正则参照、随仓库提供的 24 张状态图 |
| `make lab3` | C 编译器、Python | C 接口、CLI 测试、文法样例及 C/GRAMMAR |
| `make lab4` | C 编译器、Clang、Python | 编译器回归、课程 C 参考、4.5 共同分析参考程序 |

各实验通过后可直接试运行以下示例。

```sh
printf '42 077 0xF 1.5\n' | ./project1/build/numbers
./project2/C/demo '(a|b)*abb' abb ab
./project3/C/lab ll1 project3/文法/34-1.g id + id '*' id
python3 project4/sysyc.py project4/course/testbench/testcases/student/factorial.sy -o project4/build/factorial.ll
clang -Wno-override-module project4/build/factorial.ll project4/course/sylib-mini.c -o project4/build/factorial
./project4/build/factorial
```

最后一个例子应输出 `120`。实验一的 `bug.c`、`warn.c` 用于观察编译诊断，正常构建使用修复版。保留的 .o、.i、.s 和 Linux 阶段产物用于对照，运行时从源码重新编译。实验一的 Flex 规则顺序对照会有不可达规则警告，实验四的 C 参考程序可能提示浮点转整数截断。

## 可选操作

- 实验二重新绘图需要 Graphviz（Ubuntu 使用 `sudo apt install graphviz`，macOS 使用 `brew install graphviz`）。运行 `bash project2/生成状态图.command '(a|b)*abb'` 生成自定义状态图。完整验收脚本会重写实验二的记录和图像。
- 实验四默认链接随仓库提供的简化运行库。特殊 ABI 通过本机测试夹具检查，正式库与 RV64 执行需要对应环境。答辩演示文稿为外部链接，访问权限独立于 GitHub。
