---
title: "Why a model makes things up instead of saying \"I don't know\""
description: "Like a student facing a multiple-choice test: if a blank scores zero, you may as well guess. Part of the problem is how we grade."
slug: "llm-inventa"
date: 2026-12-24T08:52:00+01:00
lastmod: 2026-12-24T08:52:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Reliability"
    - "Python"
keywords:
    - "allucinazioni"
    - "calibrazione"
    - "astensione"
    - "benchmark LLM"
image: "cover-en.jpg"
toc: true
links:
  - title: "Why Language Models Hallucinate"
    description: "The study behind the argument about grading."
    website: https://arxiv.org/abs/2509.04664
---

## The problem: the same face

Ask a model for the date of birth of a minor poet. It answers "12 March 1874", without hesitating. It is made up. It would have given you Dante's correct one
with exactly the same confidence.

People call it "hallucination", but the name is confusing. It isn't seeing things that aren't there. It is doing its job: writing the most plausible continuation. And a plausible date looks
a lot like a real date.

## The multiple-choice test

So why doesn't it learn to say "I don't know"? A 2025 study also points the finger at us. Many of the benchmarks used to compare models give one point for the right
answer and **zero both for a mistake and for silence**.

```mermaid
flowchart LR
    D["A question it doesn't<br/>know the answer to"] --> I["Makes it up"]
    D --> N["Says: I don't know"]
    I -- "sometimes gets it right" --> P1["ico:ok A point now and then"]
    N -- "always" --> P0["ico:stop Zero points"]
```

Every student knows what to do with an exam like that: answer everything. If you reward guessers, you select superb guessers.

## Lab

A fake model that knows 60% of the answers and has a rough sense of how sure it is. We ask it to stay quiet below a certain threshold, and we give it two
grades. Save it as `nonloso.py`:

```python
import random

rng = random.Random(6)

class Modello:
    """Sa alcune risposte, delle altre ha solo un'idea vaga.
    Ha anche un'impressione, imperfetta, di quanto e' sicuro."""
    def risponde(self):
        sa = rng.random() < 0.6
        giusta = sa or rng.random() < 0.25          # 1 in 4 by random guessing
        sicurezza = min(1, max(0, rng.gauss(0.85 if sa else 0.45, 0.15)))
        return giusta, sicurezza

m = Modello()
ESAME = [m.risponde() for _ in range(20000)]

def voto(soglia, penalita):
    giuste = sum(g for g, s in ESAME if s >= soglia)
    sbagliate = sum(not g for g, s in ESAME if s >= soglia)
    n = len(ESAME)
    return giuste / n, sbagliate / n, 1 - (giuste + sbagliate) / n, \
        (giuste - penalita * sbagliate) / n

print("risponde se      giuste   inventate   'non lo so'   voto A   voto B")
for s in (0.0, 0.5, 0.65, 0.8):
    g, e, z, a = voto(s, 0)
    b = voto(s, 1)[3]
    print(f"sicuro > {s:4.0%}   {g:7.0%}   {e:9.0%}   {z:11.0%}   {a:6.2f}   {b:6.2f}")
print("\nvoto A: conta solo le risposte giuste")
print("voto B: una risposta inventata toglie un punto")
```

Run it with `python3 nonloso.py`:

```text
risponde se      giuste   inventate   'non lo so'   voto A   voto B
sicuro >   0%       70%         30%            0%     0.70     0.40
sicuro >  50%       63%         11%           26%     0.63     0.52
sicuro >  65%       56%          3%           41%     0.56     0.53
sicuro >  80%       38%          0%           62%     0.38     0.38

voto A: conta solo le risposte giuste
voto B: una risposta inventata toglie un punto
```

Look at **grade A** (`voto A`), the common one, which only counts right answers. The best is the model that always answers, with three made-up answers out of ten. Every time it gets more cautious, the grade
drops.

With **grade B**, where a mistake takes away a point, the ranking flips: the winner answers only when it is sure enough, with 3% made up. The model hasn't
changed. The yardstick has.

And the last row warns that you can overdo it: one that stays silent six times out of ten almost never makes things up, but isn't much use.

## What you can do

- **Give permission.** "If you don't know, write that you don't know" in the prompt really helps, though not always.
- **Give it the source.** With the document in front of it, the model copies instead of remembering.
- **Ask twice.** If it changes its answer across separate conversations, it was probably making it up. The truth tends to repeat itself.
- **Check what is quick to verify**: quotations, law numbers, library names. Those are the places where an invention is most believable.

And raise your guard on precise details about rare topics. That is where the model has read little and has to write a lot.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Will they stop one day?</summary>
<p>They will probably keep decreasing, as they already have. But a system that answers new questions has to generalise, and anything that generalises is sometimes wrong. The reasonable
goal is that it can say how sure it is.</p>
</details>
{{< /rawhtml >}}

## Conclusion

You get what you measure. If we want machines that admit doubt, we have to stop giving zero to those who admit it. This goes for schools and meetings too.

The series ends here: pieces of words, counts, errors going down, maps, glances, clock hands and grades. No single step is mysterious. That all of them together work
this well is, a little.

A model that is easily talked into things, though, is also a security problem. The series [Agents under attack]({{< relref "post/agenti-sotto-attacco-la-serie" >}}) is about that.

The full map is on the
[series page]({{< relref "post/llm-smontati-la-serie" >}}).
