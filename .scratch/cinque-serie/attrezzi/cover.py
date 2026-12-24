import subprocess
from concurrent.futures import ThreadPoolExecutor
from meta import *
R='/home/matt/claude/my-site/'; F='/usr/share/fonts/TTF/JetBrainsMono-ExtraBold.ttf'
hue=dict(a=100,b=72,c=88,d=93,e=60)
crop=['1500x844+420+120','1300x731+620+60','1700x956+220+60','1200x675+700+330','1920x1080+0+0']
def wrap(t,w):
    L=['']
    for p in t.split():
        if len((L[-1]+' '+p).strip())<=w: L[-1]=(L[-1]+' '+p).strip()
        else: L.append(p)
    return L
def fai(j):
    slug,t,k,n=j; s=SERIE[k]; w=16; L=wrap(t,w)
    if len(L)>5: L=wrap(t,18)
    pt={5:60}.get(len(L),66) if len(L)<6 else 52; tx=f'{D}/t-{slug}.txt'; open(tx,'w').write('\n'.join(L))
    subprocess.run(['magick',R+'static/art/citta.webp','-crop',crop[(n*2+'abcde'.index(k))%5],'+repage','-resize','1200x675!','-modulate',f'70,90,{hue[k]}',
     '(','-size','675x1200','gradient:#0b0c14ff-#0b0c1430','-rotate','-90','-resize','1200x675!','-channel','A','-level','0,70%','+channel',')','-composite',
     '(',R+f'static/art/{s["disegno"]}.webp','-resize','430x430','-fill','#0b0c14','-colorize','100','-channel','A','-blur','0x9','-level','0,25%','+channel',')','-gravity','East','-geometry','+20+10','-composite',
     '(',R+f'static/art/{s["disegno"]}.webp','-resize','430x430','-fill',s['colore'],'-colorize','100',')','-gravity','East','-geometry','+20+10','-composite',
     '-font',F,'-fill',s['colore'],'-pointsize','30','-gravity','NorthWest','-annotate','+70+64',s['nome']+(f' · {n:02}' if n else ''),
     '-fill','#f8f8f2','-pointsize',str(pt),'-interline-spacing','2','-annotate','+66+128','@'+tx,
     '-fill',s['colore'],'-pointsize','26','-gravity','SouthWest','-annotate','+70+54','matteobianchi.eu','-strip','-colors','255',R+f'content/post/{slug}/cover.png'],check=True)
J=[(c['slug'],c['titolo'],c['s'],c['n']) for c in capitoli()]+[(s['slug'],'La serie',k,0) for k,s in SERIE.items()]
with ThreadPoolExecutor(8) as e: list(e.map(fai,J))
subprocess.run(['magick','montage']+[R+f'content/post/{j[0]}/cover.png' for j in J]+['-tile','7x','-resize','330x','-geometry','+4+4',D+'/covers.png'],check=True)
