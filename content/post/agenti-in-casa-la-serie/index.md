---
title: "Agenti in casa: la serie"
description: "Costruire un agente AI da zero, un pezzo alla volta, in Python puro: ciclo, memoria, strumenti, gabbia e voto finale."
slug: "agenti-in-casa-la-serie"
date: 2026-12-24T08:00:00+01:00
lastmod: 2026-12-24T08:00:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "Python"
    - "LLM"
keywords:
    - "agenti AI"
    - "agenti in locale"
    - "Python"
image: "cover.png"
toc: true
---

## Perché questa serie

"Agente" è la parola dell'anno, e quasi sempre arriva insieme a un prodotto da comprare. Sotto c'è un ciclo di venti righe.

In questa serie lo costruiamo, un pezzo per capitolo. Alla fine sapete che cosa succede quando un agente lavora, dove si inceppa e
quanto potere conviene dargli.

```mermaid
flowchart LR
    U["ico:utente Voi"] --> C["ico:ingranaggi Ciclo<br/>cap. 1, 7, 8"]
    C --> S["ico:terminale Strumenti<br/>cap. 2, 5, 6, 9"]
    C --> M["ico:database Memoria e ricerca<br/>cap. 3, 4"]
    C --> V["ico:lente Voto<br/>cap. 10"]
```

## I capitoli

- 01 — [Un agente è un ciclo while]({{< relref "post/agente-ciclo" >}})
- 02 — [Costringere un modello a scrivere JSON valido]({{< relref "post/agente-json-valido" >}})
- 03 — [L'agente che si è dimenticato la regola]({{< relref "post/agente-memoria" >}})
- 04 — [Far leggere i propri appunti a un modello]({{< relref "post/agente-cercare-appunti" >}})
- 05 — [MCP: una presa sola per tutti gli strumenti]({{< relref "post/agente-mcp" >}})
- 06 — [Dare il terminale a un agente, dentro una gabbia]({{< relref "post/agente-gabbia" >}})
- 07 — [Bravo al 95%, sbagliato quasi sempre]({{< relref "post/agente-decimo-passo" >}})
- 08 — [L'agente che gira in tondo]({{< relref "post/agente-in-tondo" >}})
- 09 — [La modifica giusta nella funzione sbagliata]({{< relref "post/agente-modificare-file" >}})
- 10 — [Come si dà un voto a un agente]({{< relref "post/agente-voto" >}})

## Come provarli

Serve solo Python 3.11 o successivo. Al posto del modello c'è quasi sempre una funzione finta di poche righe: così i programmi
partono subito, danno sempre lo stesso risultato e si legge il meccanismo. Il capitolo 6 richiede Linux con `bwrap`.

Gli output negli articoli vengono da esecuzioni vere.

Per far girare un modello vero c'è [Un modello sul tuo PC]({{< relref "post/modello-in-locale-la-serie" >}}).
