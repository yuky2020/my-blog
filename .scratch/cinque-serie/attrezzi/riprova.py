import re,subprocess,os
from concurrent.futures import ThreadPoolExecutor
from meta import *
# in questi i numeri cambiano a ogni esecuzione: si confronta il resto
def norm(k,s):
    if k in('b03','b04','e04','e01','e09','e10'): s=re.sub(r"0x[0-9a-f]+|[\w-]{16}\.\.\.",'H',s); s=re.sub(r'[\d.,]+','N',s); s=re.sub(r' +',' ',s)
    return s.strip()
def f(c):
    k=c['s']+f"{c['n']:02}"; s=open(f"content/post/{c['slug']}/index.md").read()
    m=re.search(r'```python\n(.*?)```',s,re.S); o=re.search(r'```text\n(.*?)```',s[m.end():],re.S)[1]
    p=f'{D}/r-{k}.py'; open(p,'w').write(m[1]); r=subprocess.run(['python3','-I',p],capture_output=True,text=True,timeout=100)
    return k,r.returncode==0 and norm(k,r.stdout)==norm(k,o),r.stdout[-300:]+r.stderr[-300:]
with ThreadPoolExecutor(5) as e: R=list(e.map(f,capitoli()))
print('lab uguali',sum(x[1] for x in R),'/',len(R)); [print(x) for x in R if not x[1]]
