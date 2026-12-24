---
title: "Guessing is compressing"
description: "A model that predicts the next letter well is also an excellent zip. The link between the two, and what 'perplexity' means."
slug: "llm-comprimere"
date: 2026-12-24T08:37:00+01:00
lastmod: 2026-12-24T08:37:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Teoria dell'informazione"
    - "Python"
keywords:
    - "perplessità"
    - "entropia"
    - "compressione"
    - "cross-entropy"
image: "cover-en.jpg"
toc: true
links:
  - title: "A Mathematical Theory of Communication"
    description: "History and content of Shannon's 1948 paper."
    website: https://en.wikipedia.org/wiki/A_Mathematical_Theory_of_Communication
---

## The problem: a grade for whoever guesses

Two models complete the same sentence in two different ways, both sensible. Which one is better? You need a measure that doesn't depend on taste.

Claude Shannon found it in 1948, while talking about telegraphs: **how surprised are you?**

## Surprise has a price

If the model gave the right letter 100%, no surprise: zero bits. If it gave it 50%, you need one bit, that is, a yes or a no. At 25% you need
two. In general, the less it expected it, the more bits it costs.

```mermaid
flowchart LR
    M["ico:ingranaggi Model"] -- "probability of each letter" --> C["ico:pacchetto Compressor"]
    T["ico:documento Real text"] --> C
    C -- "expected: few bits" --> F["ico:disco Small file"]
    C -- "surprising: many bits" --> F
```

And here is the link. After "il gatt" (Italian for "the cat", minus its last letter) almost anyone would say "o". So that "o" can almost **not be written**: whoever decompresses, with the same
model, would guess it on their own. A model that predicts well produces small files. They are the same skill.

## Lab

Ten thousand letters of repetitive sentences. The model predicts each letter by looking at the previous ones, and learns as it reads. We count the bits. Save it as
`sorpresa.py`:

```python
import bz2
import lzma
import math
from collections import Counter, defaultdict

SOGGETTI = ["il gatto", "la vicina", "il postino", "mia nonna", "il cane"]
VERBI = ["guarda", "cerca", "saluta", "aspetta"]
COSE = ["la porta", "il treno", "la pioggia", "il pane", "la luna"]
TESTO = " ".join(f"{SOGGETTI[i * 7 % 5]} {VERBI[i * i % 4]} {COSE[i * i * i % 5]}."
                 for i in range(400))

def bit_per_lettera(memoria):
    """Prevede ogni lettera dalle precedenti, imparando strada facendo.
    Il costo di una lettera e' -log2 della probabilita' che le aveva dato."""
    alfabeto = len(set(TESTO))
    visti = defaultdict(Counter)
    bit = 0.0
    for i, c in enumerate(TESTO):
        t = visti[TESTO[max(0, i - memoria):i]]
        p = (t[c] + 0.05) / (sum(t.values()) + 0.05 * alfabeto)
        bit += -math.log2(p)
        t[c] += 1
    return bit / len(TESTO)

n = len(TESTO)
print(f"{n} lettere, 8 bit ciascuna\n")
print("memoria   bit per lettera   perplessita'   file compresso")
for m in (0, 1, 2, 4, 8):
    b = bit_per_lettera(m)
    print(f"{m:7}   {b:15.2f}   {2 ** b:12.1f}   {b * n / 8:8.0f} byte")
print(f"\nper confronto: bzip2 {len(bz2.compress(TESTO.encode()))} byte, "
      f"xz {len(lzma.compress(TESTO.encode()))} byte")
```

Run it with `python3 sorpresa.py`:

```text
10439 lettere, 8 bit ciascuna

memoria   bit per lettera   perplessita'   file compresso
      0              3.73           13.3       4866 byte
      1              1.91            3.8       2492 byte
      2              0.72            1.7        945 byte
      4              0.33            1.3        433 byte
      8              0.27            1.2        347 byte

per confronto: bzip2 227 byte, xz 220 byte
```

With no memory you need 3.73 bits per letter. Looking at eight it drops to **0.27**, and the file goes from ten thousand bytes to about 350.

The **perplexity** column is the same number said another way: among how many letters the model is undecided, on average. From 13 to 1.2. It is the measure
you find in scientific papers, usually computed over tokens.

The classic programs still win at the end, with about 220 bytes. Our text is full of whole repeated sentences, which they copy in one block, while
our model only looks eight letters back.

## What you learn by compressing

To compress well you have to find regularities. First the easy ones: frequent letters. Then spelling, grammar. And in the end, to guess
the word after "the capital of Portugal is", it pays to know geography.

Here lies the intuition behind large models. Nobody teaches them geography: they are asked to be less surprised.

You need to remember what it does **not** measure, though. A false text written like many others surprises little. A rare truth surprises a lot.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Do people really use a model to compress?</summary>
<p>There are demonstrations, and the result is remarkable. The practical problem is that whoever decompresses must have the exact same model, a few
gigabytes big, and it takes a long time. For a photo or a document, the usual formats are perfectly fine.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Predicting, compressing and learning are three names for one single act: finding a structure and ceasing to repeat it.

Now we have a generic and capable model. We would like it to write like us, without rebuilding it from scratch. In the [next chapter]({{< relref "post/llm-lora" >}}) we correct it by changing less than 1% of the
numbers.

The full map is on the
[series page]({{< relref "post/llm-smontati-la-serie" >}}).
