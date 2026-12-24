---
title: "Display and backlight"
description: "The screen is the most delicate mod: a paper-thin ribbon cable, a panel that cracks if you press in the wrong spot, and a backlight that yellows with age. When it is worth replacing, how to tell a broken display from one that is just unpowered, and the steps and precautions that keep one repair from turning into two."
slug: "display-e-retroilluminazione"
date: 2025-10-14T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Making
tags:
    - iPod
    - Modding
    - DIY
keywords:
    - display ipod classic
    - schermo ipod rotto
    - retroilluminazione ipod
    - sostituire display ipod
image: "cover-en.jpg"
toc: true
links:
  - title: "iFixit - iPod Classic Display Replacement"
    description: "The full teardown: back cover, drive, faceplate, and finally the panel."
    website: https://www.ifixit.com/Guide/iPod+Classic+Display+Replacement/569
---

## The most delicate mod

I left the screen for near the end because it is the repair where it is easiest to do damage. The
iPod display is connected by a **paper-thin ribbon cable**, the panel **cracks** if you bend it or
press in the wrong spot, and, unlike the battery or flash storage, a mistake here can ruin the new
part while you are installing it. It is not *conceptually* hard; it just takes steady hands and a few
strict rules.

## First: is the display actually the problem?

Half of all "screen replacements" are unnecessary. Diagnose the fault first:

```text {hl_lines=[2,3]}
Schermo nero ma l'iPod "suona"   → spesso è la retroilluminazione o il cavo, NON il pannello
Crepe / macchie di inchiostro    → pannello rotto, va sostituito
Righe / aree morte               → pannello danneggiato, va sostituito
Immagine ok ma buio              → retroilluminazione (backlight) debole o cavo allentato
```

If the iPod responds to controls and plays music while the screen stays dark, try **reseating the
display ribbon cable** first: sometimes it has simply worked loose. Replacing the panel when the
problem was the cable is wasted work (and wasted risk).

## The yellowing backlight

A classic sign of age: the backlight dims or shifts toward yellow. On the Classic models, the
backlight is part of the display module, so fixing it means replacing the whole panel. Under Rockbox
you can at least **turn up the brightness and backlight timeout** to compensate for a tired panel,
buying yourself some time before opening the case.

## The procedure, with the details that matter

With the iPod open and the battery disconnected:

```text {hl_lines=[2,5]}
1. Togli retro e disco, poi le sei viti che tengono il frontale al telaio di metallo.
2. Solleva il telaio dal frontale: schermo, board e ghiera vengono via insieme.
3. Alza la linguetta del flat del display e sfilalo. Poi fai scorrere il pannello fuori dal telaio.
4. Monta il nuovo nello stesso verso, con la sua piastrina di metallo, e ricollega il flat.
5. Prima di richiudere, riconnetti la batteria e ACCENDI: verifica immagine e luce.
```

Step 5 is worth its weight in gold: discovering now that the ribbon is not making contact costs ten
seconds; discovering it after snapping the iPod shut means opening the whole thing back up.

## The ribbon cable: enemy number one

The display ribbon is one of the most fragile parts inside the iPod. Two rules will save your repair:

```text {hl_lines=[1,2]}
- Non piegarlo ad angolo vivo: le piste interne si spezzano e il pannello resta nero.
- Inseriscilo dritto e a fondo nel connettore, poi chiudi la linguetta: mai di sbieco.
```

If the screen stays black or shows lines after reassembly, nine times out of ten the ribbon is poorly
seated or pinched, not a dead replacement panel. Reopen calmly and check the connector before blaming
the new part.

## Conclusion

The screen is the mod that rewards patience most: tell a cracked panel apart from a loose cable first,
separate the faceplate from the midframe without yanking anything, and test the image before closing
the case. Once that is done, the iPod is finished inside and out. Only one frontier remains, cutting
the last wire left and sending music over the air: [Bluetooth and wireless audio]({{< relref "post/bluetooth-e-wireless-ipod" >}}),
the final chapter.
