#!/usr/bin/env python3
"""Teaching replay of C-exported tables. Does not replace any C core algorithm."""
from pathlib import Path
import argparse,json
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description='读取 C 程序导出的 JSON，逐步重放主例')
p.add_argument('--tables',type=Path,default=root/'可视化/T6_tables.json')
p.add_argument('--word',default='abb')
a=p.parse_args();t=json.loads(a.tables.read_text())
def show(s):return '{'+','.join(str(x) for x in sorted(s))+'}'
def label(q,count):return '⊥' if q==count else chr(65+q) if q<26 else f'D{q}'
adj={q:[] for q in range(t['nfa']['count'])}
for s,c,d in t['nfa']['edges']:adj[s].append((c,d))
def closure(seed):
 result=set(seed);queue=list(sorted(seed))
 for s in queue:
  for c,d in adj[s]:
   if c=='ε' and d not in result:result.add(d);queue.append(d)
 return result
def move(states,ch):return {d for s in states for c,d in adj[s] if c==ch and c!='ε'}
print('教学追踪：读取 C 导出的 JSON 并重放；C 核心源码未改动。')
print('正规式：',t['regex']);print('待匹配串：',repr(a.word),'（空引号表示空串）')
print('\n一 NFA 模拟')
current=closure({t['nfa']['start']})
print('初态：',t['nfa']['start'],'；初态闭包：',show(current))
for i,ch in enumerate(a.word,1):
 moved=move(current,ch);current=closure(moved)
 print(f'步骤 {i} 读 {ch!r}：move={show(moved)}；closure={show(current)}')
nfa_result=t['nfa']['accept'] in current
print('读完：接受态',t['nfa']['accept'],'在集合中：',nfa_result)
print('\n二 子集构造每条转移')
d=t['dfa'];alphabet=d['alphabet']
for q,subset in enumerate(t['subsets']):
 for col,ch in enumerate(alphabet):
  moved=move(set(subset),ch);target=closure(moved);dest=d['next'][q][col]
  expected=set() if dest<0 else set(t['subsets'][dest])
  assert target==expected
  name='缺失转移' if dest<0 else label(dest,d['count'])
  print(f'{label(q,d["count"])} 读 {ch}：move={show(moved)}；closure={show(target)}；到 {name}')
print('\n三 DFA 与最小 DFA 模拟')
results=[]
for key in ['dfa','min']:
 obj=t[key];q=obj['start'];names=[('M'+str(q)) if key=='min' else label(q,obj['count'])]
 for ch in a.word:
  if q<0 or ch not in obj['alphabet']:q=-1
  else:q=obj['next'][q][obj['alphabet'].index(ch)]
  names.append('拒绝' if q<0 else 'M'+str(q) if key=='min' else label(q,obj['count']))
 accepted=q>=0 and obj['final'][q]==1;results.append(accepted)
 print(key,' → '.join(names),'；最终接受：',accepted)
assert results==[nfa_result,nfa_result]
print('\n四 Moore 划分重放')
n=d['count'];sink=n
nexts=[[sink if dest<0 else dest for dest in row] for row in d['next']]+[[sink]*len(alphabet)]
final=d['final']+[0];queue=[d['start']];seen=set(queue)
for q in queue:
 for dest in nexts[q]:
  if dest not in seen:seen.add(dest);queue.append(dest)
flags=sorted({final[q] for q in queue});group={q:flags.index(final[q]) for q in queue}
def partitions(g):
 return '；'.join(f'G{i}={{'+','.join(label(q,n) for q in sorted(g) if g[q]==i)+'}' for i in sorted(set(g.values())))
print('初始',partitions(group));round_no=0
while True:
 round_no+=1
 signatures={q:(group[q],tuple(group[x] for x in nexts[q])) for q in queue}
 keys=sorted(set(signatures.values()));mapping={sig:i for i,sig in enumerate(keys)}
 new={q:mapping[signatures[q]] for q in queue}
 print('第',round_no,'轮，旧签名：')
 for q in sorted(queue):
  print(' ',label(q,n),'：',signatures[q][0],signatures[q][1])
 print('新划分',partitions(new))
 stable=len(set(new.values()))==len(set(group.values()));group=new
 if stable:break
reachable_original=[q for q in queue if q<n]
assert all((group[p]==group[q])==(t['old_to_new'][p]==t['old_to_new'][q]) for p in reachable_original for q in reachable_original)
print('划分稳定。G 是内部组号，M 是输出 BFS 编号。')
for q,dest in enumerate(t['old_to_new']):
 print(label(q,n),'→','删除' if dest<0 else 'M'+str(dest))
print('\n最终三阶段匹配一致：',int(nfa_result),int(results[0]),int(results[1]))
