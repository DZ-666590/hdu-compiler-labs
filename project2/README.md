# 项目二词法分析器

本项目基于老师的 C 框架，完成 Thompson 构造、子集构造与 Moore 最小化，并提供 NFA、DFA、最小 DFA 的 Graphviz 可视化。

## 详细学习入口

新增“讲解与验收/按实验指南逐步操作手册.pdf”，按照老师指南分为 15 步，包含 Mac 操作、分阶段命令、预期结果、AST 与状态集合推导、Moore 每轮签名、可视化和验收演示。建议从这份手册开始。

“工具/逐步追踪.py”读取 C 导出的 JSON 重放过程；“学习记录/”保存逐阶段实测日志与主例追踪。C 核心算法未因本次指导更新而改动。

## 克隆后运行

在仓库根目录执行 `make lab2`。下列独立脚本命令从 `project2/` 目录执行，完整验收另需 Graphviz 及支持 sanitizer 的编译器。

## 最先做什么

1. 双击 `一键验收.command`，等待“全部检查通过”。也可在终端进入本目录后执行 `./一键验收.command`。
2. 双击 `可视化/查看全部状态图.html` 浏览三阶段状态图。PNG 可直接查看；SVG 可放大；DOT 可编辑。
3. 阅读 `讲解与验收/零基础讲解与验收问答.pdf`，对照 C 源码和主例理解算法。
4. 打开 `报告/项目二实验报告.docx` 填写姓名学号、个人反思，并复核 AI 使用声明。

## 目录

- `C/`：完整 C11 源码与 Makefile。克隆后在本机重新编译。
- `报告/`：同内容 Word、PDF 和可编辑 Markdown 报告。
- `讲解与验收/`：零基础讲解、代码导读、现场问答与练习。
- `可视化/`：8 组正规式 × 3 阶段的 DOT、PNG、SVG，以及转移表 JSON。
- `测试记录/`：构建、核心、独立参照、sanitizer、图表核对日志及 CSV 和实际结果展示页截图。
- `工具/`：独立测试参照与 DOT/转移表核对脚本，均只依赖 Python 标准库。
- `来源说明.md`：老师框架来源、未修改文件哈希和新增范围。

## Mac 运行

本机已验证 Apple clang 21.0.0、Make 3.81、Python 3 与 Graphviz 16.1.1。Graphviz 已安装于本机 Homebrew。核心算法不依赖 Python 或 Graphviz；辅助独立参照使用 Python，图片渲染使用 dot。

```sh
cd C
make
./demo '(a|b)*abb' abb aabb ab abba ""
```

若双击 command 文件被系统拦截，可在终端进入项目目录后执行 `bash 一键验收.command`。脚本会重新构建，不依赖预编译产物。

## 重新生成图

```sh
./生成状态图.command
./生成状态图.command '(a|b)c'
```

自定义图以“自定义”前缀保存。完整生成命令覆盖 T1 至 T8 对应图，图编号映射见报告。`dot -Tpng 输入.dot -o 输出.png` 的命令和 DOT 语法参考 [Graphviz 命令行](https://graphviz.org/doc/info/command.html) 与 [DOT 语言](https://graphviz.org/doc/info/lang.html)。

规定样例及补充正反例 55 条、有界检查 2,858 次、随机 DFA 100 个、独立参照 11,844 次、图表核对 24 张，全部通过。完整日志是结果依据；“验收结果截图”是这些真实日志展示页的浏览器截图。

完成范围包括三项必做算法与用户补充要求的可视化，不包含 Glushkov 或第二种最小化实现。
