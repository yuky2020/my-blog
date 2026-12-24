---
title: "A language model in ten lines"
description: "Counting which word follows another is enough to write almost-Italian sentences. The smallest model in the world, with the same flaws as the big ones."
slug: "llm-indovinare"
date: 2026-12-24T08:12:00+01:00
lastmod: 2026-12-24T08:12:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Python"
    - "Statistics"
keywords:
    - "bigrammi"
    - "modello di linguaggio"
    - "catena di Markov"
    - "generazione testo"
image: "cover-en.jpg"
toc: true
links:
  - title: "Speech and Language Processing"
    description: "The chapter on n-grams by Jurafsky and Martin."
    website: https://web.stanford.edu/~jurafsky/slp3/
---

## The problem: what "language" means here

A language model answers a single question: **given this text, what comes next?** Not "is it true?", not "is it useful?". What
comes next.

Everything else, the chat, the code, the translations, comes from repeating that question. You can build one in ten lines,
by counting.

## Counting

Take a text and, for each word, note down which one follows it. After "sul" ("on the") there is "divano" (sofa) twice, "tappeto" (rug) once, "tavolo" (table) once,
"tetto" (roof) once. Done: the table is the model.

```mermaid
flowchart LR
    S["sul"] -- "2 in 5" --> D["divano"]
    S -- "1 in 5" --> T["tappeto"]
    S -- "1 in 5" --> V["tavolo"]
    S -- "1 in 5" --> E["tetto"]
```

To write, you start from a word, draw the next one at random according to the counts, and carry on from there.

## Lab

Twelve training sentences, in Italian. Save it as `prossima.py`:

```python
import random
from collections import Counter, defaultdict

TESTO = """
il gatto dorme sul divano . il cane dorme sul tappeto . il gatto guarda il cane .
il cane guarda la porta . la porta si apre . il gatto salta sul tavolo .
la pioggia cade sul tetto . il cane abbaia . la luna illumina il tetto .
il gatto guarda la luna . la pioggia bagna la strada . il cane salta sul divano .
""".split()

def allena(n):
    """Conta quale parola segue ogni gruppo di n parole."""
    t = defaultdict(Counter)
    for i in range(len(TESTO) - n):
        t[tuple(TESTO[i:i + n])][TESTO[i + n]] += 1
    return t

def scrivi(t, n, rng, lunghezza=16):
    r = TESTO[:n]
    while len(r) < lunghezza:
        dopo = t.get(tuple(r[-n:]))
        if not dopo:
            break
        r.append(rng.choices(list(dopo), dopo.values())[0])
    return " ".join(r)

uno = allena(1)
print("dopo 'il':  ", dict(uno["il",]))
print("dopo 'sul': ", dict(uno["sul",]), "\n")
for n in (1, 2, 4):
    t = allena(n)
    scelte = sum(len(c) > 1 for c in t.values()) / len(t)
    print(f"memoria di {n} parole ({scelte:.0%} dei contesti ha piu' di un seguito)")
    print("  ", scrivi(t, n, random.Random(8)))
```

Run it with `python3 prossima.py`:

```text
dopo 'il':   {'gatto': 4, 'cane': 5, 'tetto': 1}
dopo 'sul':  {'divano': 2, 'tappeto': 1, 'tavolo': 1, 'tetto': 1} 

memoria di 1 parole (43% dei contesti ha piu' di un seguito)
   il gatto salta sul tavolo . il tetto . la pioggia cade sul divano . il
memoria di 2 parole (26% dei contesti ha piu' di un seguito)
   il gatto dorme sul divano . il cane salta sul divano . il cane dorme sul
memoria di 4 parole (2% dei contesti ha piu' di un seguito)
   il gatto dorme sul divano . il cane dorme sul tappeto . il gatto guarda il
```

With **one word** of memory you get "la pioggia cade sul divano" ("the rain falls on the sofa"): it wasn't in the text, it is grammatical, and it is a bit poetic. But then
comes "il tetto ." ("the roof .") and the sentence dies. The model only remembers the last word.

With **two words** the sentences get better: "il cane salta sul divano . il cane dorme sul" ("the dog jumps on the sofa . the dog sleeps on the"). With **four** the model has stopped
inventing. Only 2% of contexts leave a choice, and it repeats from memory what it has read.

## The wall

It is a real dilemma. With little memory it invents too much, with lots it copies. And making the memory longer isn't enough: the number of possible sequences
explodes. Almost every ten-word sentence you will say today has never been written before. No table has the right
row for it.

We need something that understands that "il gatto dorme" ("the cat sleeps") and "il micio riposa" ("the kitty rests") **are alike**, and that what holds for one sentence holds
for the other. A table can't do that: to it they are different rows.

This is where neural networks come in: instead of a table, a function that receives texts it has never seen and answers anyway.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> So do big models repeat what they have read too?</summary>
<p>Partly. Famous sentences or texts that appeared many times can come out almost word for word, and that is a privacy and
copyright problem. But most of what they write is not a copy: it is a generalisation, right or wrong.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The smallest model and the biggest one do the same job. What changes is what they use to remember: one a table, the other
billions of knobs.

And who adjusts those knobs? In the [next chapter]({{< relref "post/llm-imparare" >}}) we adjust nine of them without touching them by hand.

The full map is on the
[series page]({{< relref "post/llm-smontati-la-serie" >}}).
