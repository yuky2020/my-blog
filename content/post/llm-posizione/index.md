---
title: "Cane morde uomo, uomo morde cane"
description: "Per l'attenzione l'ordine delle parole non esiste. La soluzione usata da molti modelli moderni è far ruotare ogni parola come la lancetta di un orologio."
slug: "llm-posizione"
date: 2026-12-24T08:32:00+01:00
lastmod: 2026-12-24T08:32:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Attention"
    - "Python"
keywords:
    - "RoPE"
    - "positional encoding"
    - "embedding rotazionali"
    - "contesto lungo"
image: "cover.png"
toc: true
links:
  - title: "RoFormer"
    description: "L'articolo che ha introdotto le rotazioni."
    website: https://arxiv.org/abs/2104.09864
---

## Il problema: un sacchetto di parole

L'attenzione confronta parole a coppie e somma. La somma non ha un ordine: mescolate la frase, e il risultato è identico. Per lei una
frase è un sacchetto.

Bisogna quindi scrivere la posizione **dentro** le parole. La prima idea è aggiungere un numero: parola 1, parola 2, parola 5000. Funziona,
ma male. Quello che conta quasi sempre non è "sono la numero 5000", ma "**sono subito dopo di te**".

## Le lancette

L'idea elegante si chiama **RoPE**, *rotary position embedding*. Si prendono i numeri di una parola a coppie. Ogni coppia è una freccia su
un foglio, e la si fa ruotare di un angolo proporzionale alla posizione.

```mermaid
flowchart LR
    P["Parola in posizione 101"] --> A["ico:orologio Coppia 1: gira in fretta<br/>come i secondi"]
    P --> B["ico:orologio Coppia 2: più piano<br/>come i minuti"]
    P --> C["ico:orologio Coppia 3: pianissimo<br/>come le ore"]
    A --> V["ico:lente Confronto<br/>conta solo la differenza"]
    B --> V
    C --> V
```

Quando si confrontano due frecce conta solo **l'angolo tra loro**. Se tutte e due sono girate di altri cento passi, l'angolo non cambia. La
distanza resta, la posizione assoluta sparisce.

Servono più velocità per lo stesso motivo per cui un orologio ha più lancette. Quella dei secondi distingue bene i vicini, ma dopo un minuto
torna al punto di partenza.

## Lab

Due parole con numeri qualunque, messe in posti diversi. Salvate come `lancette.py`:

```python
import math

DIM = 8

def gira(v, posizione):
    """Ruota ogni coppia di numeri: le prime in fretta, le ultime piano."""
    r = []
    for i in range(0, DIM, 2):
        a = posizione / 10000 ** (i / DIM)
        x, y = v[i], v[i + 1]
        r += [x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)]
    return r

def voto(a, b):
    return sum(x * y for x, y in zip(a, b))

cane = [1.0, 0.2, 0.8, -0.1, 0.9, 0.3, 0.7, 0.1]
morde = [0.9, 0.1, 1.0, 0.2, 0.7, 0.4, 0.8, 0.0]

print("senza posizione, 'cane' e 'morde':", round(voto(cane, morde), 3), "ovunque siano\n")
print("posizioni        distanza   voto")
for p, q in [(1, 2), (2, 1), (101, 102), (5001, 5002), (1, 5), (101, 105), (1, 50)]:
    print(f"{p:5} e {q:5}   {q - p:8}   {voto(gira(cane, p), gira(morde, q)):.3f}")
```

Eseguitelo con `python3 lancette.py`:

```text
senza posizione, 'cane' e 'morde': 3.01 ovunque siano

posizioni        distanza   voto
    1 e     2          1   2.623
    2 e     1         -1   2.543
  101 e   102          1   2.623
 5001 e  5002          1   2.623
    1 e     5          4   1.259
  101 e   105          4   1.259
    1 e    50         49   1.756
```

Le posizioni 1 e 2, 101 e 102, 5001 e 5002 danno lo stesso voto: **2,623**. Il modello riconosce "subito dopo" ovunque capiti.

Scambiando l'ordine, da "1 e 2" a "2 e 1", il voto cambia: 2,543. Cane e morde non sono più intercambiabili.

Una cosa invece non è vera, ed è facile crederlo: che il voto cali sempre con la distanza. A 49 passi è più alto che a 4, perché le lancette
girano. La rotazione dice **quanto** sono lontane due parole. Se la distanza conti, e come, lo decide l'addestramento.

## Allungare il contesto

Se un modello è stato addestrato con testi da ottomila parole, a sessantamila le lancette lente raggiungono angoli mai visti, e il modello si
confonde. Un rimedio diffuso è **rallentare** le lancette: gli angoli tornano in una zona conosciuta, e con un po' di addestramento in più il
contesto si allunga.

È il motivo per cui certi modelli dichiarano finestre enormi ma danno il meglio su lunghezze più modeste.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Le parole a metà di un testo lungo vengono davvero ignorate?</summary>
<p>È un effetto osservato in diversi studi: inizio e fine si ricordano meglio del centro. Dipende molto dal modello e dal compito, e i più
recenti ne soffrono meno. Mettere la richiesta importante in fondo resta comunque una buona abitudine.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un buon modo di rappresentare qualcosa rende facili le domande che farete più spesso. Qui la domanda è "quanto sei lontano?", e una rotazione
risponde da sola.

I pezzi ci sono tutti. Ma come si misura se un modello linguistico è bravo? Nel [prossimo capitolo]({{< relref "post/llm-comprimere" >}}) la risposta arriva da un programma per comprimere file.

La mappa completa è nella
[pagina della serie]({{< relref "post/llm-smontati-la-serie" >}}).
