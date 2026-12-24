---
title: "Far leggere i propri appunti a un modello"
description: "Il modello non sa che codice d'errore ha la vostra caldaia. Un motore di ricerca di venti righe glielo mette sotto il naso."
slug: "agente-cercare-appunti"
date: 2026-12-24T08:20:00+01:00
lastmod: 2026-12-24T08:20:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "RAG"
    - "Python"
keywords:
    - "RAG"
    - "BM25"
    - "ricerca testuale"
    - "documenti locali"
image: "cover.png"
toc: true
links:
  - title: "Okapi BM25"
    description: "La formula, con la sua storia."
    website: https://en.wikipedia.org/wiki/Okapi_BM25
---

## Il problema: sa tutto, tranne le vostre cose

Chiedete a un modello che cosa fare con l'errore E10 della caldaia. Risponderà qualcosa di plausibile, tratto da
mille caldaie diverse. La risposta giusta è nel vostro file di appunti, che lui non ha mai visto.

Riaddestrarlo per un file di testo è assurdo. Incollargli tutti gli appunti a ogni domanda costa troppo. Resta la
terza via: **cercare prima, chiedere dopo**. La sigla che va di moda è RAG, *retrieval-augmented generation*.

```mermaid
flowchart LR
    D["ico:utente Domanda"] --> C["ico:lente Ricerca"]
    A["ico:documento I vostri appunti"] --> C
    C -- "i due o tre brani migliori" --> P["Prompt"]
    D --> P
    P --> M["ico:ingranaggi Modello"]
```

## Che cosa vuol dire "migliore"

Contare le parole in comune non basta: "la" e "il" sono ovunque. La formula classica, **BM25**, aggiunge tre idee
di buon senso:

- una parola **rara** vale più di una comune;
- ripetere una parola aiuta, ma **sempre meno**;
- un documento **lungo** contiene più parole per caso, quindi va un po' penalizzato.

Ha trent'anni, non richiede una scheda video, e resta un punto di partenza difficile da battere.

## Lab

Quattro appunti e tre domande. Salvate come `cerca.py`:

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

Eseguitelo con `python3 cerca.py`:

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

Le prime due domande trovano l'appunto giusto. Guardate la terza: "riscaldamento spento" prende **zero ovunque**,
e la caldaia compare in cima solo perché è la prima della lista. Per BM25 riscaldamento e caldaia non hanno nulla
in comune: sono lettere diverse.

È il motivo per cui esiste la ricerca per significato, che confronta vettori invece di parole. I sistemi seri di
solito usano le due insieme: le parole per i codici e i nomi propri, i vettori per i sinonimi.

## Dove si rompe

- **Voto zero.** Se la ricerca non trova nulla, bisogna dirlo al modello. Passargli l'appunto sbagliato è peggio di
  niente, perché lui ci crederà.
- **Il taglio dei documenti.** Un manuale va diviso in brani. Se la tabella finisce in un brano e il titolo in un
  altro, nessuno dei due ha senso da solo.
- **La fonte.** Fatevi restituire anche il nome dell'appunto. Una risposta con la fonte si controlla in dieci
  secondi.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> E se un appunto contiene un'istruzione malevola?</summary>
<p>Il modello può seguirla, perché per lui tutto è testo. Finché gli appunti sono vostri il rischio è basso. Se la
ricerca pesca da email o pagine web, conviene leggere la serie sugli agenti sotto attacco.</p>
</details>
{{< /rawhtml >}}

## Conclusione

La parte intelligente di molti assistenti "che conoscono i vostri documenti" è un motore di ricerca. Se la risposta
è sbagliata, prima di cambiare modello guardate che cosa gli è stato messo davanti.

Finora ogni strumento era una funzione scritta da noi. Ma il mondo è pieno di programmi già pronti. Nel [prossimo capitolo]({{< relref "post/agente-mcp" >}}) gli
diamo una presa comune.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-in-casa-la-serie" >}}).
