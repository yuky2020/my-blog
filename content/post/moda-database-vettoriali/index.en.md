---
title: "Finding almost everything by looking at almost nothing"
description: "A vector database isn't magic: it is a way of looking for ten neighbours among millions while accepting you'll miss one now and then. Let's build one."
slug: "moda-database-vettoriali"
date: 2026-12-24T08:24:00+01:00
lastmod: 2026-12-24T08:24:00+01:00
categories:
    - Software
tags:
    - "Vector Databases"
    - "Embedding"
    - "Python"
keywords:
    - "vector database"
    - "nearest neighbor"
    - "IVF"
    - "HNSW"
    - "embeddings"
image: "cover-en.jpg"
toc: true
links:
  - title: "HNSW"
    description: "The graph method used by many products."
    website: https://arxiv.org/abs/1603.09320
---

## The problem: twenty thousand comparisons for one question

A model can turn a text, a photo or a song into a row of numbers. Similar things end up close together. "Searching by meaning" then becomes **finding the nearest points**.

The honest method is to compare the question with all of them. With twenty thousand points that is fine. With a hundred million, at every search, it isn't.

And classic indexes don't help. An index sorts along a line, like the alphabet. Here there are hundreds of directions, and there is no order.

## The drawers

If you can't sort, you can **group**. You pick a hundred points to act as representatives. Every other point goes into the drawer of the nearest representative.

To search, you compare the question with the hundred representatives and open only the best drawers.

```mermaid
flowchart LR
    Q["ico:lente Question"] --> R["100 representatives"]
    R -- "the 3 closest" --> C["ico:database Open 3 drawers"]
    R -. "the other 97" .-> N["Never opened"]
    C --> T["ico:ok The 10 best<br/>almost always"]
```

"Almost", because a point can sit just past the edge, in the next drawer. Open more and you miss fewer, but you work more.

## Lab

Twenty thousand clustered points, forty questions. It takes a few seconds. Save it as `cassetti.py`:

```python
import math
import random
import time

rng = random.Random(1)
DIM, N, GRUPPI = 32, 20000, 60

def normale(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]

centri = [normale([rng.gauss(0, 1) for _ in range(DIM)]) for _ in range(GRUPPI)]
punti = [normale([c + rng.gauss(0, 0.12) for c in rng.choice(centri)]) for _ in range(N)]

def voto(a, b):
    return sum(map(float.__mul__, a, b))

# Index: every point goes into the drawer of the nearest representative
rappresentanti = rng.sample(punti, 100)
cassetti = [[] for _ in rappresentanti]
for i, p in enumerate(punti):
    v = [voto(p, r) for r in rappresentanti]
    cassetti[v.index(max(v))].append(i)

def esatta(q, k=10):
    return set(sorted(range(N), key=lambda i: -voto(q, punti[i]))[:k]), N

def veloce(q, aperti, k=10):
    ordine = sorted(range(len(rappresentanti)), key=lambda j: -voto(q, rappresentanti[j]))
    c = [i for j in ordine[:aperti] for i in cassetti[j]]
    trovati = sorted(c, key=lambda i: -voto(q, punti[i]))[:k]
    return set(trovati), len(c) + len(rappresentanti)

domande = [normale([x + rng.gauss(0, 0.05) for x in rng.choice(punti)]) for _ in range(40)]
t = time.perf_counter()
vere = [esatta(q)[0] for q in domande]
base = (time.perf_counter() - t) / 40
print(f"esatta:       {base * 1000:6.1f} ms  confronti {N}  trovati 100%")
for aperti in (1, 3, 8, 20):
    t = time.perf_counter()
    r = [veloce(q, aperti) for q in domande]
    ms = (time.perf_counter() - t) / 40 * 1000
    trovati = sum(len(a & b) for (a, _), b in zip(r, vere)) / 400
    print(f"{aperti:2} cassetti:  {ms:6.1f} ms  confronti {sum(x[1] for x in r) // 40:5}"
          f"  trovati {trovati:4.0%}")
```

Run it with `python3 cassetti.py`:

```text
esatta:         17.1 ms  confronti 20000  trovati 100%
 1 cassetti:     0.3 ms  confronti   347  trovati  67%
 3 cassetti:     0.7 ms  confronti   730  trovati  86%
 8 cassetti:     1.7 ms  confronti  1741  trovati  94%
20 cassetti:     3.8 ms  confronti  4027  trovati  98%
```

Opening three drawers you make 730 comparisons instead of twenty thousand, and you find **86%** of the true results. With eight, 94%. With twenty 98%, still four times faster. Timings change from one computer to another, the proportions less so.

It is a knob, and every vector database has one. The name changes, the deal is the same: **speed in exchange for a few lost results**.

The graph method cited in the links, **HNSW**, uses a different picture. Every point knows a few neighbours, and you walk from friend to friend towards the destination. It is usually faster, and asks for more memory.

## Before you install one

- **How many points do you have?** Below a few tens of thousands the honest method, written with a numerical library, often answers in a few milliseconds. And it is exact.
- **Can your database already do it?** PostgreSQL and SQLite have extensions for it. One less system to run.
- **Do you have filters?** "The most similar, but only from 2026 and only mine". Filters make life a lot harder for indexes. Try it early.
- **Measure the "almost".** Take a hundred questions, run the exact search and compare. That is what the lab does, and in real life few do it.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> If I change the embedding model, what happens?</summary>
<p>You have to recompute everything. Every model draws its own map, and the coordinates of one mean nothing in another. It is a good idea to always keep the original texts.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Accepting a small error lets you skip almost all the work. It is a good deal, as long as you know how small.

Others, on the other hand, don't want a single error, and prefer to argue with the compiler. In the [next chapter]({{< relref "post/moda-rust-prestiti" >}}) we side with them.

The full map is on the
[series page]({{< relref "post/di-moda-smontato-la-serie" >}}).
