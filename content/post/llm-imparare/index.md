---
title: "Nove manopole che si regolano da sole"
description: "\"Addestrare\" vuol dire sbagliare, trovare di chi è la colpa e correggere un poco. Una rete neurale che impara, in Python puro e senza librerie."
slug: "llm-imparare"
date: 2026-12-24T08:17:00+01:00
lastmod: 2026-12-24T08:17:00+01:00
categories:
    - AI
tags:
    - "Reti neurali"
    - "Python"
    - "LLM"
keywords:
    - "backpropagation"
    - "gradiente"
    - "autograd"
    - "rete neurale da zero"
image: "cover.png"
toc: true
links:
  - title: "micrograd"
    description: "Il progetto didattico a cui si ispira questo lab."
    website: https://github.com/karpathy/micrograd
---

## Il problema: chi gira le manopole

Una rete neurale è una formula con tanti numeri regolabili, i **pesi**. Con quelli giusti traduce, con quelli sbagliati produce
rumore. Nessuno li sceglie a mano: nei modelli grandi sono miliardi.

Si parte da numeri a caso e si lascia che sia l'errore a guidare.

## Dividere la colpa

Immaginate una ricetta venuta male: troppo salata. Per correggerla vi serve sapere, per ogni ingrediente, **quanto cambierebbe il
risultato se ne mettessi un pizzico in più**. Quel numero si chiama **gradiente**.

```mermaid
flowchart LR
    D["Dati"] --> R["ico:ingranaggi Rete<br/>9 manopole"]
    R --> E["ico:lente Errore"]
    E -- "di chi è la colpa?" --> G["Gradiente<br/>per ogni manopola"]
    G -- "un piccolo passo<br/>nel verso opposto" --> R
```

La parte ingegnosa è il calcolo. La rete è una catena di somme e moltiplicazioni semplici. Partendo dall'errore e tornando
indietro, ogni operazione passa la propria quota di colpa a chi l'ha preceduta. Un solo giro all'indietro basta per tutte le
manopole. È la **retropropagazione**.

## Lab

Il compito è l'"o esclusivo": rispondere sì solo se i due ingressi sono diversi. È famoso perché una rete senza strati intermedi non
può riuscirci. Salvate come `impara.py`:

```python
import math
import random

class N:
    """Un numero che ricorda da quali altri numeri e' nato."""
    def __init__(self, v, da=()):
        self.v, self.da, self.g = v, da, 0.0       # da: (numero, derivata)

    def __add__(self, o):
        return N(self.v + o.v, ((self, 1), (o, 1)))

    def __mul__(self, o):
        return N(self.v * o.v, ((self, o.v), (o, self.v)))

    def tanh(self):
        t = math.tanh(self.v)
        return N(t, ((self, 1 - t * t),))

    def indietro(self):
        ordine, visti = [], set()
        def visita(n):
            if id(n) not in visti:
                visti.add(id(n))
                for p, _ in n.da:
                    visita(p)
                ordine.append(n)
        visita(self)
        self.g = 1.0
        for n in reversed(ordine):
            for p, d in n.da:
                p.g += n.g * d                     # la colpa si divide

rng = random.Random(3)
P = [N(rng.uniform(-1, 1)) for _ in range(9)]      # 9 manopole in tutto

def rete(a, b):
    a, b = N(a), N(b)
    h1 = (a * P[0] + b * P[1] + P[2]).tanh()
    h2 = (a * P[3] + b * P[4] + P[5]).tanh()
    return (h1 * P[6] + h2 * P[7] + P[8]).tanh()

DATI = [(-1, -1, -1), (-1, 1, 1), (1, -1, 1), (1, 1, -1)]   # XOR

for giro in range(501):
    errore = N(0.0)
    for a, b, atteso in DATI:
        d = rete(a, b) + N(-atteso)
        errore = errore + d * d
    for p in P:
        p.g = 0.0
    errore.indietro()
    if giro in (0, 20, 50, 100, 500):
        print(f"giro {giro:3}  errore {errore.v:.4f}")
    for p in P:
        p.v -= 0.1 * p.g

print()
for a, b, atteso in DATI:
    print(f"{a:2} {b:2}  atteso {atteso:2}  risponde {rete(a, b).v:+.2f}")
```

Eseguitelo con `python3 impara.py`:

```text
giro   0  errore 5.8024
giro  20  errore 3.8938
giro  50  errore 0.2484
giro 100  errore 0.0374
giro 500  errore 0.0044

-1 -1  atteso -1  risponde -0.97
-1  1  atteso  1  risponde +0.96
 1 -1  atteso  1  risponde +0.96
 1  1  atteso -1  risponde -0.97
```

Nessuno ha detto alla rete la regola. Ha visto quattro esempi cinquecento volte, e ogni volta le nove manopole si sono spostate di
un soffio. L'errore è passato da 5,8 a 0,004.

La classe `N` è il cuore: un numero che ricorda da quali altri è nato. Le grandi librerie fanno la stessa cosa con tabelle enormi
invece che con numeri singoli.

## Le due cose che vanno storte

- **Il passo.** Nel codice è 0,1. Troppo piccolo e servono secoli, troppo grande e si salta da una parte all'altra della valle. Provate
  a mettere 2 e guardate l'errore.
- **Gli esempi.** La rete diventa brava a ridurre *quell'errore* su *quei dati*. Se i dati contengono un pregiudizio, lo impara con la
  stessa diligenza.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Un modello linguistico si addestra davvero così?</summary>
<p>Sì, l'algoritmo è questo. L'errore misura quanta probabilità il modello aveva dato alla parola che poi c'era davvero. Cambiano le
quantità: miliardi di manopole, migliaia di miliardi di parole, e molta ingegneria per non perdere il filo per strada.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Imparare, per una macchina, è una serie lunghissima di piccole correzioni con la colpa divisa bene. Non c'è un momento in cui
"capisce". C'è un errore che scende.

Ma una rete mangia numeri, e "gatto" non è un numero. O meglio, il codice 24 non dice nulla dei gatti. Nel [prossimo capitolo]({{< relref "post/llm-parole-mappa" >}}) diamo alle parole un
posto sulla mappa.

La mappa completa è nella
[pagina della serie]({{< relref "post/llm-smontati-la-serie" >}}).
