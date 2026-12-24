---
title: "Dove abita la parola \"gatto\""
description: "Dimmi con chi vai e ti dirò chi sei: contando i vicini di una parola si scopre che gatto e cane si somigliano, senza sapere che cosa sia un animale."
slug: "llm-parole-mappa"
date: 2026-12-24T08:22:00+01:00
lastmod: 2026-12-24T08:22:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Embedding"
    - "Python"
keywords:
    - "embeddings"
    - "word2vec"
    - "similarità coseno"
    - "semantica distribuzionale"
image: "cover.png"
toc: true
links:
  - title: "word2vec"
    description: "L'articolo che ha reso popolari i vettori di parole."
    website: https://arxiv.org/abs/1301.3781
---

## Il problema: il numero 24 non miagola

Il tagliatore trasforma ogni parola in un codice. "Gatto" potrebbe essere 24 e "cane" 25, ma anche "bullone" potrebbe essere 26. I
codici sono etichette da guardaroba: vicini di numero, non di significato.

Come si dice a una macchina che gatto e cane si somigliano, senza spiegarle gli animali?

## Dimmi con chi vai

L'idea è vecchia, e viene dalla linguistica: una parola si conosce **dalla compagnia che frequenta**. Gatti e cani "mangiano",
"dormono", "inseguono". Le macchine "corrono" e "consumano benzina".

Allora per ogni parola si annota quante volte compare vicino alle altre. Quella fila di conteggi è la sua posizione su una mappa. Due
parole con vicini simili abitano vicine.

```mermaid
flowchart LR
    G["gatto"] --> V["mangia, dorme,<br/>insegue, cura"]
    C["cane"] --> V
    M["ico:no macchina"] --> W["corre, consuma,<br/>ripara, benzina"]
    N["moto"] --> W
```

## Lab

Quattordici frasi e nessuna definizione. La somiglianza va da 0 a 1. Salvate come `mappa.py`:

```python
import math
from collections import Counter, defaultdict

FRASI = """il gatto mangia il pesce in cucina
il cane mangia la carne in cucina
il gatto dorme sul divano
il cane dorme sul tappeto
il gatto insegue il topo in giardino
il cane insegue il gatto in giardino
la macchina corre sulla strada
la moto corre sulla strada
la macchina consuma benzina
la moto consuma benzina
il meccanico ripara la macchina in officina
il meccanico ripara la moto in officina
il veterinario cura il cane
il veterinario cura il gatto""".splitlines()

VUOTE = {"il", "la", "in", "sul", "sulla"}
vicini = defaultdict(Counter)
for f in FRASI:
    p = [x for x in f.split() if x not in VUOTE]
    for a in p:
        for b in p:
            if a != b:
                vicini[a][b] += 1

def somiglianza(a, b):
    va, vb = vicini[a], vicini[b]
    s = sum(va[k] * vb[k] for k in va)
    return s / math.sqrt(sum(x * x for x in va.values()) *
                         sum(x * x for x in vb.values()))

for a, b in [("gatto", "cane"), ("macchina", "moto"), ("gatto", "macchina"),
             ("cucina", "giardino"), ("veterinario", "meccanico")]:
    print(f"{a:12} {b:10} {somiglianza(a, b):.2f}  {'#' * round(30 * somiglianza(a, b))}")

def simili(parola, n=3):
    return sorted((p for p in vicini if p != parola),
                  key=lambda p: -somiglianza(parola, p))[:n]

print("\npiu' vicini a 'moto': ", simili("moto"))
print("piu' vicini a 'gatto':", simili("gatto"))
```

Eseguitelo con `python3 mappa.py`:

```text
gatto        cane       0.69  #####################
macchina     moto       1.00  ##############################
gatto        macchina   0.00  
cucina       giardino   0.34  ##########
veterinario  meccanico  0.00  

piu' vicini a 'moto':  ['macchina', 'meccanico', 'ripara']
piu' vicini a 'gatto': ['cane', 'topo', 'insegue']
```

Gatto e cane: 0,69. Macchina e moto: 1,00, perché nelle nostre frasi fanno esattamente le stesse cose. Gatto e macchina: **zero**. Il
programma ha separato gli animali dai motori senza che nessuno gliene parlasse.

Guardate però veterinario e meccanico. Per noi si somigliano: sono due mestieri, e tutti e due "aggiustano". Qui prendono zero, perché
non condividono nemmeno un vicino. Con quattordici frasi la mappa ha dei buchi.

## Dai conteggi agli embedding

I modelli veri non contano: **imparano** la posizione, con il metodo del capitolo precedente. Ogni parola ha qualche centinaio o qualche
migliaio di numeri, corretti a poco a poco mentre il modello si esercita a indovinare la parola dopo. Si chiamano **embedding**.

Le direzioni di quella mappa a volte hanno un senso. Ma nessuno le ha scelte, e molte restano illeggibili.

Servono anche da soli. Si trasforma ogni documento in un punto, si trasforma la domanda in un punto, e si cercano i più vicini. È la
ricerca per significato.

## La mappa è uno specchio

Se nei testi di addestramento "infermiera" compare accanto a "lei" e "primario" accanto a "lui", la mappa lo riporta fedelmente. Non è
un'opinione della macchina: è la fotografia di come abbiamo scritto. Ma chi la usa per scegliere i curriculum ne fa una decisione.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> E una parola con due significati, come "pesca"?</summary>
<p>In questa mappa ha una posizione sola, a metà tra il frutteto e il mare. È un limite serio. Il modello lo risolve dopo, guardando la
frase intorno: è il lavoro dell'attenzione.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il significato, per una macchina, è una posizione rispetto ad altre posizioni. Funziona sorprendentemente bene, e sbaglia esattamente
dove i testi sono pochi o distorti.

Resta il caso di "pesca". Nel [prossimo capitolo]({{< relref "post/llm-attenzione" >}}) le parole cominciano a guardarsi tra loro.

La mappa completa è nella
[pagina della serie]({{< relref "post/llm-smontati-la-serie" >}}).
