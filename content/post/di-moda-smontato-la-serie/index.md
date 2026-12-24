---
title: "Di moda, smontato: la serie"
description: "Passkey, WebAssembly, database vettoriali, Rust, prove a conoscenza zero: dieci parole di moda ridotte a un programma che si legge in cinque minuti."
slug: "di-moda-smontato-la-serie"
date: 2026-12-24T08:04:00+01:00
lastmod: 2026-12-24T08:04:00+01:00
categories:
    - Software
tags:
    - "Python"
    - "Software"
keywords:
    - "passkey"
    - "WebAssembly"
    - "database vettoriali"
    - "CRDT"
    - "zero-knowledge"
image: "cover.png"
toc: true
---

## Perché questa serie

Ogni anno arrivano parole che tutti usano e pochi spiegano. Di solito dietro c'è un'idea semplice, coperta da molto marketing.

Il metodo qui è sempre lo stesso: qual è il problema, qual è l'idea, un programma piccolo che la dimostra, e quando **non** serve.

```mermaid
flowchart TB
    M["ico:lente Dieci parole di moda"] --> I["ico:utente Identità e prove<br/>cap. 1, 8, 9, 10"]
    M --> D["ico:database Dati<br/>cap. 2, 4, 6"]
    M --> P["ico:ingranaggi Programmi<br/>cap. 3, 5, 7"]
```

## I capitoli

- 01 — [Una password che non si può raccontare a nessuno]({{< relref "post/moda-passkey" >}})
- 02 — [Due telefoni offline e una sola lista della spesa]({{< relref "post/moda-local-first" >}})
- 03 — [Un programma di 44 byte che gira ovunque]({{< relref "post/moda-webassembly" >}})
- 04 — [Trovare quasi tutto guardando quasi niente]({{< relref "post/moda-database-vettoriali" >}})
- 05 — [Il compilatore che fa il bibliotecario]({{< relref "post/moda-rust-prestiti" >}})
- 06 — [Il database che è solo un file]({{< relref "post/moda-sqlite" >}})
- 07 — [Ricominciare dal punto esatto in cui è andata via la corrente]({{< relref "post/moda-esecuzione-durevole" >}})
- 08 — [La firma nascosta tra le parole]({{< relref "post/moda-filigrana" >}})
- 09 — [Maggiorenne sì, data di nascita no]({{< relref "post/moda-wallet" >}})
- 10 — [Dimostrare un segreto senza dirne nemmeno un pezzo]({{< relref "post/moda-conoscenza-zero" >}})

## Come provarli

Serve solo Python 3.11 o successivo. Per il confronto finale del capitolo 3 serve anche Node.js. La crittografia dei laboratori usa
numeri piccoli o chiavi finte: serve a capire, non a proteggere.

Gli output negli articoli vengono da esecuzioni vere.

Per vedere che cosa succede quando queste idee si usano male c'è [Si rompe così]({{< relref "post/rompere-per-capire-la-serie" >}}).
