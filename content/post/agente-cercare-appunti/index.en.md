---
title: "Letting a model read your notes"
description: "The model does not know what error code your boiler is showing. A twenty-line search engine puts it right under its nose."
slug: "agente-cercare-appunti"
date: 2026-12-24T08:20:00+01:00
lastmod: 2026-12-24T08:20:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "RAG"
    - "Python"
keywords:
    - "RAG"
    - "BM25"
    - "ricerca testuale"
    - "documenti locali"
image: "cover-en.jpg"
toc: true
links:
  - title: "Okapi BM25"
    description: "The formula, along with its history."
    website: https://en.wikipedia.org/wiki/Okapi_BM25
---

## The problem: it knows everything, except your stuff

Ask a model what to do about boiler error E10. It will give you something plausible, cobbled together from a thousand different boilers. The right answer is sitting in your notes file, which it has never seen.

Retraining it for a text file is absurd. Pasting all your notes into every prompt costs too much. That leaves the third option: **search first, ask later**. The fashionable acronym is RAG, *retrieval-augmented generation*.

```mermaid
flowchart LR
    D["ico:utente Question"] --> C["ico:lente Search"]
    A["ico:documento Your notes"] --> C
    C -- "the top two or three snippets" --> P["Prompt"]
    D --> P
    P --> M["ico:ingranaggi Model"]
```

## What "best" actually means

Counting shared words is not enough: "the" and "a" are everywhere. The classic formula, **BM25**, adds three common-sense ideas:

- a **rare** word is worth more than a common one;
- repeating a word helps, but **less and less** each time;
- a **long** document contains more words by pure chance, so it gets penalised a bit.

It is thirty years old, does not need a GPU, and is still a hard baseline to beat.

## Lab

Four notes and three questions. Save this as `cerca.py`:

```python
import math
import re
from collections import Counter

APPUNTI = {
    "caldaia": "La caldaia va in blocco con errore E10 quando la "
               "pressione scende sotto 1 bar. Aprire il rubinetto fino a 1,5.",
    "router": "Il router si riavvia da solo. Password del Wi-Fi ospiti "
              "sul foglio in cucina.",
    "auto": "Tagliando auto a marzo. Pressione gomme 2,3 davanti e 2,1 dietro.",
    "stampante": "La stampante perde il Wi-Fi quando il router cambia "
                 "canale. Fissare il canale 6.",
}

def termini(t):
    return re.findall(r"\w+", t.lower())

DOC = {k: Counter(termini(v)) for k, v in APPUNTI.items()}
MEDIA = sum(sum(d.values()) for d in DOC.values()) / len(DOC)

def bm25(domanda, k1=1.5, b=0.75):
    voti = {}
    for nome, d in DOC.items():
        tot = 0
        for t in termini(domanda):
            n = sum(t in x for x in DOC.values())
            idf = math.log(1 + (len(DOC) - n + 0.5) / (n + 0.5))
            f = d[t]
            tot += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * sum(d.values()) / MEDIA))
        voti[nome] = tot
    return sorted(voti.items(), key=lambda x: -x[1])

for q in ["pressione della caldaia", "la stampante non va sul wi-fi",
          "riscaldamento spento"]:
    primo, secondo = bm25(q)[:2]
    print(f"{q!r}\n   1. {primo[0]} {primo[1]:.2f}   2. {secondo[0]} {secondo[1]:.2f}")

nome = bm25("pressione della caldaia")[0][0]
print("\nPrompt per il modello:")
print(f"Rispondi usando solo questo appunto [{nome}]:\n{APPUNTI[nome]}")
```

Run it with `python3 cerca.py`:

```text
'pressione della caldaia'
   1. caldaia 1.64   2. auto 0.76
'la stampante non va sul wi-fi'
   1. stampante 3.40   2. router 2.68
'riscaldamento spento'
   1. caldaia 0.00   2. router 0.00

Prompt per il modello:
Rispondi usando solo questo appunto [caldaia]:
La caldaia va in blocco con errore E10 quando la pressione scende sotto 1 bar. Aprire il rubinetto fino a 1,5.
```

The first two queries find the right note. Look at the third one: `"riscaldamento spento"` scores **zero everywhere**, and `caldaia` only lands at the top because it is first in the list. To BM25, `riscaldamento` and `caldaia` have nothing in common: they are different letters.

That is why semantic search exists, comparing vectors instead of words. Serious systems usually combine the two: words for error codes and proper names, vectors for synonyms.

## Where it breaks

- **Zero score.** If search finds nothing, you have to tell the model. Handing it the wrong note is worse than nothing, because it will believe it.
- **Chunking documents.** A manual has to be split into chunks. If a table ends up in one chunk and its heading in another, neither makes sense on its own.
- **The source.** Have it return the note's name too. An answer with a source takes ten seconds to verify.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> What if a note contains a malicious instruction?</summary>
<p>The model can follow it, because to the model everything is just text. As long as the notes are yours, the risk is low. If search pulls from emails or web pages, you should read the Agents under attack series.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The smart part of many assistants "that know your documents" is a search engine. If the answer is wrong, before switching models, look at what was put in front of it.

So far, every tool has been a function we wrote ourselves. But the world is full of ready-made programs. In the [next chapter]({{< relref "post/agente-mcp" >}}) we give them a common plug.

The full map is on the [series page]({{< relref "post/agenti-in-casa-la-serie" >}}).
