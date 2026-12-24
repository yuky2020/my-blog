---
title: "Pane, cereali o bulloni: la manopola della temperatura"
description: "Che cosa fanno davvero temperatura, top-p e min-p, visto su una colazione. E perché a temperatura alta ogni tanto escono i bulloni."
slug: "locale-temperatura"
date: 2026-12-24T08:41:00+01:00
lastmod: 2026-12-24T08:41:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Campionamento"
    - "Python"
keywords:
    - "temperatura"
    - "top-p"
    - "min-p"
    - "sampling LLM"
image: "cover.png"
toc: true
links:
  - title: "Min-p Sampling"
    description: "Il filtro più recente dei tre, con le prove."
    website: https://arxiv.org/abs/2407.01082
---

## Il problema: sempre uguale o completamente matto

I programmi per usare modelli in locale hanno una fila di cursori: temperatura, top-p, min-p. La gente li sposta a sensazione.
Con uno troppo basso il modello ripete sempre la stessa frase. Con uno troppo alto comincia a delirare.

Vediamo che cosa toccano.

## Un voto per ogni parola

Dopo "Per colazione mangio..." il modello dà un voto a tutte le parole che conosce. "Pane" prende 5, "cereali" 4,6,
"bulloni" -2. I voti diventano probabilità, e si estrae a sorte.

```mermaid
flowchart LR
    V["ico:ingranaggi Voti"] --> T["ico:regole Temperatura<br/>appiattisce o esalta"]
    T --> F["ico:stop Filtro<br/>taglia la coda"]
    F --> S["Sorteggio"]
    S --> P["ico:documento Parola"]
```

- La **temperatura** divide i voti prima di trasformarli. Sotto 1 il favorito stravince. Sopra 1 le distanze si accorciano, e
  anche gli ultimi hanno una possibilità.
- **Top-p** tiene i favoriti finché insieme arrivano, per esempio, al 90%. Il resto è escluso.
- **Min-p** tiene chi ha almeno, per esempio, un decimo della probabilità del primo.

## Lab

Otto colazioni possibili, tre delle quali assurde. Salvate come `colazione.py`:

```python
import math
import random
from collections import Counter

# Voti grezzi dopo "Per colazione mangio..."
VOTI = {"pane": 5.0, "cereali": 4.6, "frutta": 4.2, "uova": 3.6,
        "pizza": 2.0, "sabbia": -1.0, "martedi": -1.5, "bulloni": -2.0}

def probabilita(temperatura):
    m = max(VOTI.values())
    e = {k: math.exp((v - m) / temperatura) for k, v in VOTI.items()}
    s = sum(e.values())
    return {k: x / s for k, x in e.items()}

def top_p(p, soglia):
    tieni, somma = {}, 0
    for k, x in sorted(p.items(), key=lambda t: -t[1]):
        tieni[k] = x
        somma += x
        if somma >= soglia:
            break
    return tieni

def min_p(p, quota):
    limite = quota * max(p.values())
    return {k: x for k, x in p.items() if x >= limite}

print("temperatura " + "".join(f"{k:>9}" for k in VOTI))
for t in (0.2, 1.0, 2.0, 5.0):
    print(f"{t:11} " + "".join(f"{x:9.1%}" for x in probabilita(t).values()))

ASSURDE = {"sabbia", "martedi", "bulloni"}
print("\n10000 colazioni a temperatura 2:")
p = probabilita(2.0)
for nome, q in [("nessun filtro", p), ("top-p 0.9", top_p(p, 0.9)),
                ("min-p 0.1", min_p(p, 0.1))]:
    c = Counter(random.Random(1).choices(list(q), q.values(), k=10000))
    print(f"  {nome:14} parole possibili {len(q)}, "
          f"assurde {sum(c[a] for a in ASSURDE)}")
```

Eseguitelo con `python3 colazione.py`:

```text
temperatura      pane  cereali   frutta     uova    pizza   sabbia  martedi  bulloni
        0.2     86.6%    11.7%     1.6%     0.1%     0.0%     0.0%     0.0%     0.0%
        1.0     41.3%    27.7%    18.6%    10.2%     2.1%     0.1%     0.1%     0.0%
        2.0     30.1%    24.6%    20.1%    14.9%     6.7%     1.5%     1.2%     0.9%
        5.0     20.4%    18.8%    17.4%    15.4%    11.2%     6.1%     5.6%     5.0%

10000 colazioni a temperatura 2:
  nessun filtro  parole possibili 8, assurde 379
  top-p 0.9      parole possibili 5, assurde 0
  min-p 0.1      parole possibili 5, assurde 0
```

Leggete la tabella in verticale. A 0,2 il pane vince quasi sempre. A 1 c'è varietà sensata. A 5 i bulloni arrivano al
**5%**.

E a temperatura 2, senza filtri, 379 colazioni su 10.000 sono assurde. Sembra poco, ma un testo di trecento parole ne
conterrebbe una decina. Con uno qualunque dei due filtri si scende a **zero**, e restano cinque alternative vere.

È la lezione pratica: la temperatura decide quanta varietà volete, il filtro impedisce alla coda di rovinare tutto.

## Perché esiste min-p, se c'è top-p

Quando il modello è **sicuro**, top-p può comunque trascinarsi dietro parole improbabili per raggiungere la sua quota.
Quando è **incerto** e cento parole sono ugualmente buone, può tagliarne di valide. Min-p si adatta da solo, perché misura
tutto rispetto al primo.

Un punto di partenza ragionevole:

- codice, dati, agenti: temperatura bassa, tra 0 e 0,3;
- testi e idee: tra 0,7 e 1, con min-p intorno a 0,05;
- alcuni modelli hanno valori consigliati da chi li ha creati: cominciate da quelli.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> A temperatura zero la risposta è sempre identica?</summary>
<p>Quasi. Si prende sempre la parola col voto più alto, quindi il sorteggio sparisce. Però piccole differenze di
arrotondamento, che dipendono dall'hardware e da quante richieste vengono elaborate insieme, a volte ribaltano un pareggio. Da
lì il testo prende un'altra strada.</p>
</details>
{{< /rawhtml >}}

## Conclusione

La temperatura non misura la creatività: misura quanto si dà retta ai voti. Le idee stanno già nel modello, il sorteggio
decide solo quanto lontano andare a pescarle.

Fin qui il modello ha parlato con una persona sola. Nel [prossimo capitolo]({{< relref "post/locale-dieci-persone" >}}) arriva tutta la famiglia, e bisogna organizzare la coda.

La mappa completa è nella
[pagina della serie]({{< relref "post/modello-in-locale-la-serie" >}}).
