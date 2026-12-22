# 项目三 语法分析器

本实验使用教师的 C11 配套框架，实现左递归消去、左公共因子提取、FIRST / FOLLOW / SELECT 集求解和表驱动 LL(1) 预测分析。综合报告和实测记录随源码提供。

## 构建与测试

在仓库根目录执行 `make lab3`，或进入 `project3/` 后执行下列命令。构建需要 C11 编译器和 Make。自动测试另需 Python 3.9 或更新版本。

```sh
make -C C
make -C C test
python3 tests/test_lab.py --output 记录
```

`make -C C check` 只运行教师辅助模块自检。`make -C C test` 同时运行 C 接口检查和全部 CLI 用例。最后一条命令可重新生成 6 份分项实测记录和贯穿主例文法。

没有 Make 时可以手动编译主程序。

```sh
cd C
cc -std=c11 -Wall -Wextra -Wpedantic -Werror -O0 -g demo.c grammar.c leftrec.c leftfactor.c firstfollow.c ll1.c -o lab
```

## 运行入口

以下命令在 `C/` 目录执行。

```sh
./lab check ../文法/31-1.g
./lab direct ../文法/31-1.g E
./lab leftrec ../文法/31-3.g --trace
./lab factor ../文法/32-3.g --trace
./lab sets ../文法/33-2.g --trace
./lab table ../文法/34-1.g
./lab ll1 ../文法/34-1.g id + id '*' id
./lab ll1 ../文法/34-2.g
```

`leftrec` 和 `factor` 的可选 `--trace` 把变换步骤输出到标准错误，标准输出可直接保存为可读回的文法。`sets` 和 `table` 的 `--trace` 把 FIRST、FOLLOW 的实际轮数输出到标准错误。`table` 列出所有非空单元格，编号从 P0 开始，空白项由省略表示。冲突时输出单元格及相互竞争的产生式。

每个命令行参数是一个完整 token，空句子用零个 token 参数表示。请用 ASCII 引号保护 `'*'`、`'('`、`')'` 等 shell 字符。分析器自行维护逻辑结束标记 `$`。轨迹按栈底到栈顶打印，`pos` 从 1 开始，API 的 `ParseResult.position` 表示已消费 token 数。

## 贯穿主例

从 `C/` 执行以下命令，可以手动走完原始表达式文法、消左递归、提因子检查、集合重算、建表和预测分析的完整流程。临时文件写入本项目根目录的 `scratch/`。

```sh
mkdir -p ../scratch
./lab leftrec ../文法/31-6.g --trace > ../scratch/left.g
./lab factor ../scratch/left.g --trace > ../scratch/factored.g
./lab sets ../scratch/factored.g --trace
./lab table ../scratch/factored.g
./lab ll1 ../scratch/factored.g id - id '*' '(' id + id ')' / id
```

## 状态码与容量

| 退出码 | 含义 |
| --- | --- |
| 0 | 成功，或句子接受 |
| 1 | 输入非法，例如未知 token |
| 2 | 触及容量或分析保护上限 |
| 3 | 教师框架保留的待实现状态 |
| 4 | 入口不支持该文法情形 |
| 5 | 预测分析表冲突 |
| 6 | 已完成语法分析并在首错处拒绝 |

C 结构使用 96 个符号、256 条产生式、每个右部 32 个符号、符号名 31 字节、句子 256 个 token 的上限。分析栈可容纳 1024 个符号，展开与匹配等动作合计使用 100000 步保护上限。长文法可把同一左部的候选式分为多行。文法变换保持开始符号，输入语法与数组语义见 `C/lab.h`。

`direct` 处理指定左部，支持空 β，缺少 β 时保留无候选式的非终结符。有 β 且递归尾部可空时返回 4。`leftrec` 要求输入无 ε 产生式和单位产生式循环，并对输出做可空前缀左角检查。`sets` 可独立处理原始左递归文法。

## 文件与复用来源

- `C/` 包含完整 C11 源码和构建入口。教师配套提供声明、文法读写、集合辅助、CLI 框架、自检及 Makefile。当前版本在其基础上实现四个核心模块，补全表输出与跟踪选项，并修正长声明行读回的边界。
- `文法/` 与 `验收样例.json` 来自课程组项目三 v2.5 学生配套。
- `tests/` 包含本实验新增的 CLI 和 C 接口检查。长度上界为 5 的语言核验使用各非终结符的有界字符串集合迭代到稳定。
- `记录/` 包含生成时的构建结果、28 组配套测试、扩展边界及主例各阶段文法。日志中 <临时目录> 对应用例脚本自动生成的测试文件。
- 实验范围和报告组织依据杭州电子科技大学计算机学院编译原理课程组《项目3 语法分析器 任务书 v2.5》及《实验指南 v2.5》。本实验使用 Codex 辅助实现、测试和整理报告。
