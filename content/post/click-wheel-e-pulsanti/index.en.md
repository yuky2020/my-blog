---
title: "Click wheel and buttons"
description: "The wheel is the soul of the iPod, and after twenty years it often scrolls poorly or double-clicks. It is a cheap replacement part, needs no soldering, and swapping it makes the iPod feel responsive like new. How the capacitive click wheel works, why it stops responding well, and the swap step by step."
slug: "click-wheel-e-pulsanti"
date: 2025-09-30T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Making
tags:
    - iPod
    - Modding
    - DIY
keywords:
    - click wheel ipod
    - ghiera ipod
    - ipod ghiera non funziona
    - sostituire click wheel
image: "cover-en.jpg"
toc: true
links:
  - title: "iFixit: iPod Classic Click Wheel Button Replacement"
    description: "How to separate the front faceplate from the frame, with photos of the six screws."
    website: https://www.ifixit.com/Guide/iPod+Classic+Click+Wheel+Button+Replacement/568
---

## The soul of the iPod

The **click wheel** is what made the iPod the iPod: you run your thumb around it and the list flies by, a
gesture no touchscreen has ever matched for browsing music. It is also one of the parts that ages worst.
After twenty years of thumbs, the wheel starts skipping, failing to register scrolls, or double-clicking
on the buttons. The good news: it is a cheap part and you can swap it without a soldering iron.

## How it works (and why it wears out)

The click wheel has no rotating parts: it is a **capacitive** surface. Under the plastic sits a grid of
electrodes that senses where your finger touches, like a circular trackpad. The four buttons (menu, play,
forward, back) and the center button are **mechanical contacts** instead.

```text {hl_lines=[2,3]}
Scrolling      → sensore capacitivo (sente la posizione del dito)
Tasti e centro → interruttori meccanici a membrana (click fisico)
```

Two things ruin it: **dirt and skin oils** that work their way under the plastic and interfere with the
capacitive sensor, and **wear on the mechanical contacts** of the buttons, which start mis-firing or
double-clicking.

## Before replacing it: cleaning and testing

Often you do not even need a new part:

```text {hl_lines=[2]}
1. Pulisci la superficie con un panno appena umido di alcol isopropilico (non bagnare i bordi).
2. Se usi Rockbox, c'è un menu di debug che mostra i valori grezzi della ghiera:
   serve a capire se il sensore risponde o se è davvero morto.
3. Un reset (MENU + centrale tenuti premuti) a volte ripristina una ghiera "impazzita".
```

If scrolling is still erratic or the buttons still double-click after cleaning, it is time for a replacement.

## The swap

The replacement comes as a ready-made assembly (wheel plus ribbon cable) for a few euros. On the Classic,
the wheel is not attached to the faceplate: it stays on the **metal frame**, along with the screen and logic
board. The real work is getting to it. With the iPod open (see the [teardown]({{< relref "post/aprire-ipod-teardown" >}})):

```text
1. Togli il retro e il disco, scollegando i loro flat.
2. Svita le SEI viti a croce che tengono il frontale al telaio: tre per lato.
3. Separa il frontale lungo i bordi: c'è un leggero adesivo. Il tasto centrale è sciolto, non perderlo.
4. Scollega il flat della ghiera (alza la linguetta, sfila piano) e sostituiscila.
5. Rimetti il tasto centrale nel frontale, richiudi, riavvita.
```

No soldering: just screws, connectors, and a bit of adhesive. Before closing everything up, power it on and
test scrolling and every button.

## The center button

The **center button** is often the first to go, since it gets pressed the most. Some replacement kits include
it with the wheel assembly; others sell it separately. If only the center button is acting up and everything
else works fine, try swapping just the plastic button first. On the Classic it is a separate piece and costs
almost nothing.

## Conclusion

The click wheel is the gesture that defines the iPod, and a cheap replacement brings back day-one
responsiveness. Often a simple cleaning is enough. With the controls sorted out, the next mod is the most
visible of all: swapping the **shell**, for an iPod that looks factory-made in a color Apple never sold.
That is the [new shell]({{< relref "post/scocca-e-colori-custom" >}}), up in the next chapter.
