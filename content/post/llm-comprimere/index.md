---
title: "Indovinare è comprimere"
description: "Un modello che prevede bene la prossima lettera è anche un ottimo zip. Il legame tra le due cose, e che cosa significa \"perplessità\"."
slug: "llm-comprimere"
date: 2026-12-24T08:37:00+01:00
lastmod: 2026-12-24T08:37:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Teoria dell'informazione"
    - "Python"
keywords:
    - "perplessità"
    - "entropia"
    - "compressione"
    - "cross-entropy"
image: "cover.png"
toc: true
links:
  - title: "A Mathematical Theory of Communication"
    description: "Storia e contenuto dell'articolo di Shannon del 1948."
    website: https://en.wikipedia.org/wiki/A_Mathematical_Theory_of_Communication
---

## Il problema: un voto per chi indovina

Due modelli completano la stessa frase in due modi diversi, entrambi sensati. Qual è il migliore? Serve una misura che non dipenda dal gusto.

L'ha trovata Claude Shannon nel 1948, parlando di telegrafi: **quanto siete sorpresi?**

## La sorpresa ha un prezzo

Se il modello dava alla lettera giusta il 100%, nessuna sorpresa: zero bit. Se le dava il 50%, serve un bit, cioè un sì o un no. Al 25% ne servono
due. In generale, meno se l'aspettava, più bit costa.

```mermaid
flowchart LR
    M["ico:ingranaggi Modello"] -- "probabilità di ogni lettera" --> C["ico:pacchetto Compressore"]
    T["ico:documento Testo vero"] --> C
    C -- "attesa: pochi bit" --> F["ico:disco File piccolo"]
    C -- "sorprendente: molti bit" --> F
```

Ed ecco il legame. Dopo "il gatt" quasi tutti direbbero "o". Quindi quella "o" si può quasi **non scrivere**: chi decomprime, con lo stesso
modello, la indovinerebbe da solo. Un modello che prevede bene produce file piccoli. Sono la stessa abilità.

## Lab

Diecimila lettere di frasi ripetitive. Il modello prevede ogni lettera guardando le precedenti, e impara mentre legge. Contiamo i bit. Salvate come
`sorpresa.py`:

```python
import bz2
import lzma
import math
from collections import Counter, defaultdict

SOGGETTI = ["il gatto", "la vicina", "il postino", "mia nonna", "il cane"]
VERBI = ["guarda", "cerca", "saluta", "aspetta"]
COSE = ["la porta", "il treno", "la pioggia", "il pane", "la luna"]
TESTO = " ".join(f"{SOGGETTI[i * 7 % 5]} {VERBI[i * i % 4]} {COSE[i * i * i % 5]}."
                 for i in range(400))

def bit_per_lettera(memoria):
    """Prevede ogni lettera dalle precedenti, imparando strada facendo.
    Il costo di una lettera e' -log2 della probabilita' che le aveva dato."""
    alfabeto = len(set(TESTO))
    visti = defaultdict(Counter)
    bit = 0.0
    for i, c in enumerate(TESTO):
        t = visti[TESTO[max(0, i - memoria):i]]
        p = (t[c] + 0.05) / (sum(t.values()) + 0.05 * alfabeto)
        bit += -math.log2(p)
        t[c] += 1
    return bit / len(TESTO)

n = len(TESTO)
print(f"{n} lettere, 8 bit ciascuna\n")
print("memoria   bit per lettera   perplessita'   file compresso")
for m in (0, 1, 2, 4, 8):
    b = bit_per_lettera(m)
    print(f"{m:7}   {b:15.2f}   {2 ** b:12.1f}   {b * n / 8:8.0f} byte")
print(f"\nper confronto: bzip2 {len(bz2.compress(TESTO.encode()))} byte, "
      f"xz {len(lzma.compress(TESTO.encode()))} byte")
```

Eseguitelo con `python3 sorpresa.py`:

```text
10439 lettere, 8 bit ciascuna

memoria   bit per lettera   perplessita'   file compresso
      0              3.73           13.3       4866 byte
      1              1.91            3.8       2492 byte
      2              0.72            1.7        945 byte
      4              0.33            1.3        433 byte
      8              0.27            1.2        347 byte

per confronto: bzip2 227 byte, xz 220 byte
```

Senza memoria servono 3,73 bit per lettera. Guardandone otto si scende a **0,27**, e il file passa da diecimila byte a circa 350.

La colonna **perplessità** è lo stesso numero detto in un altro modo: tra quante lettere il modello è indeciso, in media. Da 13 a 1,2. È la misura
che si trova negli articoli scientifici, di solito calcolata sui token.

I programmi classici in fondo vincono ancora, con circa 220 byte. Il nostro testo è pieno di frasi intere ripetute, che loro copiano in blocco, mentre
il nostro modello guarda solo otto lettere indietro.

## Che cosa si impara comprimendo

Per comprimere bene bisogna trovare regolarità. Prima quelle facili: le lettere frequenti. Poi l'ortografia, la grammatica. E alla fine, per indovinare
la parola dopo "la capitale del Portogallo è", conviene sapere la geografia.

Qui sta l'intuizione dietro i modelli grandi. Nessuno insegna loro la geografia: gli si chiede di essere meno sorpresi.

Bisogna però ricordare che cosa **non** misura. Un testo falso ma scritto come tanti altri sorprende poco. Una verità rara sorprende molto.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Si usa davvero un modello per comprimere?</summary>
<p>Esistono dimostrazioni, e il risultato è notevole. Il problema pratico è che chi decomprime deve avere lo stesso identico modello, grande qualche
gigabyte, e impiega molto tempo. Per una foto o un documento, i formati soliti vanno benissimo.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Prevedere, comprimere e imparare sono tre nomi per un solo gesto: trovare una struttura e smettere di ripeterla.

Adesso abbiamo un modello generico e bravo. Vorremmo che scrivesse come noi, senza rifarlo da capo. Nel [prossimo capitolo]({{< relref "post/llm-lora" >}}) lo correggiamo cambiando meno dell'1% dei
numeri.

La mappa completa è nella
[pagina della serie]({{< relref "post/llm-smontati-la-serie" >}}).
