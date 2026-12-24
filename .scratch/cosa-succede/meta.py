import os
D=os.path.dirname(os.path.abspath(__file__))
LAB=['f01','f02','f03','f10','f04','f09','f06','f08','f07','f05']
SERIE={'g':dict(slug='cosa-succede-quando-la-serie',nome='Cosa succede quando',disegno='telefono',colore='#ffb86c',cat='Software',
 desc='Pagate con il telefono, inquadrate un QR, cancellate un file: dieci gesti di tutti i giorni e il meccanismo che li fa funzionare.',
 breve='Pagare col telefono, inquadrare un QR, cancellare un file: dieci gesti di ogni giorno, smontati.',
 kw=['come funziona','tecnologia quotidiana','smartphone','Python'],tags=['Python','Algoritmi','Come funziona'],
 perche='''Avvicinate il telefono e il caffè è pagato. Aprite la mappa e sa dove siete. Sono gesti talmente comodi che nessuno si chiede più come facciano.

Qui ce lo chiediamo. Ogni capitolo prende **un gesto**, spiega l'idea che lo rende possibile e la ricostruisce in poche righe. Non serve saper programmare: il testo si segue anche saltando il codice.''',
 dia='''flowchart TB
    T["ico:telefono Un gesto"] --> F["ico:globo Fuori casa<br/>cap. 1, 2, 3, 4"]
    T --> A["ico:utente In tasca<br/>cap. 5, 6"]
    T --> S["ico:posta Quello che scrivete<br/>cap. 7, 8"]
    T --> D["ico:disco Quello che salvate<br/>cap. 9, 10"]''',
 come='''Serve solo Python 3.11 o successivo, senza installare nulla. I programmi sono miniature: hanno l'idea vera e i numeri piccoli. I capitoli si leggono in qualunque ordine.''',
 poi='Per vedere che cosa succede quando questi meccanismi sono fatti male c\'è [Si rompe così]({{< relref "post/rompere-per-capire-la-serie" >}}).')}
CATE={1:'Security',7:'Cryptography',10:'Security'}
def capitoli():
    r=[]
    for n in range(1,11):
        b=open(f'{D}/testi/g{n:02}.md').read(); h,t=b.split('\n---\n',1); h=h.split('\n')
        slug,tit=[x.strip() for x in h[0].split(' | ',1)]
        tags,kw=[[y.strip() for y in x.split(';')] for x in h[2].split(' | ')]
        r.append(dict(s='g',n=n,slug=slug,titolo=tit,desc=h[1],tags=tags,kw=kw,links=[[y.strip() for y in x.split(' | ')] for x in h[3:]],testo=t.strip(),cat=CATE.get(n,'Software')))
    return r
