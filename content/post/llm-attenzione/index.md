---
title: "A chi si riferisce \"esso\"?"
description: "Il meccanismo che ha cambiato tutto è una media pesata: ogni parola guarda le altre e decide a chi dare retta. Calcolato a mano su nove parole."
slug: "llm-attenzione"
date: 2026-12-24T08:27:00+01:00
lastmod: 2026-12-24T08:27:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Attention"
    - "Python"
keywords:
    - "attention"
    - "transformer"
    - "self-attention"
    - "softmax"
image: "cover.png"
toc: true
links:
  - title: "Attention Is All You Need"
    description: "L'articolo del 2017 da cui discende tutto."
    website: https://arxiv.org/abs/1706.03762
---

## Il problema: una parola vuota

"Il gatto non sale sul divano perché esso è stanco."
"Il gatto non sale sul divano perché esso è troppo alto."

Chi è "esso"? Nella prima il gatto, nella seconda il divano. Lo capite al volo, eppure la parola è la stessa. Il suo significato non sta
in lei: sta **nelle altre**.

## Domanda, chiave, valore

L'attenzione permette a ogni parola di andare a prendere quello che le manca. Funziona come una ricerca in biblioteca:

- la parola formula una **domanda**: "cerco un animale";
- ogni altra parola espone una **chiave**, come il dorso di un libro: "io sono un animale";
- il confronto tra domanda e chiave dà un voto;
- i voti diventano percentuali, e con quelle si mescolano i **valori**, cioè i contenuti.

```mermaid
flowchart LR
    E["esso<br/>cerco un animale"] -- "72%" --> G["gatto"]
    E -- "4%" --> D["divano"]
    E -- "4%" --> A["ogni altra parola"]
    G --> N["ico:ok esso, aggiornato:<br/>ora sa di gatto"]
    D --> N
    A --> N
```

Alla fine "esso" non è più una parola vuota. È diventato una miscela, fatta soprattutto di gatto.

## Lab

Nove parole, con quattro caratteristiche scelte a mano. Salvate come `attenzione.py`:

```python
import math

# Ogni parola: [e' un animale, e' un mobile, e' un pronome, e' stanco]
FRASE = [("il", [0, 0, 0, 0]), ("gatto", [3, 0, 0, 0]), ("non", [0, 0, 0, 0]),
         ("sale", [0, 0, 0, 0]), ("sul", [0, 0, 0, 0]), ("divano", [0, 3, 0, 0]),
         ("perche'", [0, 0, 0, 0]), ("esso", [0, 0, 3, 0]), ("e'", [0, 0, 0, 0])]

def softmax(v):
    m = max(v)
    e = [math.exp(x - m) for x in v]
    return [x / sum(e) for x in e]

def attenzione(domanda, frase, dim=4):
    voti = [sum(a * b for a, b in zip(domanda, v)) / math.sqrt(dim)
            for _, v in frase]
    pesi = softmax(voti)
    nuovo = [sum(p * v[i] for p, (_, v) in zip(pesi, frase)) for i in range(dim)]
    return pesi, nuovo

def mostra(titolo, domanda):
    pesi, nuovo = attenzione(domanda, FRASE)
    print(titolo)
    for (parola, _), p in zip(FRASE, pesi):
        print(f"  {parola:8} {p:4.0%} {'#' * round(p * 40)}")
    print("  'esso' ora vale", [round(x, 1) for x in nuovo], "\n")

mostra("...esso e' stanco: cerco un animale", [2, 0, 0, 0])
mostra("...esso e' troppo alto: cerco un mobile", [0, 2, 0, 0])

for n in (1000, 10000, 100000):
    print(f"{n:7} token -> {n * n:15,} confronti".replace(",", "."))
```

Eseguitelo con `python3 attenzione.py`:

```text
...esso e' stanco: cerco un animale
  il         4% #
  gatto     72% #############################
  non        4% #
  sale       4% #
  sul        4% #
  divano     4% #
  perche'    4% #
  esso       4% #
  e'         4% #
  'esso' ora vale [2.1, 0.1, 0.1, 0.0] 

...esso e' troppo alto: cerco un mobile
  il         4% #
  gatto      4% #
  non        4% #
  sale       4% #
  sul        4% #
  divano    72% #############################
  perche'    4% #
  esso       4% #
  e'         4% #
  'esso' ora vale [0.1, 2.1, 0.1, 0.0] 

   1000 token ->       1.000.000 confronti
  10000 token ->     100.000.000 confronti
 100000 token ->  10.000.000.000 confronti
```

Stessa frase, due domande diverse, due risposte diverse. E tutto il meccanismo è una moltiplicazione, una somma e una divisione.

La semplificazione è grossa, e va detta: le caratteristiche e la domanda le abbiamo **scritte noi**. In un modello vero nascono
dall'addestramento, e la domanda dipende dalla parola stessa e dalle parole che ha già guardato. Inoltre il lavoro si ripete con molte
"teste" in parallelo, per decine di strati. Una segue i pronomi, un'altra le virgolette aperte, molte fanno cose che non sappiamo
nominare.

## Il conto da pagare

Ogni parola guarda tutte le altre. Le ultime righe mostrano che cosa significa: con dieci volte più testo, **cento volte** più confronti.
Per questo un contesto lungo costa caro, e per questo tanta ricerca cerca scorciatoie: guardare solo i vicini, saltare, comprimere.

Quando il modello **scrive**, c'è anche una regola in più: ogni parola può guardare solo indietro. Altrimenti, durante l'addestramento,
sbircerebbe la risposta.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Le percentuali di attenzione spiegano perché il modello ha detto una cosa?</summary>
<p>Sono un indizio, non una spiegazione. Mostrano dove ha guardato una testa in uno strato, ma il risultato viene da centinaia di
passaggi. Conviene diffidare delle mappe colorate presentate come "il ragionamento del modello".</p>
</details>
{{< /rawhtml >}}

## Conclusione

L'attenzione non è consapevolezza, malgrado il nome. È un modo efficiente per lasciare che ogni parola scelga da chi farsi influenzare.

C'è un buco, però. In tutto il calcolo non abbiamo mai usato **l'ordine** delle parole. "Il cane morde l'uomo" e "l'uomo morde il cane"
darebbero gli stessi numeri. Ci pensa il [prossimo capitolo]({{< relref "post/llm-posizione" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/llm-smontati-la-serie" >}}).
