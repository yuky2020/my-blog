---
title: "LLM smontati: la serie"
description: "Dai pezzi di parola all'attenzione: i dieci ingranaggi di un modello linguistico, ricostruiti in miniatura e senza librerie."
slug: "llm-smontati-la-serie"
date: 2026-12-24T08:02:00+01:00
lastmod: 2026-12-24T08:02:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Python"
    - "Reti neurali"
keywords:
    - "come funziona un LLM"
    - "transformer"
    - "attention"
    - "Python"
image: "cover.png"
toc: true
---

## Perché questa serie

Dei modelli linguistici si dice che sono solo statistica, oppure che pensano. Le due frasi hanno lo stesso difetto: evitano di
guardare dentro.

Qui si guarda. Ogni capitolo prende un ingranaggio, lo rifà in poche righe e mostra che cosa risolve e che cosa no. Non serve la
matematica dell'università: bastano moltiplicazioni, somme e un po' di pazienza.

```mermaid
flowchart LR
    T["ico:documento Testo<br/>cap. 1, 2"] --> E["ico:globo Mappa<br/>cap. 4"]
    E --> A["ico:lente Attenzione<br/>cap. 5, 6"]
    A --> P["ico:ok Prossima parola<br/>cap. 7, 10"]
    P -- "errore" --> G["ico:ingranaggi Addestramento<br/>cap. 3, 8, 9"]
    G --> E
```

## I capitoli

- 01 — [Perché un modello non sa contare le lettere]({{< relref "post/llm-tokenizer" >}})
- 02 — [Un modello linguistico in dieci righe]({{< relref "post/llm-indovinare" >}})
- 03 — [Nove manopole che si regolano da sole]({{< relref "post/llm-imparare" >}})
- 04 — [Dove abita la parola "gatto"]({{< relref "post/llm-parole-mappa" >}})
- 05 — [A chi si riferisce "esso"?]({{< relref "post/llm-attenzione" >}})
- 06 — [Cane morde uomo, uomo morde cane]({{< relref "post/llm-posizione" >}})
- 07 — [Indovinare è comprimere]({{< relref "post/llm-comprimere" >}})
- 08 — [Insegnare un mestiere cambiando l'1% dei numeri]({{< relref "post/llm-lora" >}})
- 09 — [Il maestro che dice "59% gatto"]({{< relref "post/llm-distillazione" >}})
- 10 — [Perché un modello inventa invece di dire "non lo so"]({{< relref "post/llm-inventa" >}})

## Come provarli

Serve solo Python 3.11 o successivo, senza installare nulla. I modelli sono minuscoli, e ogni capitolo dice che cosa cambia in
quelli veri. I primi sei conviene leggerli in ordine.

Gli output negli articoli vengono da esecuzioni vere.

Per usarli sul proprio computer c'è [Un modello sul tuo PC]({{< relref "post/modello-in-locale-la-serie" >}}).
