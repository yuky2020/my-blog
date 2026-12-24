---
title: "Bluetooth and wireless audio"
description: "The iPod was born before Bluetooth audio, but in 2025 you can get it playing through wireless headphones in two ways: a transmitter in the jack or dock, or an internal mod that takes the line-out and adds a Bluetooth module inside the shell. Pros, cons, latency and quality, and why for many people the cable is still the right choice."
slug: "bluetooth-e-wireless-ipod"
date: 2025-10-21T09:00:00+02:00
lastmod: 2025-10-21T09:00:00+02:00
categories:
    - Making
tags:
    - iPod
    - Modding
    - Audio
keywords:
    - ipod bluetooth
    - ipod wireless mod
    - ipod bluetooth trasmettitore
    - ipod cuffie wireless
image: "cover-en.jpg"
toc: true
---

## Cutting the last cable

The iPod Classic is from a time when headphones had wires. But today's headphones and speakers
are almost all **Bluetooth**, and getting a 2007 player to talk to them is the last frontier of
modding. It can be done, in two ways that differ a lot in how invasive they are and what you get. It's worth
understanding the trade-offs before choosing, because, as we'll see, wireless has a cost in quality and latency
that not everyone wants to pay.

## Route 1: external transmitter (no disassembly)

The simplest way doesn't touch the iPod: a small **Bluetooth transmitter** plugged into an output.

```text {hl_lines=[2,3]}
In the headphone jack → battery BT transmitter plugged into the jack (already amplified signal)
In the dock (30 pin)  → transmitter that takes the LINE-OUT: better quality, no amp noise
```

The **dock/line-out** transmitter is the best choice: it takes the clean signal (see the
[audio chapter]({{< relref "post/audio-e-dac-ipod" >}})) and transmits it, without going through the
modest internal amp. It's reversible, needs nothing opened, and you unplug it when you want to go back to the cable.
The downside is one more object to charge and hang off the iPod.

## Route 2: internal Bluetooth module (hardcore mod)

The elegant version: a **Bluetooth module** mounted *inside* the shell, powered by the iPod's
battery and wired to the internal line-out. The iPod stays smooth, with nothing sticking out, and transmits on
its own.

```text {hl_lines=[2]}
- Needs internal space: easier after the flash mod (removing the drive frees up volume).
- Often needs some soldering (power + signal): it's the only mod in the series that needs an iron.
- Draws from the iPod battery: battery life drops compared with wired.
```

It is the most ambitious mod of the lot and the only one where you have to solder. The result, an iPod Classic that
transmits Bluetooth with no external accessories, is spectacular, but it weighs on battery life and complexity.

## The price of wireless: latency and quality

Whichever route you choose, Bluetooth brings compromises the cable doesn't have:

```text {hl_lines=[1,2]}
Latency → delay between picture and sound (irrelevant for music, annoying with video)
Codec   → SBC/AAC compress; the "purity" of the line-out gets a bit lost in transmission
Battery → transmitting costs energy, on both routes
```

That's why many purists, after trying it, **go back to a wired line-out into an amp**: it is the chain
that sounds best (see again the [audio chapter]({{< relref "post/audio-e-dac-ipod" >}})).
Bluetooth is convenience, not maximum quality. Choose based on what you really need: freedom from the wire, or
the last degree of fidelity.

## Conclusion

Wireless on the iPod can be done, with a reversible external transmitter or with an internal soldering mod,
but always at the price of a bit of quality and some latency, which is why a cable to a good amp remains
the purists' choice. This wraps up the series: from choosing the model to taking it apart, from
battery, flash and Rockbox to audio, looks and wireless, a twenty-year-old iPod is now a better
player than when it was new. If you want to start again from the top or check the order, go back to the
[series roadmap]({{< relref "post/modifiche-ipod-la-serie" >}}).
