---
title: "What does 'it' refer to?"
description: "The mechanism that changed everything is a weighted average: each word looks at the others and decides whom to listen to. Computed by hand on nine words."
slug: "llm-attenzione"
date: 2026-12-24T08:27:00+01:00
lastmod: 2026-12-24T08:27:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Attention"
    - "Python"
keywords:
    - "attention"
    - "transformer"
    - "self-attention"
    - "softmax"
image: "cover-en.jpg"
toc: true
links:
  - title: "Attention Is All You Need"
    description: "The 2017 paper everything descends from."
    website: https://arxiv.org/abs/1706.03762
---

## The problem: an empty word

"The cat doesn't get on the sofa because it is tired."
"The cat doesn't get on the sofa because it is too tall."

What is "it"? In the first sentence the cat, in the second the sofa. You get it instantly, and yet the word is the same. Its meaning is not
in the word: it is **in the others**.

## Query, key, value

Attention lets every word go and fetch what it is missing. It works like a search in a library:

- the word formulates a **query**: "I'm looking for an animal";
- every other word shows a **key**, like the spine of a book: "I am an animal";
- comparing query and key gives a score;
- the scores become percentages, and those are used to mix the **values**, that is, the contents.

```mermaid
flowchart LR
    E["it<br/>looking for an animal"] -- "72%" --> G["cat"]
    E -- "4%" --> D["sofa"]
    E -- "4%" --> A["every other word"]
    G --> N["ico:ok it, updated:<br/>now it knows about cat"]
    D --> N
    A --> N
```

In the end "it" is no longer an empty word. It has become a blend, made mostly of cat.

## Lab

Nine words, with four features picked by hand. The code is in Italian: the sentence is "the cat doesn't get on the sofa because it is", and `esso` is "it". Save it as `attenzione.py`:

```python
import math

# Each word: [is an animal, is a piece of furniture, is a pronoun, is tired]
FRASE = [("il", [0, 0, 0, 0]), ("gatto", [3, 0, 0, 0]), ("non", [0, 0, 0, 0]),
         ("sale", [0, 0, 0, 0]), ("sul", [0, 0, 0, 0]), ("divano", [0, 3, 0, 0]),
         ("perche'", [0, 0, 0, 0]), ("esso", [0, 0, 3, 0]), ("e'", [0, 0, 0, 0])]

def softmax(v):
    m = max(v)
    e = [math.exp(x - m) for x in v]
    return [x / sum(e) for x in e]

def attenzione(domanda, frase, dim=4):
    voti = [sum(a * b for a, b in zip(domanda, v)) / math.sqrt(dim)
            for _, v in frase]
    pesi = softmax(voti)
    nuovo = [sum(p * v[i] for p, (_, v) in zip(pesi, frase)) for i in range(dim)]
    return pesi, nuovo

def mostra(titolo, domanda):
    pesi, nuovo = attenzione(domanda, FRASE)
    print(titolo)
    for (parola, _), p in zip(FRASE, pesi):
        print(f"  {parola:8} {p:4.0%} {'#' * round(p * 40)}")
    print("  'esso' ora vale", [round(x, 1) for x in nuovo], "\n")

mostra("...esso e' stanco: cerco un animale", [2, 0, 0, 0])
mostra("...esso e' troppo alto: cerco un mobile", [0, 2, 0, 0])

for n in (1000, 10000, 100000):
    print(f"{n:7} token -> {n * n:15,} confronti".replace(",", "."))
```

Run it with `python3 attenzione.py`:

```text
...esso e' stanco: cerco un animale
  il         4% #
  gatto     72% #############################
  non        4% #
  sale       4% #
  sul        4% #
  divano     4% #
  perche'    4% #
  esso       4% #
  e'         4% #
  'esso' ora vale [2.1, 0.1, 0.1, 0.0] 

...esso e' troppo alto: cerco un mobile
  il         4% #
  gatto      4% #
  non        4% #
  sale       4% #
  sul        4% #
  divano    72% #############################
  perche'    4% #
  esso       4% #
  e'         4% #
  'esso' ora vale [0.1, 2.1, 0.1, 0.0] 

   1000 token ->       1.000.000 confronti
  10000 token ->     100.000.000 confronti
 100000 token ->  10.000.000.000 confronti
```

Same sentence, two different queries, two different answers. And the whole mechanism is a multiplication, a sum and a division.

The simplification is big, and it has to be said: **we wrote** the features and the query. In a real model they come out of
training, and the query depends on the word itself and on the words it has already looked at. Also, the work is repeated with many
"heads" in parallel, over dozens of layers. One follows pronouns, another open quotation marks, many do things we can't
name.

## The bill

Every word looks at all the others. The last lines show what that means: with ten times more text, **a hundred times** more comparisons.
That is why a long context is expensive, and why so much research looks for shortcuts: looking only at neighbours, skipping, compressing.

When the model **writes**, there is one extra rule: each word may only look backwards. Otherwise, during training,
it would peek at the answer.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Do the attention percentages explain why the model said something?</summary>
<p>They are a clue, not an explanation. They show where one head in one layer looked, but the result comes from hundreds of
steps. Be wary of colourful maps presented as "the model's reasoning".</p>
</details>
{{< /rawhtml >}}

## Conclusion

Attention is not awareness, despite the name. It is an efficient way to let each word choose whom to be influenced by.

There is a hole, though. In the whole calculation we never used the **order** of the words. "The dog bites the man" and "the man bites the dog"
would give the same numbers. The [next chapter]({{< relref "post/llm-posizione" >}}) takes care of that.

The full map is on the
[series page]({{< relref "post/llm-smontati-la-serie" >}}).
