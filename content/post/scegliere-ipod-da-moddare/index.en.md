---
title: "Which iPod to mod"
description: "Not all iPods are equal in front of a screwdriver. The Classic opens and upgrades endlessly, the Video is the audiophiles' favourite, the Mini is tiny but very moddable, the Nano hardly at all. A guide to the models, to the audio chip that matters, and to reading the generation number before you buy."
slug: "scegliere-ipod-da-moddare"
date: 2025-08-12T09:00:00+02:00
lastmod: 2026-12-24T17:00:00+01:00
categories:
    - Making
tags:
    - iPod
    - Modding
    - Hardware
keywords:
    - ipod classic
    - ipod video 5.5
    - ipod mini
    - which ipod to buy
    - wolfson dac
image: "cover-en.jpg"
toc: true
links:
  - title: "everymac — Specs of every iPod"
    description: "Database with all generations, capacities and model numbers."
    website: https://everymac.com/systems/apple/ipod/
  - title: "iFixit — iPod guides"
    description: "Teardowns and repair guides for each model."
    website: https://www.ifixit.com/Device/iPod
---

## The choice that shapes everything

Before buying any tool, pick the model. The wrong iPod makes half the mods in this series impossible or
useless: some can't be opened without breaking them, others have soldered memory, others still have an audio
chip that no upgrade improves. The right question isn't "which iPod looks best", but
**"which one accepts the mods I want to do"**.

## The four candidates

```text {hl_lines=[2,3]}
Classic (6th/6.5th/7th gen, 2007-2009) → the capacity champion: big flash and batteries (mind the limit below)
Video (5th/5.5th gen, 2005-2006)       → the audiophiles' favourite (Wolfson chip), colour screen, great with Rockbox
Mini (1st/2nd gen, 2004-2005)          → small, aluminium, very easy CF/SD; small battery
Nano / Touch                           → soldered memory, little or nothing to mod (skip these)
```

If you want **maximum capacity and battery life**, get a **Classic**, ideally 7th generation. If you want
**the best audio quality out of the factory**, get a **5.5th gen Video**. If you want something pocketable and
a quick project, the **Mini**. For this series, leave the Nano and the Touch alone.

**The limit to know before you pay.** With Apple firmware, 6th and 6.5th generation Classics (80, 120 and thick
160 GB) see at most about **128 GB**, whatever memory you put in. It's a software limit, not an adapter one:
iFlash covers it in its [troubleshooting guide](https://www.iflash.xyz/troubleshooting-guide/).

## The detail audiophiles look for: the audio chip

Not all iPods sound the same, and the difference is in the DAC (the digital-to-analogue converter):

- **iPod Video 5th/5.5th gen** → **Wolfson** chip, considered warm and musical.
- **Classic, from 6th gen on** → **Cirrus Logic** chip (CS42L55), more neutral.

It's not a huge difference, and Rockbox plus a good amp matter more than the chip. But if you're starting from
scratch and audio is your priority, a **5.5th gen Video** is the classic choice. We'll come back to it in the
[audio chapter]({{< relref "post/audio-e-dac-ipod" >}}).

## Reading the model before buying

Second-hand listings are full of wrong descriptions. Check for yourself:

```text
1. Turn the iPod over: on the back "Model Axxxx" is engraved in small letters.
   A1136 = Video 5/5.5 gen · A1238 = Classic 6/6.5/7 gen · A1051 = Mini · A1137 = Nano (avoid)
2. Capacity: the model number doesn't tell Classics apart. 80 GB or thick 160 GB = 6th gen,
   120 GB = 6.5th, slim 160 GB = 7th.
3. Thick = originally a dual-platter disk: more room inside for a big battery.
```

Thickness matters for modding: a "thick" 160 GB Classic (6th gen) has **more internal volume**, so larger
batteries fit once you've removed the disk. Remember the 128 GB limit, though: to get past it you need a 7th
gen, which is slim.

## What you can accept as "broken" second-hand

Feel free to buy an iPod described as faulty, if the defect is one of these. They're exactly what you're going
to fix:

```text {hl_lines=[2,3]}
"battery doesn't last"         → you replace it (chapter 3)
"makes noise / freezes"        → dying mechanical disk: bin it and put in flash (chapter 4)
"folder/sad icon"              → almost always a dead disk: same as above
"wheel doesn't respond well"   → 5 euro click wheel (chapter 8)
```

Avoid instead anything with a **blotchy broken screen** (costs more to find), a **swollen case** (bulging
battery: it can catch fire, don't puncture it and don't charge it), or **liquid corrosion** on the logic board.

## Wrapping up

7th generation Classic for capacity and battery life, Video 5.5 for audio, Mini for the pocket project. An
iPod "broken" because of battery or disk is the best deal: those faults are the starting point of this series.
With the patient chosen, the first move is learning to **open it without ruining the edges**:
[the teardown]({{< relref "post/aprire-ipod-teardown" >}}), next chapter.
