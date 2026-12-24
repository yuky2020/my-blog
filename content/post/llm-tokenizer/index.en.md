---
title: "Why a model can't count letters"
description: "To a model, \"fragola\" is not made of seven letters but of two pieces. We build the word cutter that sits at the entrance of every model."
slug: "llm-tokenizer"
date: 2026-12-24T08:07:00+01:00
lastmod: 2026-12-24T08:07:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Tokenizer"
    - "Python"
keywords:
    - "tokenizer"
    - "BPE"
    - "token"
    - "byte pair encoding"
image: "cover-en.jpg"
toc: true
links:
  - title: "Subword Units"
    description: "The paper that brought BPE to language models."
    website: https://arxiv.org/abs/1508.07909
---

## The problem: how many r's in "strawberry"

It is a classic way of poking fun. A system that writes poems and fixes programs trips over how many times a letter appears in
a word. How can it be so clever and so silly?

The answer comes before the model. **It doesn't see the letters.**

## Cutting into pieces

A model works with numbers, so the text has to be split and each piece turned into a code. How to split?

- **By letters**: few codes, but very long texts.
- **By words**: short texts, but too many words. And what about new ones?
- **By frequent pieces**: a middle way. Common words stay whole, rare ones get split.

The third road is called **BPE**, *byte pair encoding*. The algorithm fits in one sentence: find the most frequent neighbouring pair,
glue it together, repeat.

```mermaid
flowchart LR
    A["g a t t o"] --> B["Most frequent pair<br/>a + t"]
    B --> C["g at t o"]
    C --> D["Most frequent pair<br/>at + t"]
    D --> E["g att o"]
    E -. "thousands of times" .-> F["ico:documento Vocabulary"]
```

## Lab

A cutter trained on a few Italian words. The `_` sign marks the end of the word. Save it as `taglia.py`:

```python
from collections import Counter

TESTO = ("gatto gatti gattino gattini gatta matto matti mattino mattini "
         "fragola fragole fragolina strada strade stradina ") * 5

def coppie(parole):
    c = Counter()
    for p, n in parole.items():
        for a, b in zip(p, p[1:]):
            c[a, b] += n
    return c

def unisci(p, coppia):
    r, i = [], 0
    while i < len(p):
        if p[i:i + 2] == coppia:
            r.append(p[i] + p[i + 1])
            i += 2
        else:
            r.append(p[i])
            i += 1
    return tuple(r)

parole = Counter(tuple(p + "_") for p in TESTO.split())
regole = []
for _ in range(22):
    coppia, _n = coppie(parole).most_common(1)[0]
    regole.append(coppia)
    parole = Counter({unisci(p, coppia): n for p, n in parole.items()})
print("prime fusioni:", " ".join(a + b for a, b in regole[:8]))

def spezza(parola):
    p = tuple(parola + "_")
    for r in regole:
        p = unisci(p, r)
    return p

for parola in ("gattini", "mattina", "fragola", "strawberry"):
    t = spezza(parola)
    print(f"{parola:11} {len(t):2} token  {' | '.join(t)}")

vocabolario = sorted(set(TESTO) - {" "}) + ["_"] + [a + b for a, b in regole]
print("\nQuello che il modello riceve per 'fragola':",
      [vocabolario.index(x) for x in spezza("fragola")])
```

Run it with `python3 taglia.py`:

```text
prime fusioni: at att atti ra a_ o_ attin fra
gattini      2 token  gattin | i_
mattina      2 token  mattin | a_
fragola      2 token  fragol | a_
strawberry   8 token  stra | w | b | e | r | r | y | _

Quello che il modello riceve per 'fragola': [24, 18]
```

Three things to notice:

- `fragola` (strawberry) is **two pieces**. The model receives `[24, 18]`. Nothing in those two numbers says how many "a"s they contain: it can only
  have learned that by heart.
- `mattina` wasn't in the text, `mattino` was. It still splits nicely, because `mattin` was frequent.
- `strawberry` ends up in **eight pieces**. Our vocabulary is Italian, and to it English is a strange code. Real
  vocabularies know many more pieces and cut it into a few blocks, but the problem remains: the individual "r"s can't be seen.

## The last point costs money

Real vocabularies are built on texts where English is plentiful. So an Italian sentence often becomes more tokens than its
English translation. More tokens means more time, more memory and, on paid services, a bigger bill. For the same
content.

Numbers suffer too. If `1234` is cut into `123` and `4`, the units and tens columns get lost, and sums
become hard.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Then why do some models now count letters well?</summary>
<p>Because they have seen many examples, or because they write the word letter by letter before counting. That way each letter
becomes a piece of its own. Others use a tool: one line of Python counts without mistakes.</p>
</details>
{{< /rawhtml >}}

## Conclusion

When a model makes a bizarre mistake, before calling it stupid ask yourself what it actually saw. Often the
problem is in the glasses.

Now the text is a row of numbers. The next step is guessing the next one. In the [next chapter]({{< relref "post/llm-indovinare" >}}) we do it with a ten-line model that
just counts.

The full map is on the
[series page]({{< relref "post/llm-smontati-la-serie" >}}).
