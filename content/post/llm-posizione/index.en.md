---
title: "Dog bites man, man bites dog"
description: "To attention, word order doesn't exist. The fix used by many modern models is to rotate each word like the hand of a clock."
slug: "llm-posizione"
date: 2026-12-24T08:32:00+01:00
lastmod: 2026-12-24T08:32:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Attention"
    - "Python"
keywords:
    - "RoPE"
    - "positional encoding"
    - "embedding rotazionali"
    - "contesto lungo"
image: "cover-en.jpg"
toc: true
links:
  - title: "RoFormer"
    description: "The paper that introduced the rotations."
    website: https://arxiv.org/abs/2104.09864
---

## The problem: a bag of words

Attention compares words in pairs and adds up. A sum has no order: shuffle the sentence, and the result is identical. To it a
sentence is a bag.

So the position has to be written **inside** the words. The first idea is to add a number: word 1, word 2, word 5000. It works,
but badly. What matters almost always isn't "I am number 5000", but "**I come right after you**".

## The clock hands

The elegant idea is called **RoPE**, *rotary position embedding*. You take a word's numbers in pairs. Each pair is an arrow on
a sheet of paper, and you rotate it by an angle proportional to the position.

```mermaid
flowchart LR
    P["Word at position 101"] --> A["ico:orologio Pair 1: spins fast<br/>like the seconds"]
    P --> B["ico:orologio Pair 2: slower<br/>like the minutes"]
    P --> C["ico:orologio Pair 3: very slow<br/>like the hours"]
    A --> V["ico:lente Comparison<br/>only the difference counts"]
    B --> V
    C --> V
```

When you compare two arrows, only **the angle between them** counts. If both have turned another hundred steps, the angle doesn't change. The
distance stays, the absolute position disappears.

You need several speeds for the same reason a clock has several hands. The second hand tells neighbours apart nicely, but after a minute it is
back where it started.

## Lab

Two words with arbitrary numbers, placed in different spots. Save it as `lancette.py`:

```python
import math

DIM = 8

def gira(v, posizione):
    """Ruota ogni coppia di numeri: le prime in fretta, le ultime piano."""
    r = []
    for i in range(0, DIM, 2):
        a = posizione / 10000 ** (i / DIM)
        x, y = v[i], v[i + 1]
        r += [x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)]
    return r

def voto(a, b):
    return sum(x * y for x, y in zip(a, b))

cane = [1.0, 0.2, 0.8, -0.1, 0.9, 0.3, 0.7, 0.1]
morde = [0.9, 0.1, 1.0, 0.2, 0.7, 0.4, 0.8, 0.0]

print("senza posizione, 'cane' e 'morde':", round(voto(cane, morde), 3), "ovunque siano\n")
print("posizioni        distanza   voto")
for p, q in [(1, 2), (2, 1), (101, 102), (5001, 5002), (1, 5), (101, 105), (1, 50)]:
    print(f"{p:5} e {q:5}   {q - p:8}   {voto(gira(cane, p), gira(morde, q)):.3f}")
```

Run it with `python3 lancette.py`:

```text
senza posizione, 'cane' e 'morde': 3.01 ovunque siano

posizioni        distanza   voto
    1 e     2          1   2.623
    2 e     1         -1   2.543
  101 e   102          1   2.623
 5001 e  5002          1   2.623
    1 e     5          4   1.259
  101 e   105          4   1.259
    1 e    50         49   1.756
```

Positions 1 and 2, 101 and 102, 5001 and 5002 give the same score: **2.623**. The model recognises "right after" wherever it happens.

Swap the order, from "1 and 2" to "2 and 1", and the score changes: 2.543. Dog (`cane`) and bites (`morde`) are no longer interchangeable.

One thing isn't true, though, and it is easy to believe: that the score always drops with distance. At 49 steps it is higher than at 4, because the hands
keep turning. The rotation says **how far** apart two words are. Whether distance matters, and how, is decided by training.

## Stretching the context

If a model was trained on texts of eight thousand words, at sixty thousand the slow hands reach angles never seen before, and the model gets
confused. A common remedy is to **slow down** the hands: the angles go back into familiar territory, and with a bit of extra training the
context gets longer.

That is why some models advertise huge windows but do their best at more modest lengths.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Are words in the middle of a long text really ignored?</summary>
<p>It is an effect seen in several studies: the beginning and the end are remembered better than the middle. It depends a lot on the model and the task, and the more
recent ones suffer less. Putting the important request at the end is still a good habit.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A good way of representing something makes the questions you will ask most often easy. Here the question is "how far away are you?", and a rotation
answers it by itself.

All the pieces are there. But how do you measure whether a language model is good? In the [next chapter]({{< relref "post/llm-comprimere" >}}) the answer comes from a file compression program.

The full map is on the
[series page]({{< relref "post/llm-smontati-la-serie" >}}).
