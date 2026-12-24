---
title: "Insegnare un mestiere cambiando l'1% dei numeri"
description: "Adattare un modello intero richiede macchine enormi. LoRA lo lascia intatto e gli mette accanto due tabelle strette, che imparano solo la differenza."
slug: "llm-lora"
date: 2026-12-24T08:42:00+01:00
lastmod: 2026-12-24T08:42:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Addestramento"
    - "Python"
keywords:
    - "LoRA"
    - "fine-tuning"
    - "adattatori"
    - "basso rango"
image: "cover.png"
toc: true
links:
  - title: "LoRA"
    description: "L'articolo originale."
    website: https://arxiv.org/abs/2106.09685
---

## Il problema: un'enciclopedia da ristampare

Volete un modello che risponda con il tono della vostra azienda. Riaddestrarlo vuol dire tenere in memoria tutti i pesi, le loro correzioni e altri
appunti: parecchie volte lo spazio che serve per usarlo. Su una scheda di casa non ci sta. E alla fine avrete una **seconda copia completa**, diversa
di pochissimo dalla prima.

È come ristampare l'enciclopedia per correggere tre voci. Meglio un foglietto delle correzioni.

## Il foglietto

LoRA congela il modello. Accanto a ogni tabella grande ne mette due piccole, una stretta e una larga, che moltiplicate danno una **correzione** da
sommare.

```mermaid
flowchart LR
    X["Ingresso"] --> W["ico:lucchetto Tabella originale<br/>4096 x 4096, ferma"]
    X --> A["A: 4096 → 16"]
    A --> B["B: 16 → 4096"]
    W --> S["Somma"]
    B --> S
    S --> Y["Uscita corretta"]
```

Perché due tabelle strette dovrebbero bastare? Perché imparare un tono o un formato non richiede di cambiare ogni connessione in modo indipendente. Di
solito la correzione ha poche direzioni importanti. Quante gliene concediamo è il **rango**: 8, 16, 32.

## Lab

Una tabella 16×16 da correggere, con una differenza che ha davvero rango 2. Alleniamo solo le due strette. Salvate come `lora.py`:

```python
import random

rng = random.Random(4)
D, RANGO = 16, 2

def matrice(r, c, scala=1.0):
    return [[rng.gauss(0, scala) for _ in range(c)] for _ in range(r)]

def per(M, x):
    return [sum(a * b for a, b in zip(r, x)) for r in M]

base = matrice(D, D, 0.3)                 # il modello originale: congelato
u, v = matrice(D, RANGO, 0.5), matrice(RANGO, D, 0.5)
nuovo = [[base[i][j] + sum(u[i][k] * v[k][j] for k in range(RANGO))
          for j in range(D)] for i in range(D)]          # come dovrebbe diventare

A = matrice(RANGO, D, 0.1)                # si allenano solo queste due
B = [[0.0] * RANGO for _ in range(D)]     # B parte da zero: all'inizio non cambia nulla

def risposta(x):
    return [b + s for b, s in zip(per(base, x), per(B, per(A, x)))]

def errore(n=200):
    r = random.Random(99)
    e = 0
    for _ in range(n):
        x = [r.gauss(0, 1) for _ in range(D)]
        e += sum((a - b) ** 2 for a, b in zip(risposta(x), per(nuovo, x))) / D
    return e / n

print(f"parametri del modello: {D * D}, da allenare: {2 * D * RANGO}")
for passo in range(401):
    if passo in (0, 50, 150, 400):
        print(f"passo {passo:5}  errore {errore():.5f}")
    x = [rng.gauss(0, 1) for _ in range(D)]
    ax = per(A, x)
    d = [a - b for a, b in zip(risposta(x), per(nuovo, x))]
    gA = [sum(d[i] * B[i][k] for i in range(D)) for k in range(RANGO)]
    for i in range(D):
        for k in range(RANGO):
            B[i][k] -= 0.02 * d[i] * ax[k]
    for k in range(RANGO):
        for j in range(D):
            A[k][j] -= 0.02 * gA[k] * x[j]

d, r = 4096, 16
print(f"\nmatrice vera {d}x{d}, rango {r}: {2 * d * r} parametri "
      f"invece di {d * d} ({2 * r / d:.1%})")
```

Eseguitelo con `python3 lora.py`:

```text
parametri del modello: 256, da allenare: 64
passo     0  errore 2.21190
passo    50  errore 0.39227
passo   150  errore 0.00518
passo   400  errore 0.00001

matrice vera 4096x4096, rango 16: 131072 parametri invece di 16777216 (0.8%)
```

L'errore va quasi a zero allenando 64 numeri invece di 256. Nel piccolo il risparmio è modesto. In una tabella vera sono 131 mila numeri invece di
quasi 17 milioni: lo **0,8%**.

Un dettaglio elegante: `B` parte da zero. Al primo passo la correzione è nulla, e il modello si comporta esattamente come prima. Si comincia da
qualcosa che funziona.

Il lab è gentile: abbiamo scelto noi una differenza di rango 2. Con un compito lontanissimo da quello originale, due tabelle strette potrebbero non
bastare.

## Perché è comodo

- **Il file è piccolo.** Megabyte invece di gigabyte.
- **Si cambia al volo.** Un solo modello in memoria, e un foglietto per il tono formale, uno per le etichette, uno per il codice.
- **Si torna indietro.** Basta togliere il foglietto.

## Quando non serve

Prima di addestrare qualcosa conviene provare strade più economiche. Per **insegnare fatti**, come il listino prezzi, di solito è meglio la ricerca nei
documenti: i fatti cambiano, e un foglietto addestrato non si aggiorna. Per **la forma**, come il tono, il formato e un'etichetta tra dieci, LoRA è
ottima, con qualche centinaio di esempi curati.

E gli esempi contano più di tutto. Cento buoni battono diecimila raccolti a caso.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> E QLoRA?</summary>
<p>È la stessa idea con il modello congelato tenuto a 4 bit. Il foglietto resta preciso, il resto occupa un quarto. È quello che ha portato
l'addestramento sulle schede di casa.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Quando la differenza è piccola, conviene salvare la differenza. Lo sanno Git, i backup incrementali e adesso anche i modelli.

Così si adatta un modello a un compito. Ma se il modello grande è troppo grande, si può travasare la sua bravura in uno piccolo? È la domanda del [prossimo capitolo]({{< relref "post/llm-distillazione" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/llm-smontati-la-serie" >}}).
