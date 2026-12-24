---
title: "Il maestro che dice \"59% gatto\""
description: "Un modello piccolo impara meglio dai dubbi di uno grande che dalle risposte secche. La distillazione, provata su quattro animali."
slug: "llm-distillazione"
date: 2026-12-24T08:47:00+01:00
lastmod: 2026-12-24T08:47:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Addestramento"
    - "Python"
keywords:
    - "distillazione"
    - "knowledge distillation"
    - "soft labels"
    - "modelli piccoli"
image: "cover.png"
toc: true
links:
  - title: "Distilling the Knowledge in a Neural Network"
    description: "L'articolo che ha dato il nome al metodo."
    website: https://arxiv.org/abs/1503.02531
---

## Il problema: il voto senza la spiegazione

Mostrate a un allievo la foto di un grosso felino e gli dite: "gatto". Ha imparato una parola.

Gli dite invece: "gatto, ma per poco. Assomiglia parecchio a una tigre. Con un cane non c'entra niente". Con la stessa foto ha imparato **la mappa** degli
animali.

Le etichette dei dati sono del primo tipo. Le risposte di un modello grande sono del secondo.

## I dubbi contengono informazione

Un modello non risponde "gatto": risponde 59% gatto, 40% tigre, quasi zero il resto. Di solito teniamo solo il primo e buttiamo tutto. La **distillazione** fa
il contrario: addestra il piccolo a copiare le percentuali, dubbi compresi.

```mermaid
flowchart LR
    X["ico:documento Esempio"] --> G["ico:server Maestro<br/>modello grande"]
    X --> P["ico:telefono Allievo<br/>modello piccolo"]
    G -- "59% gatto, 40% tigre" --> C["ico:lente Confronto"]
    P -- "80% gatto, 5% tigre" --> C
    C -- "correggi" --> P
```

## Lab

Il maestro giudica gli animali da due caratteristiche, quanto sono domestici e quanto sono felini. Due allievi identici vedono gli stessi esempi: uno riceve la
risposta secca, l'altro le percentuali. Media di trenta prove. Salvate come `maestro.py`:

```python
import math
import random

ANIMALI = ["gatto", "tigre", "cane", "lupo"]

def softmax(v, t=1.0):
    m = max(v)
    e = [math.exp((x - m) / t) for x in v]
    return [x / sum(e) for x in e]

def maestro(x):
    """Il modello grande. x = (domestico, felino), da -1 a 1."""
    dom, fel = x
    return [3 * fel + 2 * dom, 3 * fel - 2 * dom, -3 * fel + 2 * dom, -3 * fel - 2 * dom]

def allena(esempi, giri=300, passo=0.1):
    W = [[0.0] * 3 for _ in ANIMALI]
    for _ in range(giri):
        for x, meta in esempi:
            z = (*x, 1.0)
            p = softmax([sum(a * b for a, b in zip(r, z)) for r in W])
            for i, r in enumerate(W):
                for j in range(3):
                    r[j] -= passo * (p[i] - meta[i]) * z[j]
    return lambda x: [sum(a * b for a, b in zip(r, (*x, 1.0))) for r in W]

def bravura(allievo, rng, n=2000):
    ok = 0
    for _ in range(n):
        x = rng.uniform(-1, 1), rng.uniform(-1, 1)
        a, b = allievo(x), maestro(x)
        ok += a.index(max(a)) == b.index(max(b))
    return ok / n

x = (0.1, 0.8)
p = softmax(maestro(x))
print("un felino mezzo selvatico, secondo il maestro:")
print("  risposta secca:", ANIMALI[p.index(max(p))])
print("  sfumata:       ", ", ".join(f"{a} {q:.0%}" for a, q in zip(ANIMALI, p)))

print("\nesempi   impara dalla risposta secca   dalla risposta sfumata")
for n in (4, 8, 16, 64):
    s = [0, 0]
    for prova in range(30):
        rng = random.Random(prova)
        X = [(rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(n)]
        for k in (0, 1):
            es = []
            for q in X:
                m = softmax(maestro(q))
                es.append((q, m if k else [float(v == max(m)) for v in m]))
            s[k] += bravura(allena(es, 60), random.Random(1000), 300) / 30
    print(f"{n:6}   {s[0]:27.1%}   {s[1]:22.1%}")
```

Eseguitelo con `python3 maestro.py`:

```text
un felino mezzo selvatico, secondo il maestro:
  risposta secca: gatto
  sfumata:        gatto 59%, tigre 40%, cane 0%, lupo 0%

esempi   impara dalla risposta secca   dalla risposta sfumata
     4                         56.9%                    61.0%
     8                         72.8%                    83.2%
    16                         81.9%                    94.8%
    64                         93.6%                    99.8%
```

Con sedici esempi chi riceve le sfumature arriva al **95%**, l'altro all'82%. L'allievo delle risposte secche, con **quattro volte** gli esempi, resta comunque
sotto.

Non è diventato più intelligente. Ogni esempio gli ha portato più informazione.

Il caso è favorevole: l'allievo ha la stessa forma del maestro, quindi può copiarlo quasi alla perfezione. Un allievo davvero più piccolo resta indietro su
qualcosa.

## Dove la incontrate

Molti modelli piccoli che girano sul telefono o in casa sono nati così. Spesso, invece delle percentuali, si usano direttamente i **testi** scritti dal modello
grande, magari con i passaggi del ragionamento. È meno ricco, ma basta poter leggere le risposte.

Di qui due avvertenze:

- **Si copiano anche i difetti.** Se il maestro sbaglia con sicurezza, l'allievo impara la sicurezza.
- **Le licenze.** Diversi fornitori vietano di usare le risposte dei loro modelli per addestrarne di concorrenti. Prima di farlo conviene leggere le condizioni.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché non addestrare direttamente il piccolo sugli stessi dati del grande?</summary>
<p>Si può, ma di solito impara meno. I dati veri sono rumorosi e pieni di casi ambigui. Il maestro li ha già digeriti, e restituisce un segnale più pulito e più
ricco.</p>
</details>
{{< /rawhtml >}}

## Conclusione

"Non sono sicuro, potrebbe essere anche quell'altro" sembra una risposta più debole. Per chi impara è quella più preziosa.

Il guaio è che i modelli, quando parlano con noi, quei dubbi di solito non li mostrano. Inventano con la stessa faccia con cui dicono la verità. Nel [prossimo capitolo]({{< relref "post/llm-inventa" >}}) vediamo
perché, e chi glielo ha insegnato.

La mappa completa è nella
[pagina della serie]({{< relref "post/llm-smontati-la-serie" >}}).
