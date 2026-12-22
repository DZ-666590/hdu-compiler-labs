#!/usr/bin/env python3
"""Cross-check every exported DOT edge/node/start/final against exported tables."""
from pathlib import Path
from collections import Counter
import json,re
root=Path(__file__).resolve().parents[1]
count=0
for path in sorted((root/'可视化').glob('T*_tables.json')):
    t=json.loads(path.read_text());prefix=path.name.removesuffix('_tables.json')
    for stage in ['nfa','dfa','min']:
        text=(path.parent/(prefix+'_'+stage+'.dot')).read_text()
        nodes={int(q):attrs for q,attrs in re.findall(r'^  q(\d+) \[(.*?)\];$',text,re.M)}
        d=t[stage];assert set(nodes)==set(range(d['count']))
        actual=Counter((int(a),symbol,int(b)) for a,b,symbol in re.findall(r'^  q(\d+) -> q(\d+) \[label="([^"]*)"\];$',text,re.M))
        if stage=='nfa':expected=Counter(tuple(x) for x in d['edges']);final={d['accept']}
        else:
            expected=Counter((q,c,row[a]) for q,row in enumerate(d['next']) for a,c in enumerate(d['alphabet']) if row[a]>=0)
            final={q for q,v in enumerate(d['final']) if v}
        assert actual==expected,(path,stage)
        assert {q for q,attrs in nodes.items() if 'doublecircle' in attrs}==final
        assert re.search(r'initial -> q'+str(d['start'])+r';',text)
        assert (path.parent/(prefix+'_'+stage+'.png')).stat().st_size>1000
        assert (path.parent/(prefix+'_'+stage+'.svg')).stat().st_size>1000
        print(f'GRAPH {prefix} {stage} nodes={len(nodes)} edges={sum(actual.values())} start/final/edges PASS')
        count+=1
assert count==24, count
print(f'SUMMARY graphs={count} failures=0')
