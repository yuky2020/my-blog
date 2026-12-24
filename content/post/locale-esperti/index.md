---
title: "Ventisei miliardi di parametri, otto alla volta"
description: "I modelli a esperti occupano molta memoria e ne leggono poca. Ecco perché alcuni giganti girano bene su computer normali."
slug: "locale-esperti"
date: 2026-12-24T08:36:00+01:00
lastmod: 2026-12-24T08:36:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Architetture"
    - "Python"
keywords:
    - "mixture of experts"
    - "MoE"
    - "modelli sparsi"
    - "inferenza locale"
image: "cover.png"
toc: true
links:
  - title: "Mixtral of Experts"
    description: "Un modello aperto con otto esperti, descritto nel dettaglio."
    website: https://arxiv.org/abs/2401.04088
---

## Il problema: svegliare tutti per ogni parola

In un modello tradizionale ogni token attraversa ogni parametro. Anche per scrivere "il". È un ospedale in cui, per un
raffreddore, si convocano cardiologo, ortopedico e chirurgo.

Sappiamo già che la velocità dipende da quanti byte si leggono per ogni token. Allora la domanda diventa: si può avere un
modello grande **leggendone solo una parte**?

## Il portiere

In un modello a esperti, *mixture of experts*, dentro ogni strato ci sono tante piccole reti in parallelo. Davanti c'è un
portiere: guarda il token, dà un voto a ogni esperto, ne chiama due e mescola le loro risposte.

```mermaid
flowchart LR
    T["ico:no Token"] --> P["ico:regole Portiere"]
    P -- "65%" --> E4["ico:ingranaggi Esperto 4"]
    P -- "35%" --> E6["ico:ingranaggi Esperto 6"]
    P -.-> E1["Gli altri sei<br/>dormono"]
    E4 --> S["Somma pesata"]
    E6 --> S
```

Il nome inganna. Non c'è un esperto di storia e uno di cucina. Le specialità nascono durante l'addestramento e spesso non
hanno un significato riconoscibile.

## Lab

Otto esperti, due scelti a ogni token. Poi il conto della memoria per un modello inventato. Salvate come `esperti.py`:

```python
import math
import random
from collections import Counter

rng = random.Random(5)
ESPERTI, SCELTI, DIM = 8, 2, 16
porta = [[rng.gauss(0, 1) for _ in range(DIM)] for _ in range(ESPERTI)]

def instrada(x):
    """Il portiere da' un voto a ogni esperto e ne chiama due."""
    v = [sum(a * b for a, b in zip(r, x)) for r in porta]
    migliori = sorted(range(ESPERTI), key=lambda i: -v[i])[:SCELTI]
    e = [math.exp(v[i] - v[migliori[0]]) for i in migliori]
    return [(i, x / sum(e)) for i, x in zip(migliori, e)]

chiamate = Counter()
for n in range(10000):
    x = [rng.gauss(0, 1) for _ in range(DIM)]
    scelta = instrada(x)
    if n < 3:
        print(f"token {n}:", ", ".join(f"esperto {i} ({p:.0%})" for i, p in scelta))
    chiamate.update(i for i, _ in scelta)

print("\nlavoro per esperto:", [f"{chiamate[i] / 10000:.0%}" for i in range(ESPERTI)])

COMUNE, PER_ESPERTO = 2.0, 3.0                      # miliardi di parametri
tutti = COMUNE + ESPERTI * PER_ESPERTO
usati = COMUNE + SCELTI * PER_ESPERTO
gb = 0.56                                          # byte per parametro a 4,5 bit
print(f"in memoria:      {tutti:.0f} miliardi, {tutti * gb:.1f} GB")
print(f"letti per token:  {usati:.0f} miliardi, {usati * gb:.1f} GB")
print(f"a 90 GB/s: {90 / (tutti * gb):.0f} token/s se fosse denso, "
      f"{90 / (usati * gb):.0f} con gli esperti")
```

Eseguitelo con `python3 esperti.py`:

```text
token 0: esperto 4 (65%), esperto 6 (35%)
token 1: esperto 0 (99%), esperto 7 (1%)
token 2: esperto 5 (90%), esperto 1 (10%)

lavoro per esperto: ['26%', '23%', '28%', '20%', '26%', '26%', '26%', '25%']
in memoria:      26 miliardi, 14.6 GB
letti per token:  8 miliardi, 4.5 GB
a 90 GB/s: 6 token/s se fosse denso, 20 con gli esperti
```

Ecco la particolarità in due righe. **In memoria** servono 14,6 GB, perché non si sa chi verrà chiamato. **Per ogni token**
se ne leggono 4,5. Sulla stessa RAM si passa da un tetto di 6 a uno di 20 token al secondo.

Nel nome di questi modelli trovate spesso i due numeri: i parametri totali e quelli attivi. Il primo dice se ci sta, il
secondo dice quanto corre.

## A chi conviene

È il disegno ideale per chi ha **tanta memoria e non velocissima**: un computer con memoria unificata, o un PC con molta RAM e
una scheda modesta. Molti programmi permettono di tenere sulla scheda la parte che serve sempre, e gli esperti nella RAM.

Chi invece ha una scheda veloce ma piccola di solito sta meglio con un modello tradizionale che ci entri tutto.

## Il lavoro sbilanciato

Guardate la riga del lavoro: tutti gli esperti stanno tra il 20 e il 28%. È un caso fortunato, perché i nostri dati sono
casuali. Durante un addestramento vero, il portiere tende a chiamare sempre gli stessi, che così diventano più bravi e
vengono chiamati ancora di più. Gli altri restano ignoranti. Servono correzioni apposite per distribuire il lavoro.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Un modello da 26 miliardi con 8 attivi vale come uno da 26 o come uno da 8?</summary>
<p>Di solito sta in mezzo: più bravo di uno tradizionale da 8, meno di uno da 26 altrettanto curato. Come sempre, decide la
prova sui vostri compiti.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Grande in magazzino, piccolo al lavoro. Una volta separati i due numeri, i cataloghi dei modelli diventano leggibili.

Finora abbiamo parlato di quanto in fretta esce una parola. Nel [prossimo capitolo]({{< relref "post/locale-temperatura" >}}) guardiamo **quale** parola esce, e quella manopola
chiamata temperatura.

La mappa completa è nella
[pagina della serie]({{< relref "post/modello-in-locale-la-serie" >}}).
