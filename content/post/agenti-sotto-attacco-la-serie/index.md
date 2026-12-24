---
title: "Agenti sotto attacco: la serie"
description: "Dieci modi in cui un agente AI viene ingannato, e le difese che reggono anche quando il modello ci casca."
slug: "agenti-sotto-attacco-la-serie"
date: 2026-12-24T08:03:00+01:00
lastmod: 2026-12-24T08:03:00+01:00
categories:
    - Security
tags:
    - "Agenti"
    - "Python"
    - "Prompt injection"
keywords:
    - "sicurezza agenti AI"
    - "prompt injection"
    - "MCP"
image: "cover.png"
toc: true
---

## Perché questa serie

Un agente legge la posta, apre pagine web ed esegue comandi. Chiunque possa scrivergli qualcosa può provare a dargli ordini.

L'idea che attraversa tutta la serie è una sola: **dare per scontato che prima o poi si faccia ingannare**, e progettare il resto in modo
che non succeda niente di grave.

```mermaid
flowchart LR
    E["ico:attaccante Testi ostili<br/>cap. 1, 3, 6"] --> A["ico:ingranaggi Agente"]
    S["ico:pacchetto Strumenti e librerie<br/>cap. 4, 7"] --> A
    M["ico:database Memoria<br/>cap. 8"] --> A
    A --> D["ico:scudo Difese<br/>cap. 2, 5, 9, 10"]
    style E fill:#fde2e4,stroke:#e63946
```

## I capitoli

- 01 — [La ricetta che dava ordini al computer]({{< relref "post/attacco-prompt-injection" >}})
- 02 — [Tre poteri innocui che insieme rubano tutto]({{< relref "post/attacco-tre-ingredienti" >}})
- 03 — [L'immagine che porta via il segreto]({{< relref "post/attacco-immagine" >}})
- 04 — [Lo strumento che martedì è cambiato]({{< relref "post/attacco-strumento-cambia" >}})
- 05 — [Bruno, l'agente e la cartella degli stipendi]({{< relref "post/attacco-delega" >}})
- 06 — [Il messaggio che solo il modello legge]({{< relref "post/attacco-invisibile" >}})
- 07 — [Il pacchetto che esisteva solo nella testa del modello]({{< relref "post/attacco-pacchetti-inventati" >}})
- 08 — [Un ricordo che non è vostro]({{< relref "post/attacco-memoria" >}})
- 09 — [Ok, ok, ok, ok]({{< relref "post/attacco-ok-ok-ok" >}})
- 10 — [Il dato che ricorda da dove viene]({{< relref "post/attacco-etichette" >}})

## Come provarli

Serve solo Python 3.11 o successivo. Vittime, siti e segreti sono finti, e nessun programma tocca la rete. Lo scopo è costruire
difese: provate queste idee solo su sistemi vostri o con un'autorizzazione.

Gli output negli articoli vengono da esecuzioni vere.

Per costruire l'agente da difendere c'è [Agenti in casa]({{< relref "post/agenti-in-casa-la-serie" >}}).
