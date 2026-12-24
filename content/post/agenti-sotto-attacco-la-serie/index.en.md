---
title: "Agents under attack: the series"
description: "Ten ways an AI agent gets tricked, and the defenses that hold even when the model falls for it."
slug: "agenti-sotto-attacco-la-serie"
date: 2026-12-24T08:03:00+01:00
lastmod: 2026-12-24T08:03:00+01:00
categories:
    - Security
tags:
    - "Agents"
    - "Python"
    - "Prompt injection"
keywords:
    - "AI agent security"
    - "prompt injection"
    - "MCP"
image: "cover-en.jpg"
toc: true
---

## Why this series

An agent reads email, opens web pages, and runs commands. Anyone who can write something to it can try to give it orders.

One idea runs through the whole series: **assume it will get tricked sooner or later**, and design the rest so that nothing serious happens when it does.

```mermaid
flowchart LR
    E["ico:attaccante Hostile text<br/>ch. 1, 3, 6"] --> A["ico:ingranaggi Agent"]
    S["ico:pacchetto Tools and libraries<br/>ch. 4, 7"] --> A
    M["ico:database Memory<br/>ch. 8"] --> A
    A --> D["ico:scudo Defenses<br/>ch. 2, 5, 9, 10"]
    style E fill:#fde2e4,stroke:#e63946
```

## The chapters

- 01 - [The recipe that gave orders to the computer]({{< relref "post/attacco-prompt-injection" >}})
- 02 - [Three harmless powers that steal everything together]({{< relref "post/attacco-tre-ingredienti" >}})
- 03 - [The image that walks off with the secret]({{< relref "post/attacco-immagine" >}})
- 04 - [The tool that changed on Tuesday]({{< relref "post/attacco-strumento-cambia" >}})
- 05 - [Bruno, the agent, and the payroll folder]({{< relref "post/attacco-delega" >}})
- 06 - [The message only the model can read]({{< relref "post/attacco-invisibile" >}})
- 07 - [The package that only existed in the model's head]({{< relref "post/attacco-pacchetti-inventati" >}})
- 08 - [A memory that is not yours]({{< relref "post/attacco-memoria" >}})
- 09 - [Ok, ok, ok, ok]({{< relref "post/attacco-ok-ok-ok" >}})
- 10 - [Data that remembers where it came from]({{< relref "post/attacco-etichette" >}})

## How to run them

All you need is Python 3.11 or newer. Victims, sites, and secrets are fake, and no program touches the network. The goal is to build defenses: only test these ideas on your own systems or with authorization.

The outputs in the articles come from real runs.

To build the agent you are defending, see [Agents at home]({{< relref "post/agenti-in-casa-la-serie" >}}).
