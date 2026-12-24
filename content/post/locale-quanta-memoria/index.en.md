---
title: "Will it fit on my graphics card?"
description: "Two multiplications are enough to know whether a model fits on your computer, before you download twenty gigabytes for nothing."
slug: "locale-quanta-memoria"
date: 2026-12-24T08:06:00+01:00
lastmod: 2026-12-24T08:06:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Hardware"
    - "Python"
keywords:
    - "VRAM"
    - "quantità memoria LLM"
    - "contesto"
    - "modelli in locale"
image: "cover-en.jpg"
toc: true
links:
  - title: "PagedAttention"
    description: "Why the cache takes up so much, and how to manage it."
    website: https://arxiv.org/abs/2309.06180
---

## The problem: twenty gigabytes downloaded for nothing

The model's name ends in "8B". Your card has 8 GB. It looks made for it, and instead the program quits
with "out of memory".

That "B" stands for *billion*, **billions of parameters**, not bytes. How much a parameter weighs depends on how it is written.

## The sum for the weights

- at 16 bits, the most common format in which a model is published: 2 bytes each, so 8 billion come to about
  15 GiB;
- at 8 bits: half;
- at about 4.5 bits, that is "4-bit" quantization with its trimmings: a bit over 4 GiB.

The rule of thumb: **at 4 bits, billions of parameters divided by two, plus a little, are the gigabytes**.

## The sum people forget

During a conversation the model keeps notes on every word already read, so it doesn't have to read it again. It is called the
**KV cache** and it grows with the length of the text.

```mermaid
flowchart LR
    V["ico:disco Card memory"] --> P["Weights<br/>fixed"]
    V --> K["Cache<br/>grows with the text"]
    V --> L["Working space<br/>nearly 1 GB"]
    K -. "long context" .-> X["ico:bug Doesn't fit any more"]
    style X fill:#fde2e4,stroke:#e63946
```

## Lab

The shape is the typical one of an 8 billion model: 32 layers, 8 heads for the cache, 128 numbers per head. Save it as
`memoria_gpu.py`:

```python
def pesi(miliardi, bit):
    return miliardi * 1e9 * bit / 8 / 2**30

def cache(strati, teste_kv, dim_testa, contesto, byte=2):
    # two tables (keys and values) for each layer
    return 2 * strati * teste_kv * dim_testa * contesto * byte / 2**30

# A typical shape for 8 billion parameters
STRATI, TESTE_KV, DIM = 32, 8, 128
SCHEDA = 8.0
MARGINE = 0.8          # what the driver and computation take

print(f"Scheda da {SCHEDA:.0f} GiB, modello da 8 miliardi di parametri\n")
print("bit   contesto    pesi   cache  totale")
for bit in (16, 8, 4.5):
    for ctx in (8192, 32768, 131072):
        p, c = pesi(8, bit), cache(STRATI, TESTE_KV, DIM, ctx)
        t = p + c + MARGINE
        print(f"{bit:4}  {ctx:8}  {p:6.1f}  {c:6.1f}  {t:6.1f}  "
              f"{'ci sta' if t <= SCHEDA else 'no'}")
```

Run it with `python3 memoria_gpu.py`:

```text
Scheda da 8 GiB, modello da 8 miliardi di parametri

bit   contesto    pesi   cache  totale
  16      8192    14.9     1.0    16.7  no
  16     32768    14.9     4.0    19.7  no
  16    131072    14.9    16.0    31.7  no
   8      8192     7.5     1.0     9.3  no
   8     32768     7.5     4.0    12.3  no
   8    131072     7.5    16.0    24.3  no
 4.5      8192     4.2     1.0     6.0  ci sta
 4.5     32768     4.2     4.0     9.0  no
 4.5    131072     4.2    16.0    21.0  no
```

Out of nine combinations, **one** fits (`ci sta`). Look at the last rows: at 131 thousand tokens the cache weighs 16 GiB, **four times
the model**. The number on the model's page, "128k context", is what it can read, not what your
card can hold.

For your model you need three numbers, usually found in its configuration file. The names vary, but they are the
number of layers, the heads for keys and values, and the size of each head.

## If it doesn't fit

- **Reduce the context.** The quickest fix, and often the right one: many programs reserve all of it at startup.
- **Compress the cache too.** At 8 bits it halves, usually with little damage.
- **Leave a few layers to the CPU.** It works, but it is much slower: the reason comes two chapters from now.
- **A smaller model.** A 4 billion one that answers straight away beats an 8 billion one that crawls.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> What about computers with unified memory?</summary>
<p>There the processor and the graphics use the same RAM, so the limit is much higher. You do have to leave some to the system and the
other programs, and speed depends on how wide that memory is.</p>
</details>
{{< /rawhtml >}}

## Conclusion

First you do the sums, then you download. Weights plus cache plus a margin: if the total is more than the card, there is no magic
option that will save you.

The jump from 15 to 4 GiB looks like a gift. In the [next chapter]({{< relref "post/locale-quattro-bit" >}}) we go and see what got lost along the way.

The full map is on the
[series page]({{< relref "post/modello-in-locale-la-serie" >}}).
