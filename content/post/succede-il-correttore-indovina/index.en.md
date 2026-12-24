---
title: "You typed 'cssa'. Casa or cosa?"
description: "The autocorrector doesn't know Italian. It knows which keys are close together, which words are common and which word came before."
slug: "succede-il-correttore-indovina"
date: 2026-12-24T11:28:00+01:00
lastmod: 2026-12-24T11:28:00+01:00
categories:
    - Software
tags:
    - "Keyboard"
    - "Algorithms"
    - "Python"
keywords:
    - "autocorrect"
    - "Levenshtein distance"
    - "keyboard"
image: "cover-en.jpg"
toc: true
esegui: true
links:
  - title: "How to Write a Spelling Corrector"
    description: "Peter Norvig's classic, in a few lines of Python."
    website: https://norvig.com/spell-correct.html
---

## The problem: your finger is wide

The keys on the screen are a few millimetres wide, your fingertip more than a centimetre. Every word contains some mistake, and you barely notice because someone fixes them while you type.

That someone has to choose, though. "Cssa" could be *casa* (house) or *cosa* (thing). Both are one letter away. The examples here are in Italian, but the method works in any language.

## Three clues

```mermaid
flowchart LR
    S["ico:telefono cssa"] --> D["ico:lente How far is it?<br/>neighbouring keys cost less"]
    S --> F["ico:database How common is it?"]
    S --> C["ico:documento Which word came before?"]
    D --> V["ico:regole Score"]
    F --> V
    C --> V
    V --> R["ico:ok casa"]
```

The first is **distance**: how many letters you need to change, remove or add. With one correction: `a` sits next to `s`, so swapping them costs little. `o` is on the other side of the keyboard.

The second is **frequency**: between two possible words, better the one used more. The third is **context**, that is the previous word.

## Lab

A tiny vocabulary, built from a few sentences. The number next to each word is its score: the lower, the better. Press **Run** below: it runs in your browser. Or save it as `correttore.py`:

```python
from collections import Counter

FRASI = """ci vediamo domani a casa . vado a casa . la cosa piu bella . che cosa fai .
domani vado al mare . il mare e bello . la casa e grande . ho una cosa da dire .
vado al bar . il cane e a casa . il pane e buono . compro il pane . porta il cane al mare .
mangio il pane . a casa domani . che cosa mangi""".split()
PAROLE = Counter(FRASI)
COPPIE = Counter(zip(FRASI, FRASI[1:]))
TASTI = {t: (x + y * .5, y) for y, r in enumerate(("qwertyuiop", "asdfghjkl", "zxcvbnm"))
         for x, t in enumerate(r)}

def costo_tasto(a, b):
    """Sbagliare con il tasto accanto e' facile, con uno lontano no."""
    if a == b:
        return 0
    (x, y), (u, v) = TASTI[a], TASTI[b]
    return .5 if abs(x - u) <= 1.1 and abs(y - v) <= 1 else 1.5

def distanza(a, b):
    riga = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prima, riga[0] = riga[0], i
        for j, y in enumerate(b, 1):
            meglio = min(riga[j] + 1, riga[j - 1] + 1, prima + costo_tasto(x, y))
            prima, riga[j] = riga[j], meglio
    return riga[-1]

def correggi(prima, scritta):
    voti = []
    for p, n in PAROLE.items():
        if p != "." and (d := distanza(scritta, p)) <= 2:
            voti.append((round(d - .1 * n - .8 * (COPPIE[prima, p] > 0), 2), p))
    return sorted(voti)[:3]

for prima, scritta in (("a", "cssa"), ("che", "cssa"), ("il", "pame"), ("il", "xane"),
                       ("al", "mate"), ("la", "ciosa")):
    voti = correggi(prima, scritta)
    print(f"{prima} {scritta:6} -> {voti[0][1]:6} ", voti)
```

The result, the same as `python3 correttore.py`:

```text
a cssa   -> casa    [(-0.8, 'casa'), (1.1, 'cosa')]
che cssa   -> casa    [(0.0, 'casa'), (0.3, 'cosa')]
il pame   -> pane    [(-0.6, 'pane'), (1.0, 'cane')]
il xane   -> cane    [(-0.5, 'cane'), (0.4, 'pane'), (1.8, 'che')]
al mate   -> mare    [(-0.6, 'mare')]
la ciosa  -> cosa    [(-0.2, 'cosa')]
```

After "a", the choice is clear: *casa* −0.8, *cosa* 1.1. After "che", *casa* still wins, but only just: **0.0 against 0.3**. The context was pushing towards *cosa*, the finger towards *casa*, and the finger won.

Was it right? That depends on you. "Che cosa" (what) is far more likely, and raising the weight of context a little is enough to flip the result. That number, 0.8, **I picked myself**. In a real autocorrector it is learned from a mountain of sentences.

## When it does damage

- **Names.** Surnames, dialect, acronyms: whatever is rare gets "corrected" into something common. That's why the keyboard learns the words you reject its fix for.
- **The right mistake.** "Ti amo" (I love you) in place of "ti chiamo" (I'll call you) is perfect Italian. No dictionary flags it.
- **What it learns stays.** A keyboard knows everything you type. Before installing a new one, look at which permissions it asks for, especially full access or network access.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Doesn't artificial intelligence do all of this now?</summary>
<p>Recent keyboards use small language models, which look at the whole sentence and not just the previous word. The clues are still these three: it's the third one that has become much better.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The autocorrector doesn't find the right word. It finds the most likely one, and almost always it's the same thing.

Photos also put up with a few errors, as long as they are the right ones. In the [next chapter]({{< relref "post/succede-salvi-una-foto" >}}) we throw away almost an entire one.

The full map is on the
[series page]({{< relref "post/cosa-succede-quando-la-serie" >}}).
