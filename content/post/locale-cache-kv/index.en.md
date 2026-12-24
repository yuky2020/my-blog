---
title: "The notes a model takes while reading you"
description: "Without a cache, every new word forces a reread from the start. With one, 29,900 steps become 249, and the text is identical."
slug: "locale-cache-kv"
date: 2026-12-24T08:21:00+01:00
lastmod: 2026-12-24T08:21:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Attention"
    - "Python"
keywords:
    - "KV cache"
    - "prompt caching"
    - "inferenza"
    - "attention"
image: "cover-en.jpg"
toc: true
links:
  - title: "PagedAttention"
    description: "The KV cache treated like an operating system's memory."
    website: https://arxiv.org/abs/2309.06180
---

## The problem: rereading the book at every word

A model writes one token at a time. To choose the next one it has to look at **all** the previous ones. At the thousandth token it
looks at 999, at the next one 1,000.

Taken literally, it is like rereading the novel from page one before writing each word.

## What can be kept

For each word the model computes two cards: a **key**, which says what it is about, and a **value**, which holds
the information. The new word compares its own query with all the keys, and collects the most useful values.

The past, though, doesn't change. The third word's card is the same now and a thousand words later. So you write it once and
keep it.

```mermaid
flowchart LR
    N["New word"] --> D["Query"]
    N --> S["Key and value"]
    S --> C["ico:database KV cache"]
    C -- "all past cards" --> A["ico:lente Comparison"]
    D --> A
    A --> P["ico:documento Next word"]
```

## Lab

A real attention, in miniature, with random weights: the text it produces makes no sense, but the sums are the real ones. Save it as
`cache.py`:

```python
import math
import random
import time

rng = random.Random(0)
D = 24
W = {n: [[rng.gauss(0, 0.2) for _ in range(D)] for _ in range(D)] for n in "QKV"}
EMB = [[rng.gauss(0, 1) for _ in range(D)] for _ in range(50)]

def per(M, x):
    return [sum(a * b for a, b in zip(r, x)) for r in M]

def attenzione(q, K, V):
    p = [sum(a * b for a, b in zip(q, k)) / math.sqrt(D) for k in K]
    m = max(p)
    e = [math.exp(x - m) for x in p]
    s = sum(e)
    return [sum(w * v[i] for w, v in zip(e, V)) / s for i in range(D)]

def scegli(y):
    v = [sum(a * b for a, b in zip(y, e)) for e in EMB]
    return v.index(max(v))

def senza(testo, n):
    lavoro = 0
    for _ in range(n):
        K = [per(W["K"], EMB[t]) for t in testo]      # redoes everything every time
        V = [per(W["V"], EMB[t]) for t in testo]
        lavoro += len(testo)
        testo = testo + [scegli(attenzione(per(W["Q"], EMB[testo[-1]]), K, V))]
    return testo, lavoro

def con(testo, n):
    K, V, lavoro = [], [], 0
    for _ in range(n):
        for t in testo[len(K):]:                      # only the new tokens
            K.append(per(W["K"], EMB[t]))
            V.append(per(W["V"], EMB[t]))
            lavoro += 1
        testo = testo + [scegli(attenzione(per(W["Q"], EMB[testo[-1]]), K, V))]
    return testo, lavoro

inizio = [rng.randrange(50) for _ in range(50)]
ris = []
for f in (senza, con):
    t = time.perf_counter()
    testo, lavoro = f(inizio, 200)
    print(f"{f.__name__:6} {lavoro:6} token elaborati  {time.perf_counter() - t:5.2f} s")
    ris.append(testo)
print("stesso testo:", ris[0] == ris[1])
```

Run it with `python3 cache.py`:

```text
senza   29900 token elaborati   1.17 s
con       249 token elaborati   0.07 s
stesso testo: True
```

From **29,900** steps to **249** (`senza` is without the cache, `con` is with it), and the last line is the most important: the text is the same. The cache is not
an approximation. It is just not redoing a sum already done.

The gap grows with length. Without a cache the work goes up with the square, with one it goes up in a straight line.

## The price and the trick

The price is memory, as we saw in the first chapter of the series: the notes for a long text can weigh more
than the model.

The trick is that the notes can be **reused from one request to the next**. If two questions start with the same
ten thousand words, the second one starts halfway there. But only if the beginning is identical, down to the last character.

Hence a practical tip for anyone building agents: fixed parts at the start, changing ones at the end. Putting date and
time on the first line of the prompt throws away the cache at every turn.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Why does the first token arrive after a wait, and then the others flow?</summary>
<p>During the wait the model reads the question and fills in the cards for all the words. After that, it adds one at a time. If
the question is long, you feel the wait.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Many optimisations are just this: noticing that something no longer changes, and stopping recalculating it.

All of this, weights included, has to fit in a file you can download. In the [next chapter]({{< relref "post/locale-dentro-gguf" >}}) we open one, byte by byte.

The full map is on the
[series page]({{< relref "post/modello-in-locale-la-serie" >}}).
