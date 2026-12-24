---
title: "Duecento passi senza alzarsi dall'autobus"
description: "Contare gli scossoni sembra ovvio, e sbaglia del doppio anche quando camminate davvero. Meglio cercare qualcosa che si ripete."
slug: "succede-conta-i-passi"
date: 2026-12-24T11:26:00+01:00
lastmod: 2026-12-24T11:26:00+01:00
categories:
    - Software
tags:
    - "Sensori"
    - "Algoritmi"
    - "Python"
keywords:
    - "contapassi"
    - "accelerometro"
    - "autocorrelazione"
image: "cover.png"
toc: true
esegui: true
links:
  - title: "Autocorrelation"
    description: "Che cosa vuol dire confrontare un segnale con sé stesso."
    website: https://en.wikipedia.org/wiki/Autocorrelation
---

## Il problema: nel telefono non ci sono piedi

Dentro il telefono c'è un **accelerometro**: un granello di silicio con una parte mobile, che sente le spinte. Fermo sul tavolo segna 9,8, perché sente la gravità. In tasca, mentre camminate, sale e scende.

Il sensore non sa che cosa sia un passo. Dà cinquanta numeri al secondo, e qualcuno deve decidere.

## Due modi di decidere

Il primo viene in mente a tutti: **ogni scossone forte è un passo**. Il secondo fa una domanda diversa: questo segnale **somiglia a sé stesso** un attimo prima? Chi cammina è regolare. Le buche no.

```mermaid
flowchart TB
    A["ico:telefono Accelerometro"] --> S["ico:allarme Supera il limite?"]
    A --> R["ico:orologio Si ripete?"]
    S --> C["Conta i colpi"]
    R --> D["Conta i giri"]
```

Per misurarlo si prende un pezzo di segnale, lo si sposta di mezzo secondo e lo si confronta con l'originale. Se coincidono, qualcosa si ripete ogni mezzo secondo. Si chiama **autocorrelazione**.

## Lab

Tre situazioni simulate: duecento passi veri, poi 105 secondi in autobus, poi il telefono sul tavolo. Premete **Esegui** qui sotto: gira nel vostro browser. Oppure salvate come `passi.py`:

```python
import math
import random

HZ = 50                                            # misure al secondo

def cammino(passi, caso, ritmo=1.9):
    """Ogni passo e' un colpo, piu' un piccolo rimbalzo. La gravita' vale 9,8."""
    n = int(passi / ritmo * HZ)
    return [9.8 + 2.6 * math.sin(2 * math.pi * ritmo * t / HZ)
            + 1.5 * math.sin(4 * math.pi * ritmo * t / HZ + 1) + caso.gauss(0, .5)
            for t in range(n)]

def autobus(secondi, caso):
    """Buche a caso: colpi forti, ma senza ritmo."""
    s, colpo = [], 0.0
    for _ in range(secondi * HZ):
        if caso.random() < .04:
            colpo = caso.uniform(3, 7)
        s.append(9.8 + colpo * caso.choice((1, -1)) + caso.gauss(0, .4))
        colpo *= .7
    return s

def soglia(s, limite=11.5):
    """Primo tentativo: un passo ogni volta che si supera il limite."""
    return sum(a <= limite < b for a, b in zip(s, s[1:]))

def ritmo(s):
    """Somiglia a se stesso, spostato di un passo? Allora qualcuno cammina."""
    passi = 0.0
    for i in range(0, len(s) - 4 * HZ + 1, 2 * HZ):
        f = s[i:i + 4 * HZ]
        m = sum(f) / len(f)
        f = [x - m for x in f]
        def simile(r):
            a, b = f[:-r], f[r:]
            return sum(x * y for x, y in zip(a, b)) / math.sqrt(
                sum(x * x for x in a) * sum(y * y for y in b))
        r = max(range(HZ // 3, HZ), key=simile)    # da uno a tre passi al secondo
        if simile(r) > .6:
            passi += 2 * HZ / r
    return round(passi)

caso = random.Random(7)
prove = [("200 passi", cammino(200, caso)), ("105 s in autobus", autobus(105, caso)),
         ("telefono fermo", [9.8 + caso.gauss(0, .3) for _ in range(105 * HZ)])]
print(f"{'':18}{'soglia':>8}{'ritmo':>8}")
for nome, s in prove:
    print(f"{nome:18}{soglia(s):8}{ritmo(s):8}")
```

Il risultato, uguale a quello di `python3 passi.py`:

```text
                    soglia   ritmo
200 passi              413     196
105 s in autobus       224       0
telefono fermo           0       0
```

Il primo metodo sbaglia due volte. In autobus regala **224 passi** a chi è seduto. E camminando ne conta 413 invece di 200, perché a ogni passo il segnale supera il limite più volte: il colpo, il rimbalzo, un tremolio.

Il secondo ne conta 196 e zero. Non misura quanto è forte il colpo, ma **ogni quanto torna**.

## Perché il vostro telefono sbaglia lo stesso

- **Quattro passi in cucina** sono troppo pochi per avere un ritmo. Molti contapassi aspettano una decina di passi prima di fidarsi, poi li aggiungono tutti insieme.
- **Il passeggino.** Con le mani ferme, l'orologio al polso sente poco o niente.
- **Lavarsi i denti** ha un ritmo splendido. Non sempre basta a distinguerlo da una passeggiata.

Quelli veri combinano più indizi e girano su un chip dedicato, che consuma pochissimo: per questo contano anche a schermo spento.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Allora i diecimila passi al giorno hanno senso?</summary>
<p>Il numero nasce dal nome di un contapassi giapponese degli anni Sessanta, non da uno studio. E con errori del genere, tra 9.700 e 10.000 non c'è differenza. Guardate l'andamento, non la cifra.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Quando un segnale è confuso, la domanda "quanto è forte?" spesso inganna. "Si ripete?" inganna molto meno.

Dai sensori alle parole. Nel [prossimo capitolo]({{< relref "post/succede-mandi-un-messaggio" >}}) mandiamo un messaggio che nemmeno chi lo consegna può leggere.

La mappa completa è nella
[pagina della serie]({{< relref "post/cosa-succede-quando-la-serie" >}}).
