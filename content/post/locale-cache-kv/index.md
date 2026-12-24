---
title: "Gli appunti che un modello prende mentre vi legge"
description: "Senza cache, ogni parola nuova costringe a rileggere tutto dall'inizio. Con la cache, 29.900 passaggi diventano 249, e il testo è identico."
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
image: "cover.png"
toc: true
links:
  - title: "PagedAttention"
    description: "La cache KV trattata come la memoria di un sistema operativo."
    website: https://arxiv.org/abs/2309.06180
---

## Il problema: rileggere il libro a ogni parola

Un modello scrive un token alla volta. Per scegliere il prossimo deve guardare **tutti** i precedenti. Al millesimo token ne
guarda 999, al successivo 1000.

Fatto alla lettera, è come rileggere il romanzo dalla prima pagina prima di scrivere ogni parola.

## Che cosa si può conservare

Di ogni parola il modello calcola due schede: una **chiave**, che dice di che cosa parla, e un **valore**, che contiene
l'informazione. La parola nuova confronta la propria domanda con tutte le chiavi, e raccoglie i valori più utili.

Il passato però non cambia. La scheda della terza parola è la stessa adesso e fra mille parole. Quindi si scrive una volta e
si tiene.

```mermaid
flowchart LR
    N["Parola nuova"] --> D["Domanda"]
    N --> S["Chiave e valore"]
    S --> C["ico:database Cache KV"]
    C -- "tutte le schede passate" --> A["ico:lente Confronto"]
    D --> A
    A --> P["ico:documento Prossima parola"]
```

## Lab

Un'attenzione vera, in miniatura, con pesi a caso: il testo prodotto non ha senso, ma i conti sono quelli. Salvate come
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
        K = [per(W["K"], EMB[t]) for t in testo]      # rifa' tutto ogni volta
        V = [per(W["V"], EMB[t]) for t in testo]
        lavoro += len(testo)
        testo = testo + [scegli(attenzione(per(W["Q"], EMB[testo[-1]]), K, V))]
    return testo, lavoro

def con(testo, n):
    K, V, lavoro = [], [], 0
    for _ in range(n):
        for t in testo[len(K):]:                      # solo i token nuovi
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

Eseguitelo con `python3 cache.py`:

```text
senza   29900 token elaborati   1.17 s
con       249 token elaborati   0.07 s
stesso testo: True
```

Da **29.900** passaggi a **249**, e l'ultima riga è la più importante: il testo è lo stesso. La cache non è
un'approssimazione. È soltanto non rifare un conto già fatto.

Il divario cresce con la lunghezza. Senza cache il lavoro sale col quadrato, con la cache in linea retta.

## Il prezzo e il trucco

Il prezzo è la memoria, come abbiamo visto nel primo capitolo della serie: gli appunti di un testo lungo possono pesare più
del modello.

Il trucco è che gli appunti si possono **riusare tra una richiesta e l'altra**. Se due domande cominciano con le stesse
diecimila parole, la seconda parte già a metà strada. Vale però solo se l'inizio è identico, fino all'ultimo carattere.

Da qui un consiglio pratico per chi costruisce agenti: le parti fisse all'inizio, quelle che cambiano in fondo. Mettere data e
ora nella prima riga del prompt butta via la cache a ogni giro.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché il primo token arriva dopo un'attesa, e gli altri scorrono?</summary>
<p>Durante l'attesa il modello legge la domanda e compila le schede di tutte le parole. Dopo, ne aggiunge una alla volta. Se
la domanda è lunga, l'attesa si sente.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Molte ottimizzazioni sono questa: accorgersi che una cosa non cambia più, e smettere di ricalcolarla.

Tutto questo, pesi compresi, deve stare in un file da scaricare. Nel [prossimo capitolo]({{< relref "post/locale-dentro-gguf" >}}) ne apriamo uno, byte per byte.

La mappa completa è nella
[pagina della serie]({{< relref "post/modello-in-locale-la-serie" >}}).
