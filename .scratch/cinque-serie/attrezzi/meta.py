import re,os,glob
D=os.path.dirname(os.path.abspath(__file__))
SERIE={
'a':dict(slug='agenti-in-casa-la-serie',nome='Agenti in casa',disegno='robot',colore='#8be9fd',cat='AI',ico='terminale',
 desc='Costruire un agente AI da zero, un pezzo alla volta, in Python puro: ciclo, memoria, strumenti, gabbia e voto finale.',
 breve='Un agente AI costruito da zero: ciclo, memoria, strumenti, MCP, gabbia e prove.',
 kw=['agenti AI','agenti in locale','Python'],tags=['Agenti','Python','LLM'],
 perche='''"Agente" è la parola dell'anno, e quasi sempre arriva insieme a un prodotto da comprare. Sotto c'è un ciclo di venti righe.

In questa serie lo costruiamo, un pezzo per capitolo. Alla fine sapete che cosa succede quando un agente lavora, dove si inceppa e
quanto potere conviene dargli.''',
 dia='''flowchart LR
    U["ico:utente Voi"] --> C["ico:ingranaggi Ciclo<br/>cap. 1, 7, 8"]
    C --> S["ico:terminale Strumenti<br/>cap. 2, 5, 6, 9"]
    C --> M["ico:database Memoria e ricerca<br/>cap. 3, 4"]
    C --> V["ico:lente Voto<br/>cap. 10"]''',
 come='''Serve solo Python 3.11 o successivo. Al posto del modello c'è quasi sempre una funzione finta di poche righe: così i programmi
partono subito, danno sempre lo stesso risultato e si legge il meccanismo. Il capitolo 6 richiede Linux con `bwrap`.''',
 poi='Per far girare un modello vero c\'è [Un modello sul tuo PC]({{< relref "post/modello-in-locale-la-serie" >}}).'),
'b':dict(slug='modello-in-locale-la-serie',nome='Un modello sul tuo PC',disegno='chip',colore='#50fa7b',cat='AI',ico='server',
 desc='Quanta memoria serve, perché va piano, che cosa c\'è nel file: dieci capitoli per capire i modelli in locale prima di comprare una scheda video.',
 breve='Memoria, quantizzazione, velocità, formati e costi dei modelli che girano in casa.',
 kw=['LLM in locale','modelli in locale','GGUF','quantizzazione'],tags=['LLM','Hardware','Python'],
 perche='''Far girare un modello sul proprio computer oggi richiede un comando. Capire perché non parte, perché striscia o perché il
contesto è così corto richiede qualche idea in più.

Questa serie dà le idee, con i conti fatti. Nessuna classifica di modelli: invecchiano in un mese. Le divisioni restano.''',
 dia='''flowchart LR
    F["ico:disco Il file<br/>cap. 1, 2, 5"] --> V["ico:orologio La velocità<br/>cap. 3, 4, 6, 7"]
    V --> P["ico:documento Le parole<br/>cap. 8"]
    P --> C["ico:utente L'uso in casa<br/>cap. 9, 10"]''',
 come='''Serve solo Python 3.11 o successivo. Non bisogna scaricare nessun modello: i programmi fanno conti e simulazioni in miniatura.
I tempi misurati cambiano da un computer all'altro, e gli articoli dicono quando.''',
 poi='Per vedere che cosa succede dentro il modello c\'è [LLM smontati]({{< relref "post/llm-smontati-la-serie" >}}).'),
'c':dict(slug='llm-smontati-la-serie',nome='LLM smontati',disegno='rete',colore='#bd93f9',cat='AI',ico='ingranaggi',
 desc='Dai pezzi di parola all\'attenzione: i dieci ingranaggi di un modello linguistico, ricostruiti in miniatura e senza librerie.',
 breve='Token, gradienti, embedding, attenzione: gli ingranaggi di un modello, in Python puro.',
 kw=['come funziona un LLM','transformer','attention','Python'],tags=['LLM','Python','Reti neurali'],
 perche='''Dei modelli linguistici si dice che sono solo statistica, oppure che pensano. Le due frasi hanno lo stesso difetto: evitano di
guardare dentro.

Qui si guarda. Ogni capitolo prende un ingranaggio, lo rifà in poche righe e mostra che cosa risolve e che cosa no. Non serve la
matematica dell'università: bastano moltiplicazioni, somme e un po' di pazienza.''',
 dia='''flowchart LR
    T["ico:documento Testo<br/>cap. 1, 2"] --> E["ico:globo Mappa<br/>cap. 4"]
    E --> A["ico:lente Attenzione<br/>cap. 5, 6"]
    A --> P["ico:ok Prossima parola<br/>cap. 7, 10"]
    P -- "errore" --> G["ico:ingranaggi Addestramento<br/>cap. 3, 8, 9"]
    G --> E''',
 come='''Serve solo Python 3.11 o successivo, senza installare nulla. I modelli sono minuscoli, e ogni capitolo dice che cosa cambia in
quelli veri. I primi sei conviene leggerli in ordine.''',
 poi='Per usarli sul proprio computer c\'è [Un modello sul tuo PC]({{< relref "post/modello-in-locale-la-serie" >}}).'),
'd':dict(slug='agenti-sotto-attacco-la-serie',nome='Agenti sotto attacco',disegno='amo',colore='#ff79c6',cat='Security',ico='attaccante',
 desc='Dieci modi in cui un agente AI viene ingannato, e le difese che reggono anche quando il modello ci casca.',
 breve='Dieci modi di ingannare un agente AI, e le difese che reggono quando il modello ci casca.',
 kw=['sicurezza agenti AI','prompt injection','MCP'],tags=['Agenti','Python','Prompt injection'],
 perche='''Un agente legge la posta, apre pagine web ed esegue comandi. Chiunque possa scrivergli qualcosa può provare a dargli ordini.

L'idea che attraversa tutta la serie è una sola: **dare per scontato che prima o poi si faccia ingannare**, e progettare il resto in modo
che non succeda niente di grave.''',
 dia='''flowchart LR
    E["ico:attaccante Testi ostili<br/>cap. 1, 3, 6"] --> A["ico:ingranaggi Agente"]
    S["ico:pacchetto Strumenti e librerie<br/>cap. 4, 7"] --> A
    M["ico:database Memoria<br/>cap. 8"] --> A
    A --> D["ico:scudo Difese<br/>cap. 2, 5, 9, 10"]
    style E fill:#fde2e4,stroke:#e63946''',
 come='''Serve solo Python 3.11 o successivo. Vittime, siti e segreti sono finti, e nessun programma tocca la rete. Lo scopo è costruire
difese: provate queste idee solo su sistemi vostri o con un'autorizzazione.''',
 poi='Per costruire l\'agente da difendere c\'è [Agenti in casa]({{< relref "post/agenti-in-casa-la-serie" >}}).'),
'e':dict(slug='di-moda-smontato-la-serie',nome='Di moda, smontato',disegno='blocchi',colore='#f1fa8c',cat='Software',ico='lente',
 desc='Passkey, WebAssembly, database vettoriali, Rust, prove a conoscenza zero: dieci parole di moda ridotte a un programma che si legge in cinque minuti.',
 breve='Passkey, Wasm, Rust, SQLite, vettori, wallet: dieci parole di moda in dieci programmi.',
 kw=['passkey','WebAssembly','database vettoriali','CRDT','zero-knowledge'],tags=['Python','Software'],
 perche='''Ogni anno arrivano parole che tutti usano e pochi spiegano. Di solito dietro c'è un'idea semplice, coperta da molto marketing.

Il metodo qui è sempre lo stesso: qual è il problema, qual è l'idea, un programma piccolo che la dimostra, e quando **non** serve.''',
 dia='''flowchart TB
    M["ico:lente Dieci parole di moda"] --> I["ico:utente Identità e prove<br/>cap. 1, 8, 9, 10"]
    M --> D["ico:database Dati<br/>cap. 2, 4, 6"]
    M --> P["ico:ingranaggi Programmi<br/>cap. 3, 5, 7"]''',
 come='''Serve solo Python 3.11 o successivo. Per il confronto finale del capitolo 3 serve anche Node.js. La crittografia dei laboratori usa
numeri piccoli o chiavi finte: serve a capire, non a proteggere.''',
 poi='Per vedere che cosa succede quando queste idee si usano male c\'è [Si rompe così]({{< relref "post/rompere-per-capire-la-serie" >}}).'),
}
CATE={1:'Security',8:'AI',9:'Security',10:'Cryptography'}
def capitoli():
    r=[]
    for k in 'abcde':
        for n in range(1,11):
            b=open(f'{D}/testi/{k}{n:02}.md').read()
            h,t=b.split('\n---\n',1); h=h.split('\n')
            slug,tit=[x.strip() for x in h[0].split(' | ',1)]
            tags,kw=[[y.strip() for y in x.split(';')] for x in h[2].split(' | ')]
            links=[[y.strip() for y in x.split(' | ')] for x in h[3:]]
            r.append(dict(s=k,n=n,slug=slug,titolo=tit,desc=h[1],tags=tags,kw=kw,links=links,testo=t.strip(),
              cat=CATE.get(n,'Software') if k=='e' else SERIE[k]['cat']))
    return r
