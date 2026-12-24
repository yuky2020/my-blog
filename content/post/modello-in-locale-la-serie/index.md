---
title: "Un modello sul tuo PC: la serie"
description: "Quanta memoria serve, perché va piano, che cosa c'è nel file: dieci capitoli per capire i modelli in locale prima di comprare una scheda video."
slug: "modello-in-locale-la-serie"
date: 2026-12-24T08:01:00+01:00
lastmod: 2026-12-24T08:01:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Hardware"
    - "Python"
keywords:
    - "LLM in locale"
    - "modelli in locale"
    - "GGUF"
    - "quantizzazione"
image: "cover.png"
toc: true
---

## Perché questa serie

Far girare un modello sul proprio computer oggi richiede un comando. Capire perché non parte, perché striscia o perché il
contesto è così corto richiede qualche idea in più.

Questa serie dà le idee, con i conti fatti. Nessuna classifica di modelli: invecchiano in un mese. Le divisioni restano.

```mermaid
flowchart LR
    F["ico:disco Il file<br/>cap. 1, 2, 5"] --> V["ico:orologio La velocità<br/>cap. 3, 4, 6, 7"]
    V --> P["ico:documento Le parole<br/>cap. 8"]
    P --> C["ico:utente L'uso in casa<br/>cap. 9, 10"]
```

## I capitoli

- 01 — [Ci sta nella mia scheda video?]({{< relref "post/locale-quanta-memoria" >}})
- 02 — [Togliere tre quarti di un modello senza romperlo]({{< relref "post/locale-quattro-bit" >}})
- 03 — [Non è la GPU a essere lenta, è la memoria]({{< relref "post/locale-velocita-memoria" >}})
- 04 — [Gli appunti che un modello prende mentre vi legge]({{< relref "post/locale-cache-kv" >}})
- 05 — [Che cosa c'è dentro un file GGUF]({{< relref "post/locale-dentro-gguf" >}})
- 06 — [Due modelli vanno più veloci di uno]({{< relref "post/locale-due-modelli" >}})
- 07 — [Ventisei miliardi di parametri, otto alla volta]({{< relref "post/locale-esperti" >}})
- 08 — [Pane, cereali o bulloni: la manopola della temperatura]({{< relref "post/locale-temperatura" >}})
- 09 — [Dieci persone, una sola scheda video]({{< relref "post/locale-dieci-persone" >}})
- 10 — [Conviene davvero far girare un modello in casa?]({{< relref "post/locale-conviene" >}})

## Come provarli

Serve solo Python 3.11 o successivo. Non bisogna scaricare nessun modello: i programmi fanno conti e simulazioni in miniatura.
I tempi misurati cambiano da un computer all'altro, e gli articoli dicono quando.

Gli output negli articoli vengono da esecuzioni vere.

Per vedere che cosa succede dentro il modello c'è [LLM smontati]({{< relref "post/llm-smontati-la-serie" >}}).
