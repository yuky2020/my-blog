---
title: "Un modello linguistico in dieci righe"
description: "Contare quale parola segue un'altra basta per scrivere frasi quasi italiane. Il modello più piccolo del mondo, con gli stessi difetti di quelli grandi."
slug: "llm-indovinare"
date: 2026-12-24T08:12:00+01:00
lastmod: 2026-12-24T08:12:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Python"
    - "Statistica"
keywords:
    - "bigrammi"
    - "modello di linguaggio"
    - "catena di Markov"
    - "generazione testo"
image: "cover.png"
toc: true
links:
  - title: "Speech and Language Processing"
    description: "Il capitolo sugli n-grammi di Jurafsky e Martin."
    website: https://web.stanford.edu/~jurafsky/slp3/
---

## Il problema: che cosa vuol dire "linguistico"

Un modello linguistico risponde a una domanda sola: **dato questo testo, che cosa viene dopo?** Non "è vero?", non "è utile?". Che
cosa viene dopo.

Tutto il resto, la chat, il codice, le traduzioni, nasce ripetendo quella domanda. Si può costruirne uno in dieci righe,
contando.

## Contare

Si prende un testo e, per ogni parola, si annota quale la segue. Dopo "sul" c'è "divano" due volte, "tappeto" una, "tavolo" una,
"tetto" una. Fatto: la tabella è il modello.

```mermaid
flowchart LR
    S["sul"] -- "2 su 5" --> D["divano"]
    S -- "1 su 5" --> T["tappeto"]
    S -- "1 su 5" --> V["tavolo"]
    S -- "1 su 5" --> E["tetto"]
```

Per scrivere si parte da una parola, si estrae a sorte la successiva secondo i conteggi, e si continua da lì.

## Lab

Dodici frasi di addestramento. Salvate come `prossima.py`:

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

Eseguitelo con `python3 prossima.py`:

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

Con **una parola** di memoria nasce "la pioggia cade sul divano": non era nel testo, è grammaticale, ed è un po' poetica. Poi però
"il tetto ." e la frase muore. Il modello ricorda solo l'ultima parola.

Con **due parole** le frasi migliorano: "il cane salta sul divano . il cane dorme sul". Con **quattro** il modello ha smesso di
inventare. Solo il 2% dei contesti lascia una scelta, e lui ripete a memoria quello che ha letto.

## Il muro

È un dilemma vero. Con poca memoria si inventa troppo, con molta si copia. E allungare la memoria non basta: le sequenze possibili
esplodono. Quasi ogni frase di dieci parole che direte oggi non è mai stata scritta prima. In nessuna tabella c'è la riga
giusta.

Serve qualcosa che capisca che "il gatto dorme" e "il micio riposa" **si somigliano**, e che quello che vale per una frase valga
per l'altra. Una tabella non lo sa fare: per lei sono righe diverse.

Le reti neurali nascono qui: al posto della tabella, una funzione che riceve testi mai visti e risponde comunque.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Quindi anche i modelli grandi ripetono quello che hanno letto?</summary>
<p>In parte. Frasi celebri o testi comparsi molte volte possono uscire quasi identici, ed è un problema di privacy e di diritto
d'autore. Ma il grosso di quello che scrivono non è una copia: è una generalizzazione, giusta o sbagliata.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il modello più piccolo e quello più grande fanno lo stesso mestiere. Cambia che cosa usano per ricordare: uno una tabella, l'altro
miliardi di manopole.

E chi le regola, quelle manopole? Nel [prossimo capitolo]({{< relref "post/llm-imparare" >}}) ne regoliamo nove, senza toccarle a mano.

La mappa completa è nella
[pagina della serie]({{< relref "post/llm-smontati-la-serie" >}}).
