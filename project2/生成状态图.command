#!/bin/bash
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
task_dir="$(cd -- "$(dirname -- "$0")" && pwd)"
cd "$task_dir"
if ! command -v dot >/dev/null 2>&1; then
  echo '未找到 Graphviz。请安装 Graphviz 后重试。'
  exit 1
fi
make -C C visualize
mkdir -p 可视化
expressions=('a' 'a|b' 'ab' 'a*' '(a|b)*' '(a|b)*abb' '(ab|c)*' '(a|b)c')
if [ "$#" -gt 0 ]; then
  expressions=("$1")
fi
for i in "${!expressions[@]}"; do
  tag="T$((i+1))"
  if [ "$#" -gt 0 ]; then tag='自定义'; fi
  ./C/visualize "${expressions[$i]}" "可视化/$tag"
  for stage in nfa dfa min; do
    dot -Tpng -Gdpi=160 "可视化/${tag}_${stage}.dot" -o "可视化/${tag}_${stage}.png"
    dot -Tsvg "可视化/${tag}_${stage}.dot" -o "可视化/${tag}_${stage}.svg"
  done
done
echo '状态图已生成：可视化目录中的 DOT、PNG、SVG 与转移表 JSON。'
