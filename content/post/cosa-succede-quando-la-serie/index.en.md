---
title: "What happens when: the series"
description: "You tap your phone to pay, scan a QR code, delete a file: ten everyday actions and the mechanism that makes each one work."
slug: "cosa-succede-quando-la-serie"
date: 2026-12-24T11:20:00+01:00
lastmod: 2026-12-24T11:20:00+01:00
categories:
    - Software
tags:
    - "Python"
    - "Algorithms"
    - "How It Works"
keywords:
    - "come funziona"
    - "tecnologia quotidiana"
    - "smartphone"
    - "Python"
image: "cover-en.jpg"
toc: true
---

## Why this series

You tap your phone and the coffee is paid for. You open the map and it knows where you are. These actions are so effortless that nobody stops to ask how they actually work.

Here, we ask. Each chapter takes **one action**, explains the idea behind it and rebuilds it in a few lines. You do not need to know how to program: the text makes sense even if you skip the code.

```mermaid
flowchart TB
    T["ico:telefono One action"] --> F["ico:globo Out and about<br/>ch. 1, 2, 3, 4"]
    T --> A["ico:utente In your pocket<br/>ch. 5, 6"]
    T --> S["ico:posta What you write<br/>ch. 7, 8"]
    T --> D["ico:disco What you save<br/>ch. 9, 10"]
```

## The chapters

- 01 - [You tap your phone and the coffee is paid for]({{< relref "post/succede-paghi-col-telefono" >}})
- 02 - [The coffee-stained QR code still scans]({{< relref "post/succede-inquadri-un-qr" >}})
- 03 - [GPS does not know where you are. You compute it yourself]({{< relref "post/succede-il-telefono-sa-dove-sei" >}})
- 04 - [How the map finds the route in an instant]({{< relref "post/succede-la-mappa-trova-la-strada" >}})
- 05 - [Four seconds in a noisy room, and it knows the song]({{< relref "post/succede-riconosce-la-canzone" >}})
- 06 - [Two hundred steps without getting off the bus]({{< relref "post/succede-conta-i-passi" >}})
- 07 - [Yesterday's message key no longer exists]({{< relref "post/succede-mandi-un-messaggio" >}})
- 08 - [You typed "hime". Home or time?]({{< relref "post/succede-il-correttore-indovina" >}})
- 09 - [The photo is a tenth of the size, and you never noticed]({{< relref "post/succede-salvi-una-foto" >}})
- 10 - [Deleted does not mean gone]({{< relref "post/succede-cancelli-un-file" >}})

## How to try them

All you need is Python 3.11 or newer, with nothing extra to install. The programs are miniatures: real ideas, small numbers. You can read the chapters in any order.

The outputs in the articles come from real runs.

To see what happens when these mechanisms are built poorly, check out [How it breaks]({{< relref "post/rompere-per-capire-la-serie" >}}).
