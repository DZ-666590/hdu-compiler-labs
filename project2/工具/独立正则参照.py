#!/usr/bin/env python3
"""Python re is used ONLY as an independent test oracle, never by C algorithms."""
from pathlib import Path
import itertools,json,random,re,subprocess
root=Path(__file__).resolve().parents[1]
rng=random.Random(20261117)
def expression(depth):
    if depth==0:return rng.choice(['a','b','c','ε'])
    kind=rng.randrange(5)
    if kind==0:return expression(0)
    if kind==1:return '('+expression(depth-1)+'|'+expression(depth-1)+')'
    if kind==2:return '('+expression(depth-1)+expression(depth-1)+')'
    if kind==3:return '('+expression(depth-1)+')*'
    return '('+expression(depth-1)+'|ε)*'
fixed=['a','a|b','ab','a*','(a|b)*','(a|b)*abb','(ab|c)*','(a|b)c','ε','ε*','(a*)*','(ε|a)*','a**','A(a|ε)']
patterns=fixed+[expression(3) for _ in range(80)]
words=[''.join(x) for length in range(5) for x in itertools.product('abc',repeat=length)]
words+=['x','1ab','a1b','é','ε']
records=[]
for pattern in patterns:
    result=subprocess.run([str(root/'C/demo'),pattern,*words],text=True,capture_output=True,check=True)
    rows=re.findall(r'^"([^"]*)": ([01]) ([01]) ([01])$',result.stdout,re.M)
    assert len(rows)==len(words),(pattern,result.stdout)
    # Python rejects redundant nested quantifiers such as a**; normalize ** to *.
    translated=pattern.replace('ε','(?:)')
    while '**' in translated:translated=translated.replace('**','*')
    oracle=re.compile(translated)
    for expected_word,(word,*actual) in zip(words,rows):
        assert expected_word==word
        expected=int(oracle.fullmatch(word) is not None)
        assert all(int(v)==expected for v in actual),(pattern,word,expected,actual)
    records.append({'regex':pattern,'words':len(words),'status':'PASS'})
    print(f'REFERENCE regex={pattern} words={len(words)} PASS')
summary={'seed':20261117,'patterns':len(patterns),'words_per_pattern':len(words),'comparisons':len(patterns)*len(words),'failures':0,'cases':records}
(root/'测试记录/独立参照结果.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print('SUMMARY',json.dumps({k:v for k,v in summary.items() if k!='cases'}))
