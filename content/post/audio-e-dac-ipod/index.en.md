---
title: "Audio, DAC, and line-out"
description: "The iPod has a secret audiophiles know well: the dock line-out bypasses the internal amplifier and gives you a clean, fixed-volume signal ready for an external amp. Here is where the Wolfson chip fits in, the difference between headphone out and line-out, and why an iPod Video plus a small DAC/amp beats many modern players."
slug: "audio-e-dac-ipod"
date: 2025-09-23T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Making
tags:
    - iPod
    - Modding
    - Audio
keywords:
    - ipod line out
    - wolfson dac ipod
    - ipod audiophile
    - ipod dac amp
    - ipod audio quality
image: "cover-en.jpg"
toc: true
links:
  - title: "Rockbox - Sound Settings"
    description: "Documentation for the equalizer, crossfeed, and ReplayGain."
    website: https://www.rockbox.org/manual.shtml
---

## The iPod as a serious source

There is a reason the iPod Video and Classic stayed cult objects among audiophiles: as a **digital source**, they are solid. The file sits there, the chip converts it to
analog, and there is a way to grab that signal *before* the iPod degrades it by amplifying it for
headphones. That way is **line-out**, and it is the point of this chapter.

## Line-out vs. headphone output

The iPod has two outputs, and the quality difference is huge:

```text {hl_lines=[2,3]}
Headphone jack (top)   → signal already amplified by the internal amp (modest), adjustable volume
Line-out (from dock)   → "pure" fixed-volume signal, BEFORE the internal amp
```

Line-out comes off the pins of the **30-pin dock connector** on the bottom. A "LOD" (Line-Out
Dock) cable or dock pulls that signal out to a jack. Plugged into a **headphone amp** or a stereo system, you use
the iPod purely as a clean source and leave amplification to a better circuit than the tiny internal
amp. That is how an iPod turns into a proper hi-fi source.

## The Wolfson chip and what to expect

As we saw in the [chapter on picking a model]({{< relref "post/scegliere-ipod-da-moddare" >}}), the
5th/5.5th-gen Video models use a **Wolfson** DAC, liked for its "warm" sound, while the Classic models use a
**Cirrus Logic** chip. Let's keep expectations realistic, though:

```text {hl_lines=[2]}
- The difference between Wolfson and Cirrus chips is real, though subtle.
- Much more important: file quality, headphones, and the downstream amp.
- Line-out removes most amp differences: what matters most is the DAC + whatever you plug in.
```

In short: do not buy an iPod *just* for the chip. Still, if you start with a Wolfson 5.5 Video, you have an
excellent source to build on.

## The software that improves the sound: Rockbox

With [Rockbox]({{< relref "post/rockbox-firmware-alternativo" >}}) installed, you get audio tools that Apple's
firmware either omits or strips down:

```text {hl_lines=[1,2,3]}
ReplayGain     → normalizes volume across tracks without compressing dynamics
Parametric EQ  → correct the response of YOUR headphones, band by band
Crossfeed      → reduces the "unnatural separation" of channels on headphones
Formats        → FLAC and Opus without re-encoding your library
```

ReplayGain in particular fixes the classic annoyance of a mixed library: tracks mastered at wildly different
loudness levels that force you to keep fiddling with the volume.

## The recommended chain

Putting the pieces together, the "audiophile iPod" chain looks like this:

```text
Lossless files (FLAC/ALAC)  →  iPod with Rockbox  →  dock line-out  →  headphone amp  →  good headphones
```

Every link matters, but the biggest leap over "iPod + earbuds from the headphone jack" is adding
**line-out to an external amp**: it gets past the internal amp, which is the real bottleneck
for headphone sound.

## Conclusion

The iPod's audio secret is dock line-out: a clean signal, upstream of the internal amp, ready
for a serious amplifier, and Rockbox adds EQ, ReplayGain, and FLAC on top. With how the iPod
*sounds* sorted out, the next mods look at how you *use and hold it*: the [click wheel and
buttons]({{< relref "post/click-wheel-e-pulsanti" >}}), up next.
