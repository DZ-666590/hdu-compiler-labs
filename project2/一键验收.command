#!/bin/bash
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
task_dir="$(cd -- "$(dirname -- "$0")" && pwd)"
cd "$task_dir"
mkdir -p 测试记录
{
  echo '项目二词法分析器 一键验收'
  date '+%Y-%m-%d %H:%M:%S %Z'
  uname -m
  cc --version
  make --version | head -1
  dot -V 2>&1
} > 测试记录/环境信息.log
make -C C clean
make -C C > 测试记录/构建.log 2>&1
make -C C check > 测试记录/环境自检.log 2>&1
./C/test_lab > 测试记录/核心测试.log 2>&1
make -C C sanitize > 测试记录/内存与未定义行为检查.log 2>&1
python3 工具/独立正则参照.py > 测试记录/独立正则参照.log 2>&1
./生成状态图.command > 测试记录/可视化生成.log 2>&1
python3 工具/核对状态图.py > 测试记录/状态图核对.log 2>&1
./C/demo '(a|b)*abb' abb aabb bababb ababb ab abba aab abbb '' > 测试记录/主例演示.log 2>&1
printf '\n=== 三项核心算法与必做用例 ===\n'
grep '^CASE\|^SUMMARY\|^RANDOM_DFA' 测试记录/核心测试.log
printf '\n=== 独立参照与状态图 ===\n'
tail -1 测试记录/独立正则参照.log
tail -1 测试记录/状态图核对.log
printf '\n=== 主例识别结果 ===\n'
grep '^states:\|^"' 测试记录/主例演示.log
printf '\n全部检查通过。图片在“可视化”，完整日志在“测试记录”。\n'
