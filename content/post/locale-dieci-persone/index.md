---
title: "Dieci persone, una sola scheda video"
description: "Servire una richiesta alla volta spreca la macchina, servirle a gruppi fa aspettare tutti il più lento. La soluzione somiglia a un autobus con le porte sempre aperte."
slug: "locale-dieci-persone"
date: 2026-12-24T08:46:00+01:00
lastmod: 2026-12-24T08:46:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Prestazioni"
    - "Python"
keywords:
    - "continuous batching"
    - "vLLM"
    - "server LLM"
    - "coda"
image: "cover.png"
toc: true
links:
  - title: "PagedAttention"
    description: "Il lavoro dietro uno dei server più usati."
    website: https://arxiv.org/abs/2309.06180
---

## Il problema: la coda in cucina

Avete messo il modello su un computer di casa, e lo usano in quattro. Uno chiede "che tempo fa domani?". L'altro, un secondo
prima, ha chiesto un racconto di tre pagine. Il primo aspetta la fine del racconto.

Eppure la macchina ha capacità d'avanzo. Lo sappiamo dal capitolo sulla memoria: portare i pesi costa caro, usarli costa poco.
Se in quel viaggio si calcola un token per otto persone invece che per una, il tempo cambia poco.

Quindi conviene lavorare **a gruppi**. Il dubbio è come formarli.

## L'autobus

```mermaid
flowchart TB
    subgraph G["A gruppi"]
        A1["Si parte in 8"] --> A2["7 hanno finito<br/>ma restano seduti"] --> A3["Scende l'ultimo<br/>e salgono i prossimi"]
    end
    subgraph C["Continuo"]
        B1["Si parte in 8"] --> B2["ico:ok Uno finisce, scende<br/>e sale il prossimo"] --> B2
    end
```

**A gruppi**: si caricano otto richieste e si parte. Chi finisce presto resta a bordo, a occupare un posto, finché non finisce
il più lento.

**Continuo**: a ogni token si guarda chi ha finito. Scende lui, sale il primo in coda. Il viaggio non si ferma mai.

Il secondo è possibile perché un modello avanza un token alla volta: a ogni passo c'è una fermata.

## Lab

Quaranta richieste in venti secondi. Quasi tutte corte, qualcuna lunga dieci volte tanto. Salvate come `autobus.py`:

```python
import random

rng = random.Random(3)
# (istante di arrivo, token da generare)
RICHIESTE = sorted((rng.uniform(0, 20), rng.choice([20, 40, 60, 400]))
                   for _ in range(40))
POSTI = 8
GIRO = 0.02                       # un giro fa un token per ogni posto occupato

def simula(continuo):
    attesa = list(RICHIESTE)
    dentro, t, fine, giri, usati = [], 0.0, [], 0, 0
    while attesa or dentro:
        if continuo or not dentro:            # chi puo' salire, e quando
            while attesa and attesa[0][0] <= t and len(dentro) < POSTI:
                a, n = attesa.pop(0)
                dentro.append([a, n])
        if not dentro:
            t = attesa[0][0]
            continue
        t += GIRO
        giri += 1
        usati += sum(r[1] > 0 for r in dentro)
        for r in dentro:
            r[1] -= 1
            if r[1] == 0:
                fine.append(t - r[0])
        if continuo:
            dentro = [r for r in dentro if r[1] > 0]
        elif all(r[1] <= 0 for r in dentro):  # l'autobus riparte vuoto
            dentro = []
    fine.sort()
    return t, sum(fine) / len(fine), fine[int(len(fine) * .9)], usati / giri / POSTI

print("               finito in   attesa media   9 su 10 entro   posti usati")
for nome, c in (("a gruppi", False), ("continuo", True)):
    t, m, p, u = simula(c)
    print(f"{nome:12} {t:9.1f} s   {m:10.1f} s   {p:11.1f} s   {u:10.0%}")
```

Eseguitelo con `python3 autobus.py`:

```text
               finito in   attesa media   9 su 10 entro   posti usati
a gruppi          48.4 s         16.7 s          25.1 s          34%
continuo          25.9 s          4.1 s           8.5 s          64%
```

Stessa macchina, stesse richieste. L'attesa media scende da **16,7 a 4,1 secondi**. I posti usati salgono dal 34 al 64%: nel
primo caso due terzi dell'autobus viaggiavano vuoti, o con passeggeri già arrivati.

Il lab semplifica: suppone che un giro duri uguale con uno o con otto passeggeri, e ignora il tempo per leggere le domande. Nella
realtà una domanda lunghissima che sale può rallentare un istante tutti gli altri.

## In casa serve?

Se siete soli, a volte sì. Un agente che esplora tre strade insieme, o che riassume cinquanta file, fa più richieste
contemporaneamente.

Tenete però a mente la memoria: **ogni passeggero ha i suoi appunti**. Otto conversazioni vogliono otto cache. Molti programmi
dividono il contesto totale tra i posti, e aumentando i posti ciascuno si ritrova con un contesto più corto. È una sorpresa
frequente.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Una persona da sola va più lenta, se il server è pensato per tanti?</summary>
<p>Di solito no: con un posto occupato va come prima. Quando i posti si riempiono, ciascuno rallenta un po', ma la somma dei
token al secondo cresce molto.</p>
</details>
{{< /rawhtml >}}

## Conclusione

L'autobus migliore non è quello più veloce. È quello che non aspetta l'ultimo passeggero per aprire le porte.

Il sistema c'è, funziona e regge la famiglia. Resta l'obiezione di chi paga la bolletta. Nel [prossimo capitolo]({{< relref "post/locale-conviene" >}}) facciamo i conti.

La mappa completa è nella
[pagina della serie]({{< relref "post/modello-in-locale-la-serie" >}}).
