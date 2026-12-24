---
title: "Where the word \"cat\" lives"
description: "Tell me who your friends are and I'll tell you who you are: counting a word's neighbours shows that cat and dog are alike, without knowing what an animal is."
slug: "llm-parole-mappa"
date: 2026-12-24T08:22:00+01:00
lastmod: 2026-12-24T08:22:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Embedding"
    - "Python"
keywords:
    - "embeddings"
    - "word2vec"
    - "similarità coseno"
    - "semantica distribuzionale"
image: "cover-en.jpg"
toc: true
links:
  - title: "word2vec"
    description: "The paper that made word vectors popular."
    website: https://arxiv.org/abs/1301.3781
---

## The problem: number 24 doesn't meow

The tokenizer turns each word into a code. "Gatto" (cat) might be 24 and "cane" (dog) 25, but "bullone" (bolt) might just as well be 26. The
codes are cloakroom tickets: close in number, not in meaning.

How do you tell a machine that cat and dog are alike, without explaining animals to it?

## Tell me who you hang out with

The idea is old, and comes from linguistics: you know a word **by the company it keeps**. Cats and dogs "eat",
"sleep", "chase". Cars "drive" and "burn petrol".

So for each word we note how many times it appears near the others. That row of counts is its position on a map. Two
words with similar neighbours live close to each other.

```mermaid
flowchart LR
    G["gatto"] --> V["eats, sleeps,<br/>chases, gets treated"]
    C["cane"] --> V
    M["ico:no macchina"] --> W["drives, burns,<br/>gets repaired, petrol"]
    N["moto"] --> W
```

## Lab

Fourteen Italian sentences and no definitions. Similarity goes from 0 to 1. Save it as `mappa.py`:

```python
import math
from collections import Counter, defaultdict

FRASI = """il gatto mangia il pesce in cucina
il cane mangia la carne in cucina
il gatto dorme sul divano
il cane dorme sul tappeto
il gatto insegue il topo in giardino
il cane insegue il gatto in giardino
la macchina corre sulla strada
la moto corre sulla strada
la macchina consuma benzina
la moto consuma benzina
il meccanico ripara la macchina in officina
il meccanico ripara la moto in officina
il veterinario cura il cane
il veterinario cura il gatto""".splitlines()

VUOTE = {"il", "la", "in", "sul", "sulla"}
vicini = defaultdict(Counter)
for f in FRASI:
    p = [x for x in f.split() if x not in VUOTE]
    for a in p:
        for b in p:
            if a != b:
                vicini[a][b] += 1

def somiglianza(a, b):
    va, vb = vicini[a], vicini[b]
    s = sum(va[k] * vb[k] for k in va)
    return s / math.sqrt(sum(x * x for x in va.values()) *
                         sum(x * x for x in vb.values()))

for a, b in [("gatto", "cane"), ("macchina", "moto"), ("gatto", "macchina"),
             ("cucina", "giardino"), ("veterinario", "meccanico")]:
    print(f"{a:12} {b:10} {somiglianza(a, b):.2f}  {'#' * round(30 * somiglianza(a, b))}")

def simili(parola, n=3):
    return sorted((p for p in vicini if p != parola),
                  key=lambda p: -somiglianza(parola, p))[:n]

print("\npiu' vicini a 'moto': ", simili("moto"))
print("piu' vicini a 'gatto':", simili("gatto"))
```

Run it with `python3 mappa.py`:

```text
gatto        cane       0.69  #####################
macchina     moto       1.00  ##############################
gatto        macchina   0.00  
cucina       giardino   0.34  ##########
veterinario  meccanico  0.00  

piu' vicini a 'moto':  ['macchina', 'meccanico', 'ripara']
piu' vicini a 'gatto': ['cane', 'topo', 'insegue']
```

Cat and dog (`gatto`, `cane`): 0.69. Car and motorbike (`macchina`, `moto`): 1.00, because in our sentences they do exactly the same things. Cat and car: **zero**. The
program separated animals from engines without anyone mentioning them.

But look at vet and mechanic (`veterinario`, `meccanico`). To us they are alike: they are two trades, and both "fix". Here they score zero, because
they don't share a single neighbour. With fourteen sentences the map has holes.

## From counts to embeddings

Real models don't count: they **learn** the position, with the method from the previous chapter. Each word has a few hundred or a few
thousand numbers, corrected little by little while the model practises guessing the next word. They are called **embeddings**.

The directions on that map sometimes mean something. But nobody chose them, and many remain unreadable.

They are also useful on their own. You turn each document into a point, turn the question into a point, and look for the nearest ones. That is
search by meaning.

## The map is a mirror

If in the training texts "infermiera" (nurse, feminine) appears next to "she" and "primario" (chief physician) next to "he", the map reports it faithfully. It is not
the machine's opinion: it is a photograph of how we have written. But whoever uses it to pick CVs turns it into a decision.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> And a word with two meanings, like "pesca" (both "peach" and "fishing")?</summary>
<p>On this map it has a single position, halfway between the orchard and the sea. It is a serious limit. The model solves it later, by looking at the
sentence around it: that is the job of attention.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Meaning, for a machine, is a position relative to other positions. It works surprisingly well, and fails exactly
where texts are few or skewed.

There is still the case of "pesca". In the [next chapter]({{< relref "post/llm-attenzione" >}}) words start looking at each other.

The full map is on the
[series page]({{< relref "post/llm-smontati-la-serie" >}}).
