---
title: "Agents at home: the series"
description: "Building an AI agent from scratch, one piece at a time, in pure Python: loop, memory, tools, sandbox, and final grading."
slug: "agenti-in-casa-la-serie"
date: 2026-12-24T08:00:00+01:00
lastmod: 2026-12-24T08:00:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "Python"
    - "LLM"
keywords:
    - "AI agents"
    - "local agents"
    - "Python"
image: "cover-en.jpg"
toc: true
---

## Why this series

"Agent" is the word of the year, and it almost always comes attached to a product someone wants to sell you. Underneath, it is a twenty-line loop.

In this series we build it, one piece per chapter. By the end you will know what happens when an agent runs, where it gets stuck, and how much power it makes sense to give it.

```mermaid
flowchart LR
    U["ico:utente You"] --> C["ico:ingranaggi Loop<br/>ch. 1, 7, 8"]
    C --> S["ico:terminale Tools<br/>ch. 2, 5, 6, 9"]
    C --> M["ico:database Memory and search<br/>ch. 3, 4"]
    C --> V["ico:lente Grade<br/>ch. 10"]
```

## The chapters

- 01 - [An agent is a while loop]({{< relref "post/agente-ciclo" >}})
- 02 - [Forcing a model to write valid JSON]({{< relref "post/agente-json-valido" >}})
- 03 - [The agent that forgot the rule]({{< relref "post/agente-memoria" >}})
- 04 - [Letting a model read your own notes]({{< relref "post/agente-cercare-appunti" >}})
- 05 - [MCP: one plug for every tool]({{< relref "post/agente-mcp" >}})
- 06 - [Giving an agent a terminal, inside a cage]({{< relref "post/agente-gabbia" >}})
- 07 - [95% accurate, wrong almost every time]({{< relref "post/agente-decimo-passo" >}})
- 08 - [The agent going in circles]({{< relref "post/agente-in-tondo" >}})
- 09 - [The right edit in the wrong function]({{< relref "post/agente-modificare-file" >}})
- 10 - [How to grade an agent]({{< relref "post/agente-voto" >}})

## How to run them

All you need is Python 3.11 or newer. In place of the model there is almost always a fake function of a few lines: that way the programs start immediately, always give the same output, and you can read the mechanism clearly. Chapter 6 requires Linux with `bwrap`.

The outputs in the articles come from real runs.

To run a real model, see [A model on your PC]({{< relref "post/modello-in-locale-la-serie" >}}).
