# C 源码与模块

先在此目录执行 `make`，再执行 `make test`。完整可视化和辅助参照请在上层运行 `./一键验收.command`。

- `thompson.c`：任务 2.1，包括构造、闭包、move 和 NFA 模拟。
- `subset.c`：任务 2.2，以非空状态集合进行 BFS 确定化。
- `minimize.c`：任务 2.3，Moore 签名细分，归并排序，处理缺失和不可达。
- `core_internal.h`：结构校验。
- `verify.c` / `verify.h`：精确乘积图等价、子集关系核对、可达及可区分验证。
- `test_lab.c`：55 条正反例、边界与随机 DFA 验证。
- `visualize.c`：从同一结构导出三阶段 DOT 和 JSON。
- 其余老师文件的来源见上层“来源说明.md”。保留 LAB_TODO 枚举以兼容原接口，核心函数不再返回该状态。

```sh
./demo --nfa '(a|b)*abb' abb ab ""
./demo --dfa '(a|b)*abb' abb ab ""
./demo '(a|b)*abb' abb ab ""
./visualize '(a|b)*abb' ../可视化/主例
make check
make test
make sanitize
```

`make check` 是老师的辅助环境自检，不能替代 `make test`。`make sanitize` 使用 Clang 的地址与未定义行为检测。输出文件父目录须提前存在。核心程序不读取标准输入，执行后自动退出。

`LAB_OK` 只表示调用成功，识别答案由 bool 给出；非法结构返回 LAB_INVALID，容量或分配失败返回 LAB_LIMIT。仅在成功时读取输出对象。输出不得与输入重叠。StateSet 位数组使用前全部清零。
