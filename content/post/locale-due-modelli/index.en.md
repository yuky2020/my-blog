---
title: "Two models go faster than one"
description: "The small one guesses four words, the big one checks them in one go. Same text, up to four times sooner."
slug: "locale-due-modelli"
date: 2026-12-24T08:31:00+01:00
lastmod: 2026-12-24T08:31:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Performance"
    - "Python"
keywords:
    - "speculative decoding"
    - "decodifica speculativa"
    - "draft model"
    - "inferenza"
image: "cover-en.jpg"
toc: true
links:
  - title: "Speculative Decoding"
    description: "The paper that described the method."
    website: https://arxiv.org/abs/2211.17192
---

## The problem: half the words are easy

"Il gatto dorme sul..." ("The cat sleeps on the...") You don't need a genius to complete it with "divano" (sofa). Yet the big model spends on that word the
same time it spends on a hard passage: it brings all its weights from memory and gets one token out of them.

What if someone else wrote the easy words?

## The draft and the signature

The finding is that **checking costs less than writing**. If you give the big model four words already written, it can
verify them all in a single pass: the weights travel once and serve four.

```mermaid
flowchart LR
    P["ico:telefono Small model<br/>writes 4 words"] --> G["ico:server Big model<br/>checks them together"]
    G -- "right" --> T["ico:ok They go into the text"]
    G -- "first wrong one" --> C["Corrects it<br/>and bins the rest"]
    C --> P
    T --> P
```

It is a law firm with a trainee. The trainee prepares the draft, the partner reads and signs. At the first mistake the partner corrects it, and the
draft starts again from there.

The key point: **the final text is what the partner would have written alone**. A poor trainee wastes
time, but doesn't make the quality worse.

## Lab

Made-up timings with realistic proportions: 30 milliseconds for the big one, 3 for the small one. Save it as `bozza.py`:

```python
import random

FRASE = "il gatto dorme sul divano e il cane dorme sul tappeto vicino al fuoco".split()
GRANDE, PICCOLO, VERIFICA = 30.0, 3.0, 32.0        # milliseconds per round

def piccolo(i, rng, bravura):
    """Il modello piccolo indovina la parola giusta con una certa bravura."""
    return FRASE[i % len(FRASE)] if rng.random() < bravura else "???"

def genera(n, k, bravura, rng):
    testo, ms = [], 0.0
    while len(testo) < n:
        bozza = [piccolo(len(testo) + j, rng, bravura) for j in range(k)]
        ms += k * PICCOLO + VERIFICA               # a single round of the big one
        for p in bozza:
            giusta = FRASE[len(testo) % len(FRASE)]
            testo.append(giusta)                   # the big one's word always counts
            if p != giusta:
                break                              # the rest of the draft is thrown away
        else:
            testo.append(FRASE[len(testo) % len(FRASE)])   # one for free
    return testo[:n], ms

N = 3000
base = [FRASE[i % len(FRASE)] for i in range(N)]
print("bravura del piccolo   bozza da 2   da 4   da 8")
for b in (0.3, 0.6, 0.8, 0.95):
    riga = []
    for k in (2, 4, 8):
        testo, ms = genera(N, k, b, random.Random(3))
        assert testo == base                       # the text never changes
        riga.append(N * GRANDE / ms)
    print(f"{b:19.0%}   {riga[0]:9.1f}x  {riga[1]:4.1f}x  {riga[2]:4.1f}x")
```

Run it with `python3 bozza.py`:

```text
bravura del piccolo   bozza da 2   da 4   da 8
                30%         1.1x   1.0x   0.8x
                60%         1.6x   1.6x   1.3x
                80%         1.9x   2.3x   2.3x
                95%         2.3x   3.1x   4.0x
```

The `assert` line checks every time that the text doesn't change. Only the time changes:

- with a small model that is right 95% of the time and drafts of eight words, you go **four times** faster;
- with one that gets three words in ten, long drafts **slow things down**: 0.8. Almost everything gets thrown away.

So the right draft length depends on how alike the two models are.

## When it pays off

- **On predictable text.** Code, tables, translations, documents to copy with few changes. Much less on creative
  writing.
- **With models of the same family.** They have to use the same word pieces, otherwise the comparison isn't direct.
- **If there is memory for both.** If the small one pushes a piece of the big one off the card, the gain vanishes.

There is also a version without a trainee: you look in the text already written for words matching the latest ones, and propose what
came next. For rewriting a file with two changes it is surprising how well it works.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> And if the model picks words a bit at random, how can you say "right"?</summary>
<p>There is an acceptance rule that compares the probabilities of the two models, and sometimes accepts, sometimes rejects. It is
built so that the result has the same distribution as the big model alone. The lab uses the simplest case,
where you always take the most likely word.</p>
</details>
{{< /rawhtml >}}

## Conclusion

When checking costs less than producing, it pays to guess. It holds for models, and it holds for quite a few offices.

There is another way of not bothering the whole model for every word: design it so that only a piece of it wakes up. That is the
topic of the [next chapter]({{< relref "post/locale-esperti" >}}).

The full map is on the
[series page]({{< relref "post/modello-in-locale-la-serie" >}}).
