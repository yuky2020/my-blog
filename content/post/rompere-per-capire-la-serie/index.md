---
title: "Si rompe così: la serie"
description: "Sei errori che sembrano innocui, sfruttati fino in fondo con poche righe di Python. Mappa dei capitoli e istruzioni per provarli."
slug: "rompere-per-capire-la-serie"
date: 2026-12-23T18:00:00+01:00
lastmod: 2026-12-23T18:00:00+01:00
categories:
    - Security
tags:
    - Python
    - Cryptography
keywords:
    - attacchi crittografici
    - laboratorio sicurezza
    - Python
image: "cover.png"
toc: true
---

## Perché questa serie

"Non riusare il nonce". "Confronta i segreti a tempo costante". "Non usare `random` per i token". Sono regole
giuste, e si dimenticano in fretta, perché quasi nessuno ha visto che cosa succede quando si violano.

Qui lo si vede. Ogni capitolo prende un errore che sembra innocuo, lo mette in un programma minuscolo e lo
sfrutta fino in fondo. Alla fine c'è una chiave rubata, un cookie letto o un codice previsto.

## Che forma ha un attacco

I sei capitoli si somigliano più di quanto sembri. L'attaccante non rompe mai l'algoritmo. Osserva un
dettaglio che nessuno considerava un'informazione.

```mermaid
flowchart LR
    A["ico:attaccante Attaccante"] -- "domanda" --> S["ico:server Programma<br/>con un segreto"]
    S -- "risposta innocua" --> A
    S -. "un sì, una lunghezza,<br/>un tempo" .-> I["ico:lente Indizio"]
    I -- "ripetuto mille volte" --> K["ico:chiave Segreto"]
    style I fill:#fde2e4,stroke:#e63946
```

## I capitoli

- 01 — [Prevedere il prossimo codice: 624 numeri e il caso è finito]({{< relref "post/rompere-numeri-casuali" >}})
- 02 — [Due firme, una chiave privata]({{< relref "post/rompere-ecdsa-nonce" >}})
- 03 — [Leggere un cookie cifrato chiedendo solo sì o no]({{< relref "post/rompere-padding-oracle" >}})
- 04 — [La lunghezza che tradisce il segreto]({{< relref "post/rompere-compressione" >}})
- 05 — [Rubare un token con il cronometro]({{< relref "post/rompere-cronometro" >}})
- 06 — [Due nomi identici che non sono uguali]({{< relref "post/rompere-unicode-sosia" >}})

Si leggono in qualsiasi ordine.

## Come provarli

Serve solo Python 3.11 o successivo, senza installare nulla. Ogni programma contiene sia la vittima sia
l'attaccante, gira in locale e non tocca la rete. Gli output negli articoli vengono da esecuzioni vere: i
vostri avranno segreti diversi, perché vengono generati ogni volta.

La vittima è sempre un giocattolo, e ogni capitolo dice che cosa è stato semplificato. Su sistemi non vostri
queste prove richiedono un'autorizzazione.

Per la teoria c'è la serie [Crittografia applicata]({{< relref "post/crittografia-applicata-la-serie" >}}).
