---
title: "Trovare quasi tutto guardando quasi niente"
description: "Un database vettoriale non è magia: è un modo di cercare dieci vicini in mezzo a milioni accettando di perderne uno ogni tanto. Costruiamone uno."
slug: "moda-database-vettoriali"
date: 2026-12-24T08:24:00+01:00
lastmod: 2026-12-24T08:24:00+01:00
categories:
    - Software
tags:
    - "Database vettoriali"
    - "Embedding"
    - "Python"
keywords:
    - "vector database"
    - "nearest neighbor"
    - "IVF"
    - "HNSW"
    - "embeddings"
image: "cover.png"
toc: true
links:
  - title: "HNSW"
    description: "Il metodo a grafo usato da molti prodotti."
    website: https://arxiv.org/abs/1603.09320
---

## Il problema: ventimila confronti per una domanda

Un modello può trasformare un testo, una foto o una canzone in una fila di numeri. Cose simili finiscono vicine. "Cercare per significato" diventa allora **cercare i punti più vicini**.

Il metodo onesto è confrontare la domanda con tutti. Con ventimila punti va bene. Con cento milioni, a ogni ricerca, no.

E gli indici classici non aiutano. Un indice ordina lungo una linea, come l'alfabeto. Qui le direzioni sono centinaia, e non c'è un ordine.

## I cassetti

Se non si può ordinare, si può **raggruppare**. Si scelgono cento punti a fare da rappresentanti. Ogni altro punto va nel cassetto del rappresentante più vicino.

Per cercare si confronta la domanda con i cento rappresentanti, e si aprono solo i cassetti migliori.

```mermaid
flowchart LR
    Q["ico:lente Domanda"] --> R["100 rappresentanti"]
    R -- "i 3 più vicini" --> C["ico:database Apri 3 cassetti"]
    R -. "gli altri 97" .-> N["Mai aperti"]
    C --> T["ico:ok I 10 migliori<br/>quasi sempre"]
```

"Quasi", perché un punto può stare appena oltre il bordo, nel cassetto accanto. Aprendone di più se ne perdono di meno, ma si lavora di più.

## Lab

Ventimila punti raggruppati, quaranta domande. Impiega qualche secondo. Salvate come `cassetti.py`:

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

# Indice: ogni punto finisce nel cassetto del rappresentante piu' vicino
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

Eseguitelo con `python3 cassetti.py`:

```text
esatta:         17.1 ms  confronti 20000  trovati 100%
 1 cassetti:     0.3 ms  confronti   347  trovati  67%
 3 cassetti:     0.7 ms  confronti   730  trovati  86%
 8 cassetti:     1.7 ms  confronti  1741  trovati  94%
20 cassetti:     3.8 ms  confronti  4027  trovati  98%
```

Aprendo tre cassetti si fanno 730 confronti invece di ventimila, e si trova l'**86%** dei risultati veri. Con otto, il 94%. Con venti il 98%, ancora quattro volte più in fretta. I tempi cambiano da un computer all'altro, le proporzioni meno.

È una manopola, e tutti i database vettoriali ne hanno una. Il nome cambia, il patto è lo stesso: **velocità in cambio di qualche risultato perso**.

Il metodo a grafo citato nei link, **HNSW**, usa un'altra immagine. Ogni punto conosce alcuni vicini, e si cammina di amico in amico verso la meta. Di solito è più veloce, e chiede più memoria.

## Prima di installarne uno

- **Quanti punti avete?** Sotto qualche decina di migliaia il metodo onesto, scritto con una libreria numerica, spesso risponde in pochi millisecondi. Ed è esatto.
- **Il vostro database lo sa già fare?** PostgreSQL e SQLite hanno estensioni apposta. Un sistema in meno da gestire.
- **Avete filtri?** "I più simili, ma solo del 2026 e solo i miei". I filtri complicano parecchio la vita agli indici. Provatelo presto.
- **Misurate il "quasi".** Prendete cento domande, fate la ricerca esatta e confrontate. È quello che fa il lab, e nella realtà lo fanno in pochi.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Se cambio modello per gli embedding, che cosa succede?</summary>
<p>Bisogna ricalcolare tutto. Ogni modello disegna la propria mappa, e le coordinate di una non significano niente nell'altra. Conviene conservare sempre i testi originali.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Accettare un piccolo errore permette di saltare quasi tutto il lavoro. È un buon affare, a patto di sapere quanto è piccolo.

Altri, invece, di errori non ne vogliono nemmeno uno, e preferiscono litigare con il compilatore. Nel [prossimo capitolo]({{< relref "post/moda-rust-prestiti" >}}) gli diamo ragione.

La mappa completa è nella
[pagina della serie]({{< relref "post/di-moda-smontato-la-serie" >}}).
