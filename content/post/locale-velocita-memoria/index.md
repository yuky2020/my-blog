---
title: "Non è la GPU a essere lenta, è la memoria"
description: "Una divisione prevede quanti token al secondo farà un modello sul vostro computer. E spiega perché la potenza di calcolo conta meno di quanto dicano le pubblicità."
slug: "locale-velocita-memoria"
date: 2026-12-24T08:16:00+01:00
lastmod: 2026-12-24T08:16:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Hardware"
    - "Python"
keywords:
    - "token al secondo"
    - "banda di memoria"
    - "memory bandwidth"
    - "inferenza locale"
image: "cover.png"
toc: true
links:
  - title: "Fast Inference via Speculative Decoding"
    description: "Un metodo nato proprio da questo collo di bottiglia."
    website: https://arxiv.org/abs/2211.17192
---

## Il problema: il processore si annoia

Avete dodici core, il modello scrive tre parole al secondo, e la ventola urla. Istinto: serve un processore più potente.
Quasi sempre è l'istinto sbagliato.

Per scrivere **un** token, un modello deve usare quasi **tutti** i suoi pesi. Se pesa 4 GB, sono 4 GB da portare dalla
memoria al processore. Per il token dopo, altri 4. Il calcolo da fare su ogni numero è minuscolo: una moltiplicazione e una
somma.

È una cucina con dieci cuochi e una sola porta stretta per gli ingredienti.

## La divisione

```mermaid
flowchart LR
    M["ico:disco Memoria<br/>tutti i pesi"] -- "la porta stretta:<br/>GB al secondo" --> C["ico:ingranaggi Calcolo"]
    C -- "un token" --> T["ico:documento Testo"]
    T -- "e si ricomincia" --> M
```

> token al secondo, al massimo = banda della memoria ÷ peso del modello

Con 90 GB/s e un modello da 4 GB si arriva a 22 al secondo. Non è una stima della velocità vera: è il **tetto**. Sotto si
può stare, sopra no.

## Lab

Il programma misura la memoria del vostro computer con un solo core, poi applica la divisione ad alcuni casi tipici. I
valori delle altre righe sono ordini di grandezza: cercate quelli della vostra macchina. Salvate come `banda.py`:

```python
import time

def banda(mib=512, giri=6):
    a = bytearray(mib * 2**20)
    b = memoryview(bytearray(mib * 2**20))
    meglio = 1e9
    for _ in range(giri):
        t = time.perf_counter()
        b[:] = a
        meglio = min(meglio, time.perf_counter() - t)
    # una copia legge e scrive: due passaggi in memoria
    return 2 * mib * 2**20 / meglio / 1e9

mia = banda()
print(f"Questa macchina, un solo core: circa {mia:.0f} GB/s\n")

POSTI = {"questa RAM (un core)": mia, "RAM DDR5 a due canali": 90,
         "memoria unificata": 270, "scheda video media": 450,
         "scheda video top": 1800}
MODELLI = {"4 GB": 4, "18 GB": 18, "40 GB": 40}

print(f"{'token al secondo, al massimo':30}" + "".join(f"{m:>8}" for m in MODELLI))
for nome, gb in POSTI.items():
    print(f"{nome:30}" + "".join(f"{gb / m:8.1f}" for m in MODELLI.values()))
```

Eseguitelo con `python3 banda.py`:

```text
Questa macchina, un solo core: circa 13 GB/s

token al secondo, al massimo      4 GB   18 GB   40 GB
questa RAM (un core)               3.2     0.7     0.3
RAM DDR5 a due canali             22.5     5.0     2.2
memoria unificata                 67.5    15.0     6.8
scheda video media               112.5    25.0    11.2
scheda video top                 450.0   100.0    45.0
```

La prima riga è pessimista: è un core solo, con Python di mezzo. Ma il confronto tra le righe è onesto. Una scheda video
vince soprattutto perché la sua **memoria** è molte volte più larga.

E si capisce il secondo regalo della quantizzazione. Un modello a 4 bit pesa meno di un terzo, quindi a ogni token viaggia
meno di un terzo dei dati. Va più veloce anche se il calcolo non è cambiato.

## Che cosa ne viene

- **Comprando un computer**, per questo uso guardate la banda della memoria prima dei core.
- **Due banchi di RAM sono meglio di uno.** Usano due canali, e la porta raddoppia.
- **Mezzo modello sulla scheda non va a metà velocità.** La parte lenta detta il passo. Se il 20% dei pesi resta nella RAM,
  più di metà del tempo si spende lì (con 90 e 450 GB/s, circa il 56%).

## L'eccezione: leggere

Quando legge la vostra domanda, il modello può lavorare su tante parole insieme. Porta i pesi una volta e li usa per tutte.
Lì il calcolo torna a contare. Per questo un computer con molta banda e poca potenza scrive bene, ma ci mette un'eternità a
leggere un documento lungo.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Quanti token al secondo servono?</summary>
<p>Chi legge in silenzio procede a circa cinque parole al secondo, cioè più o meno otto token. Oltre i quindici la chat
sembra fluida. Un agente invece legge e scrive senza di voi: lì più è, meglio è.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Prima di comprare qualcosa, una divisione. Se il tetto è già basso, nessuna impostazione lo alzerà.

Il conto suppone che per ogni token si faccia il lavoro minimo. Senza un accorgimento se ne farebbe cento volte tanto. Nel
[prossimo capitolo]({{< relref "post/locale-cache-kv" >}}) vediamo quale.

La mappa completa è nella
[pagina della serie]({{< relref "post/modello-in-locale-la-serie" >}}).
