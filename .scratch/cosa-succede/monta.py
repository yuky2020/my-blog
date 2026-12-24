import re,os,json
from meta import *
R='/home/matt/claude/my-site/content/post/'; q=lambda s:json.dumps(s,ensure_ascii=False)
C=capitoli(); assert len({c['slug'] for c in C})==10
def fm(t,d,slug,data,cat,tags,kw,links=()):
    f=['---',f'title: {q(t)}',f'description: {q(d)}',f'slug: {q(slug)}',f'date: {data}',f'lastmod: {data}','categories:',f'    - {cat}','tags:']+[f'    - {q(x)}' for x in tags]+['keywords:']+[f'    - {q(x)}' for x in kw]+['image: "cover.png"','toc: true']
    if links: f+=['links:']+sum([[f'  - title: {q(a)}',f'    description: {q(b)}',f'    website: {c}'] for a,b,c in links],[])
    return '\n'.join(f+['---','',''])
code=lambda s:re.sub(r'`([^`]+)`',r'<code>\1</code>',re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)',r'<em>\1</em>',s)))
for i,c in enumerate(C):
    k=LAB[c['n']-1]; b=c['testo']
    nome=re.search(r'@LAB (\S+)@',b)[1]; lab=open(f'{D}/lab/{k}.py').read().strip(); out=open(f'{D}/lab/{k}.out').read().rstrip()
    b=b.replace(f'@LAB {nome}@',f'```python\n{lab}\n```\n\nEseguitelo con `python3 {nome}`:\n\n```text\n{out}\n```')
    m=re.search(r'^\?\? (.*?)\n>> (.*?)\n\n',b,re.S|re.M)
    b=b[:m.start()]+f'{{{{< rawhtml >}}}}\n<details>\n<summary><strong>Domanda:</strong> {code(m[1])}</summary>\n<p>{code(m[2])}</p>\n</details>\n{{{{< /rawhtml >}}}}\n\n'+b[m.end():]
    if c['n']<10: assert '@N@' in b,k; b=b.replace('@N@',f'[prossimo capitolo]({{{{< relref "post/{C[i+1]["slug"]}" >}}}})')
    assert '@N@' not in b and '@LAB' not in b,k
    s=SERIE[c['s']]
    b+=f'\n\nLa mappa completa è nella\n[pagina della serie]({{{{< relref "post/{s["slug"]}" >}}}}).\n'
    data=f'2026-12-24T11:{20+c["n"]}:00+01:00'
    os.makedirs(R+c['slug'],exist_ok=True); open(R+c['slug']+'/index.md','w').write(fm(c['titolo'],c['desc'],c['slug'],data,c['cat'],c['tags'],c['kw'],c['links'])+b)
for j,(k,s) in enumerate(SERIE.items()):
    data='2026-12-24T11:20:00+01:00'
    b=f'## Perché questa serie\n\n{s["perche"]}\n\n```mermaid\n{s["dia"]}\n```\n\n## I capitoli\n\n'+''.join(f'- {c["n"]:02} — [{c["titolo"]}]({{{{< relref "post/{c["slug"]}" >}}}})\n' for c in C if c['s']==k)+f'\n## Come provarli\n\n{s["come"]}\n\nGli output negli articoli vengono da esecuzioni vere.\n\n{s["poi"]}\n'
    os.makedirs(R+s['slug'],exist_ok=True); open(R+s['slug']+'/index.md','w').write(fm(s['nome']+': la serie',s['desc'],s['slug'],data,s['cat'],s['tags'],s['kw'])+b)
p='/home/matt/claude/my-site/data/serie.yaml'; t=open(p).read()
if 'cosa-succede-quando' not in t:
    a='- { titolo: "Agenti in casa"'; assert a in t
    t=t.replace(a,''.join(f'- {{ titolo: {q(s["nome"])}, slug: {s["slug"]}, disegno: {s["disegno"]}, colore: "{s["colore"]}", testo: {q(s["breve"])} }}\n' for s in SERIE.values())+a)
    open(p,'w').write(t)

p='/home/matt/claude/my-site/data/capitoli.yaml'; t=open(p).read()
if 'cosa-succede-quando' not in t: open(p,'a').write('cosa-succede-quando-la-serie:\n'+''.join(f'  - {c["slug"]}\n' for c in C))
