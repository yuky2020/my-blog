---
title: "Removing three quarters of a model without breaking it"
description: "From sixteen bits to four: each number becomes one of fifteen. Why it works, and what blocks of thirty-two have to do with it."
slug: "locale-quattro-bit"
date: 2026-12-24T08:11:00+01:00
lastmod: 2026-12-24T08:11:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Quantization"
    - "Python"
keywords:
    - "quantizzazione"
    - "Q4"
    - "GGUF"
    - "int4"
image: "cover-en.jpg"
toc: true
links:
  - title: "GGUF specification"
    description: "The format many quantized models live in."
    website: https://github.com/ggml-org/ggml/blob/master/docs/gguf.md
---

## The problem: numbers that are too precise

A model is a mountain of numbers with many digits: 0.1173, -0.0331, 0.0204. At 16 bits each, eight billion of them weigh 15
GiB.

What if it were enough to know that one is "fairly big" and another "about zero"? With 4 bits you can write sixteen values.
The lab uses fifteen of them, from -7 to +7.

## The ruler

You take a group of numbers, look at the biggest and build a ruler with fifteen marks. Then each number goes
to the nearest mark. You save the marks and, just once, the distance between them: the **scale**.

```mermaid
flowchart LR
    A["32 weights<br/>16 bits each"] --> S["ico:regole Scale<br/>a single number"]
    A --> Q["32 integers<br/>from -7 to 7"]
    S --> R["ico:ingranaggi Weight = scale x integer"]
    Q --> R
```

Why in groups, and not a single ruler? Because **one huge number** is enough to spread the marks apart for everyone. With a
shared scale, a weight of 1.8 would force all those around 0.05 to become zero.

## Lab

Six thousand fake weights, one of which is off the scale. Save it as `quantizza.py`:

```python
import random

rng = random.Random(2)
pesi = [rng.gauss(0, 0.05) for _ in range(32 * 200)]
pesi[1000] = 1.8                       # a single weight off the scale

def quantizza(blocco, bit):
    """Un fattore di scala per blocco, poi interi piccoli."""
    top = 2 ** (bit - 1) - 1
    scala = max(abs(x) for x in blocco) / top or 1.0
    return scala, [round(x / scala) for x in blocco]

def errore(bit, lato):
    e = 0
    for i in range(0, len(pesi), lato):
        b = pesi[i:i + lato]
        s, q = quantizza(b, bit)
        e += sum((x - s * k) ** 2 for x, k in zip(b, q))
    return (e / sum(x * x for x in pesi)) ** 0.5

s, q = quantizza(pesi[:32], 4)
print("primi pesi: ", [round(x, 3) for x in pesi[:6]])
print("interi:     ", q[:6], f" scala {s:.4f}")
print("ricostruiti:", [round(s * k, 3) for k in q[:6]])
print("\nbit  blocchi da 32  scala unica  bit reali per peso")
for bit in (8, 6, 5, 4, 3, 2):
    print(f"{bit:3}  {errore(bit, 32):13.1%}  {errore(bit, len(pesi)):11.1%}"
          f"  {bit + 16 / 32:10.1f}")
```

Run it with `python3 quantizza.py`:

```text
primi pesi:  [0.117, -0.033, 0.02, 0.007, 0.042, -0.07]
interi:      [5, -1, 1, 0, 2, -3]  scala 0.0228
ricostruiti: [0.114, -0.023, 0.023, 0.0, 0.046, -0.069]

bit  blocchi da 32  scala unica  bit reali per peso
  8           0.8%         7.5%         8.5
  6           2.7%        30.3%         6.5
  5           6.4%        62.0%         5.5
  4          10.8%        89.9%         4.5
  3          21.2%        91.1%         3.5
  2          59.7%        91.1%         2.5
```

At 4 bits with blocks (`blocchi da 32`) the error is **11%**. With a single scale (`scala unica`) it is **90%**: almost nothing is left. It is the same
number of bits, better spent.

The last column explains a mystery of the catalogues: "4-bit" files weigh about 4.5. The extra half is the scales.

Below 4 bits the curve gets worse quickly, and at 2 the error is 60%. That is why 4 has become the most common
sweet spot.

## Isn't an 11% error a disaster?

Less than it seems. Every result is the sum of thousands of products, and the errors are a bit over and a bit
under: to a large extent they cancel out. The model doesn't lose 11% of its knowledge.

It does lose something, though, and not evenly. Usually fragile tasks suffer most, like code, calculations and the
languages less present in training. Italian can suffer more than English. Modern methods limit the damage
by treating the weights that matter most with more care.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Better a big model at 4 bits or a small one at 16?</summary>
<p>For the same memory, usually the big one at 4 bits. Below 3 bits the advantage thins out. The only serious judge
is still a test on your own tasks.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Quantizing is rounding with good sense. The good sense is in the group: round together only numbers that resemble each other.

A smaller model takes up less space. But there is a second, less obvious gift: it also runs faster. In the [next chapter]({{< relref "post/locale-velocita-memoria" >}}) we find out that
the processor wasn't to blame for the slowness.

The full map is on the
[series page]({{< relref "post/modello-in-locale-la-serie" >}}).
