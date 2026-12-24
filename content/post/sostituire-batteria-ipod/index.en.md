---
title: "Replacing the battery"
description: "A twenty-year-old iPod battery is at 30% of its capacity, or has swollen. Changing it is the mod with the best effort-to-result ratio: no soldering iron, just a connector to slide out. And by removing the mechanical disk to fit flash, a huge battery fits in the shell: days of runtime instead of hours."
slug: "sostituire-batteria-ipod"
date: 2025-08-26T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Making
tags:
    - iPod
    - Modding
    - DIY
keywords:
    - batteria ipod
    - sostituire batteria ipod classic
    - ipod batteria gonfia
    - ipod autonomia
image: "cover-en.jpg"
toc: true
links:
  - title: "iFixit — Sostituzione batteria iPod Classic"
    description: "Guide with photos and part numbers of compatible spares."
    website: https://www.ifixit.com/Guide/iPod+Classic+Battery+Replacement/561
  - title: "iFlash — Guida alle batterie maggiorate"
    description: "Real measurements, estimated capacity and which back each one needs."
    website: https://www.iflash.xyz/3rd-party-extended-battery-guide/
---

## The first part to change

The battery is the only iPod component that *always* dies. Lithium-ion cells lose
capacity over the years even when idle, and after fifteen to twenty years an original battery lasts a
fraction of what it used to, or worse, it **swells**, pushing against the back of the shell until it
deforms it. It's the first part to change, and also the simplest: no soldering, just a
flat cable to slide out. The hard part is opening the iPod.

> A swollen battery is a real risk: swollen lithium can catch fire if punctured. If yours is
> swollen, handle it gently, don't pierce or bend it, and dispose of it in a battery collection bin,
> never in ordinary waste.

## Choosing the right battery

Replacement iPod batteries are all third party (Apple originals can no longer be found
new). Two things matter: **capacity** and **thickness**.

```text {hl_lines=[2,4]}
"thin" iPod (slim back)         → original battery of ~550-650 mAh
"thick" iPod (deep back)        → original battery of ~850 mAh
If you fit flash and REMOVE the disk → space frees up: batteries sold as 1800-3000 mAh fit
```

The most important synergy of this series: **flash + big battery**. With the mechanical disk gone
(chapter 4), a battery about **three times** more capacious than the original fits. That means going from hours to **days** of
playback.

Don't trust the printed number, though. iFlash measured some samples and, from their volume, estimates that the one sold
as 3000 mAh is worth about **1800**, and the 2000 one about 1700. The "3000" always requires the deep back. For
the thin back check the [table of combinations](https://www.iflash.xyz/3rd-party-extended-battery-guide/).

## The swap, step by step

With the iPod already open (see the [teardown]({{< relref "post/aprire-ipod-teardown" >}})):

```text
1. Find the battery ribbon and the dark bar that locks it into the connector.
2. Lift the bar 1-2 mm, straight up, and slide out the ribbon. The connector stays on the board.
3. The battery is glued to the back: unstick it by prying FLAT, without touching the jack and hold ribbons.
4. Position the new one, push the ribbon all the way in and lower the bar again.
5. Don't glue the new one down until you've checked that the iPod powers on and charges.
```

No step needs a soldering iron: replacement batteries already come with their
flat cable.

## First boot: don't trust it right away

A new battery doesn't need breaking in, but the charge **indicator** does: until it has seen a full
cycle it can be wrong.

```text {hl_lines=[2]}
1. Full charge (until the battery is full, a couple of hours).
2. Use it until it shuts off, then charge fully again: that way the indicator calibrates.
3. Only from the second or third cycle is the measured runtime the real one.
```

With Rockbox installed (chapter 6), you can read the real battery voltage from the debug
menu, useful for telling whether a cell is good or faulty.

## Handling the connector without breaking it

The battery connector is the fragile point of the whole iPod. Two rules:

- **Move only the bar**, straight up and by a couple of millimetres.
- **Never pry on the white part**: it's soldered to the board. If it comes off, repairing it is very hard.

## Conclusion

Changing the battery is the mod that gives a tired iPod real life again, and it doesn't need a
soldering iron: just patience opening it and a cable to slide out with care. But its full potential is unlocked together with the
next mod: removing the mechanical disk makes room for the big battery *and* gets rid of the only
noisy, fragile part left. That's the move to [flash memory]({{< relref "post/da-hdd-a-storage-flash" >}}),
next chapter.
