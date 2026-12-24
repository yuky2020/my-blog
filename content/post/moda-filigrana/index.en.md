---
title: "The signature hidden between the words"
description: "You can mark generated text without changing its meaning, and recognise it by counting. It works well, until someone rewrites it."
slug: "moda-filigrana"
date: 2026-12-24T08:44:00+01:00
lastmod: 2026-12-24T08:44:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Watermark"
    - "Python"
keywords:
    - "watermark testo AI"
    - "filigrana"
    - "rilevatori AI"
    - "z-score"
image: "cover-en.jpg"
toc: true
links:
  - title: "A Watermark for Large Language Models"
    description: "The study this method comes from."
    website: https://arxiv.org/abs/2301.10226
---

## The problem: did he write it?

A teacher receives an essay that is too well written. They run it through an "AI detector", which says "98% artificial". But the student had written it, maybe one who learned Italian as an adult and uses regular sentences.

Those detectors **guess from style**, and style is not evidence. There is a sturdier way, but it has to start earlier: whoever generates the text leaves a mark in it.

## Green and red

A model, at every step, often has several equally good words. "However" or "but"? That is where you can hide something.

A secret key splits the vocabulary into two halves, **green** and not green. The split changes at every word, based on the previous one. All else being equal, the model prefers the green ones.

```mermaid
flowchart LR
    P["Previous word"] --> H["ico:chiave Secret key"]
    H --> V["Green half<br/>preferred"]
    H --> N["The other half"]
    V --> T["ico:documento Text:<br/>almost all green"]
    T --> C["ico:lente Whoever has the key<br/>counts the greens"]
```

Reading, you notice nothing. But whoever has the key can count. A person uses green words about half the time, by pure chance. A marked text, far more.

## Lab

Fake words, four alternatives at every step. The `z` value says how far the count is from chance. Save it as `filigrana.py`:

```python
import hashlib
import math
import random

PAROLE = [f"parola{i}" for i in range(1000)]
CHIAVE = "segreto-del-laboratorio"

def verde(prima, parola):
    """La chiave divide le parole in due meta', diverse a ogni passo."""
    return hashlib.sha256(f"{CHIAVE}{prima}{parola}".encode()).digest()[0] < 128

def scrivi(n, rng, filigrana):
    testo = ["inizio"]
    for _ in range(n):
        scelte = rng.sample(PAROLE, 4)          # four equally good words
        if filigrana:
            scelte.sort(key=lambda p: not verde(testo[-1], p))
        testo.append(scelte[0])
    return testo

def punteggio(testo):
    n = len(testo) - 1
    v = sum(verde(a, b) for a, b in zip(testo, testo[1:]))
    return v / n, (v - n / 2) / math.sqrt(n / 4)

def riscrivi(testo, quota, rng):
    return [rng.choice(PAROLE) if rng.random() < quota else p for p in testo]

rng = random.Random(11)
print("testo                      verdi      z")
for nome, t in [("umano, 200 parole", scrivi(200, rng, False)),
                ("segnato, 200 parole", scrivi(200, rng, True)),
                ("segnato, 10 parole", scrivi(10, rng, True))]:
    q, z = punteggio(t)
    print(f"{nome:24} {q:6.0%} {z:6.1f}")
lungo = scrivi(200, rng, True)
for quota in (0.2, 0.5, 0.8):
    q, z = punteggio(riscrivi(lungo, quota, rng))
    print(f"riscritto al {quota:.0%}{'':9} {q:6.0%} {z:6.1f}")
print("\nsopra z = 4 il caso e' quasi escluso")
```

Run it with `python3 filigrana.py`:

```text
testo                      verdi      z
umano, 200 parole           52%    0.4
segnato, 200 parole         95%   12.7
segnato, 10 parole         100%    3.2
riscritto al 20%             85%    9.9
riscritto al 50%             58%    2.4
riscritto al 80%             46%   -1.3

sopra z = 4 il caso e' quasi escluso
```

The human text has 52% green words: normal. The marked one has **95%**, with z above 12. By chance that never happens.

But look at the other rows:

- with **ten words** z is 3.2. All green, yet it isn't enough: too little text;
- rewriting **one in five** the mark holds up well;
- rewriting **half** it is almost gone.

## What you can promise

A watermark like this shows that a text **is** marked. It doesn't show that a text is **not** artificial: it may come from another model, or have gone through a translator.

And it has other limits:

- **Where there is no choice there is no mark.** A date, a formula, a quotation have only one right version.
- **It works if the model belongs to whoever puts the mark.** Someone running a model on their own computer can simply not turn it on.
- **The key is delicate.** Whoever steals it can mark other people's texts, and make something a person wrote pass as artificial.

For photos and video another way is also used: a **signed declaration** attached to the file, saying which tool it was born with and how it was modified. It is more informative, but one screenshot is enough to lose it.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> So how can I tell whether a text is artificial?</summary>
<p>Often you can't, and it is better to say so. If it really matters, look at the process instead of the result: the drafts, the sources, a five-minute conversation with whoever says they wrote it.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A watermark is statistical evidence: strong when it says yes, mute when it says no. Trouble starts when silence is mistaken for an answer.

From evidence about texts to evidence about people. In the [next chapter]({{< relref "post/moda-wallet" >}}) you prove you are an adult without saying when you were born.

The full map is on the
[series page]({{< relref "post/di-moda-smontato-la-serie" >}}).
