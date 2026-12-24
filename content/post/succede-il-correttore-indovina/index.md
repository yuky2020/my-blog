---
title: "Avete scritto \"cssa\". Casa o cosa?"
description: "Il correttore non sa l'italiano. Sa quali tasti sono vicini, quali parole sono comuni e quale parola c'era prima."
slug: "succede-il-correttore-indovina"
date: 2026-12-24T11:28:00+01:00
lastmod: 2026-12-24T11:28:00+01:00
categories:
    - Software
tags:
    - "Tastiera"
    - "Algoritmi"
    - "Python"
keywords:
    - "correttore automatico"
    - "distanza di Levenshtein"
    - "tastiera"
image: "cover.png"
toc: true
esegui: true
links:
  - title: "How to Write a Spelling Corrector"
    description: "Il classico di Peter Norvig, in poche righe di Python."
    website: https://norvig.com/spell-correct.html
---

## Il problema: il dito è largo

I tasti sullo schermo sono larghi pochi millimetri, il polpastrello più di un centimetro. Ogni parola contiene qualche errore, e quasi non ve ne accorgete perché qualcuno li ripara mentre scrivete.

Quel qualcuno però deve scegliere. "Cssa" può essere *casa* o *cosa*. Entrambe distano una lettera.

## Tre indizi

```mermaid
flowchart LR
    S["ico:telefono cssa"] --> D["ico:lente Quanto è lontana?<br/>i tasti vicini costano meno"]
    S --> F["ico:database Quanto è comune?"]
    S --> C["ico:documento Che parola c'era prima?"]
    D --> V["ico:regole Voto"]
    F --> V
    C --> V
    V --> R["ico:ok casa"]
```

Il primo è la **distanza**: quante lettere bisogna cambiare, togliere o aggiungere. Con una correzione: la `a` sta accanto alla `s`, quindi scambiarle costa poco. La `o` è dall'altra parte della tastiera.

Il secondo è la **frequenza**: tra due parole possibili, meglio quella che si usa di più. Il terzo è il **contesto**, cioè la parola prima.

## Lab

Un vocabolario minuscolo, ricavato da poche frasi. Il numero accanto a ogni parola è il voto: più è basso, meglio è. Premete **Esegui** qui sotto: gira nel vostro browser. Oppure salvate come `correttore.py`:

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

Il risultato, uguale a quello di `python3 correttore.py`:

```text
a cssa   -> casa    [(-0.8, 'casa'), (1.1, 'cosa')]
che cssa   -> casa    [(0.0, 'casa'), (0.3, 'cosa')]
il pame   -> pane    [(-0.6, 'pane'), (1.0, 'cane')]
il xane   -> cane    [(-0.5, 'cane'), (0.4, 'pane'), (1.8, 'che')]
al mate   -> mare    [(-0.6, 'mare')]
la ciosa  -> cosa    [(-0.2, 'cosa')]
```

Dopo "a", la scelta è netta: *casa* −0,8, *cosa* 1,1. Dopo "che" vince ancora *casa*, ma di pochissimo: **0,0 contro 0,3**. Il contesto spingeva verso *cosa*, il dito verso *casa*, e ha vinto il dito.

Era giusto? Dipende da voi. "Che cosa" è molto più probabile, e basta alzare un poco il peso del contesto per ribaltare il risultato. Quel numero, 0,8, **l'ho scelto io**. In un correttore vero si impara da una montagna di frasi.

## Quando fa danni

- **I nomi.** Cognomi, dialetto, sigle: quello che è raro viene "corretto" in qualcosa di comune. Per questo la tastiera impara le parole che le rifiutate.
- **L'errore giusto.** "Ti amo" al posto di "ti chiamo" è italiano perfetto. Nessun dizionario lo segnala.
- **Quello che impara resta.** Una tastiera sa tutto quello che scrivete. Prima di installarne una nuova guardate che permessi chiede, soprattutto l'accesso completo o alla rete.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Oggi non fa tutto l'intelligenza artificiale?</summary>
<p>Le tastiere recenti usano piccoli modelli linguistici, che guardano tutta la frase e non solo la parola prima. Gli indizi restano questi tre: è il terzo a essere diventato molto più bravo.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il correttore non trova la parola giusta. Trova la più probabile, e quasi sempre è la stessa cosa.

Anche le foto sopportano qualche sbaglio, purché sia quello giusto. Nel [prossimo capitolo]({{< relref "post/succede-salvi-una-foto" >}}) ne buttiamo via quasi tutta una.

La mappa completa è nella
[pagina della serie]({{< relref "post/cosa-succede-quando-la-serie" >}}).
