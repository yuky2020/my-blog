---
title: "Togliere tre quarti di un modello senza romperlo"
description: "Da sedici bit a quattro: ogni numero diventa uno fra quindici. Perché funziona, e che cosa c'entrano i blocchi da trentadue."
slug: "locale-quattro-bit"
date: 2026-12-24T08:11:00+01:00
lastmod: 2026-12-24T08:11:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Quantizzazione"
    - "Python"
keywords:
    - "quantizzazione"
    - "Q4"
    - "GGUF"
    - "int4"
image: "cover.png"
toc: true
links:
  - title: "Specifica GGUF"
    description: "Il formato in cui vivono molti modelli quantizzati."
    website: https://github.com/ggml-org/ggml/blob/master/docs/gguf.md
---

## Il problema: numeri troppo precisi

Un modello è una montagna di numeri con molte cifre: 0,1173, -0,0331, 0,0204. A 16 bit ciascuno, otto miliardi pesano 15
GiB.

E se bastasse sapere che uno è "abbastanza grande" e un altro "circa zero"? Con 4 bit si possono scrivere sedici valori.
Il lab ne usa quindici, da -7 a +7.

## Il righello

Si prende un gruppo di numeri, si guarda il più grande e si costruisce un righello con quindici tacche. Poi ogni numero
va alla tacca più vicina. Si salvano le tacche e, una volta sola, la distanza fra loro: la **scala**.

```mermaid
flowchart LR
    A["32 pesi<br/>16 bit l'uno"] --> S["ico:regole Scala<br/>un numero solo"]
    A --> Q["32 interi<br/>da -7 a 7"]
    S --> R["ico:ingranaggi Peso = scala x intero"]
    Q --> R
```

Perché a gruppi, e non un righello unico? Perché basta **un solo numero enorme** per allargare le tacche a tutti. Con una
scala comune, un peso da 1,8 costringerebbe tutti quelli intorno a 0,05 a diventare zero.

## Lab

Seimila pesi finti, uno dei quali fuori scala. Salvate come `quantizza.py`:

```python
import random

rng = random.Random(2)
pesi = [rng.gauss(0, 0.05) for _ in range(32 * 200)]
pesi[1000] = 1.8                       # un solo peso fuori scala

def quantizza(blocco, bit):
    """Un fattore di scala per blocco, poi interi piccoli."""
    top = 2 ** (bit - 1) - 1
    scala = max(abs(x) for x in blocco) / top or 1.0
    return scala, [round(x / scala) for x in blocco]

def errore(bit, lato):
    e = 0
    for i in range(0, len(pesi), lato):
        b = pesi[i:i + lato]
        s, q = quantizza(b, bit)
        e += sum((x - s * k) ** 2 for x, k in zip(b, q))
    return (e / sum(x * x for x in pesi)) ** 0.5

s, q = quantizza(pesi[:32], 4)
print("primi pesi: ", [round(x, 3) for x in pesi[:6]])
print("interi:     ", q[:6], f" scala {s:.4f}")
print("ricostruiti:", [round(s * k, 3) for k in q[:6]])
print("\nbit  blocchi da 32  scala unica  bit reali per peso")
for bit in (8, 6, 5, 4, 3, 2):
    print(f"{bit:3}  {errore(bit, 32):13.1%}  {errore(bit, len(pesi)):11.1%}"
          f"  {bit + 16 / 32:10.1f}")
```

Eseguitelo con `python3 quantizza.py`:

```text
primi pesi:  [0.117, -0.033, 0.02, 0.007, 0.042, -0.07]
interi:      [5, -1, 1, 0, 2, -3]  scala 0.0228
ricostruiti: [0.114, -0.023, 0.023, 0.0, 0.046, -0.069]

bit  blocchi da 32  scala unica  bit reali per peso
  8           0.8%         7.5%         8.5
  6           2.7%        30.3%         6.5
  5           6.4%        62.0%         5.5
  4          10.8%        89.9%         4.5
  3          21.2%        91.1%         3.5
  2          59.7%        91.1%         2.5
```

A 4 bit con i blocchi l'errore è dell'**11%**. Con la scala unica è del **90%**: non resta quasi nulla. È la stessa
quantità di bit, spesa meglio.

L'ultima colonna spiega un mistero dei cataloghi: i file "a 4 bit" ne pesano circa 4,5. Il mezzo in più sono le scale.

Sotto i 4 bit la curva peggiora in fretta, e a 2 l'errore è del 60%. Per questo 4 è diventato il punto di equilibrio più
comune.

## Un errore dell'11% non è una catastrofe?

Meno di quanto sembri. Ogni risultato è la somma di migliaia di prodotti, e gli errori sono un po' in più e un po' in
meno: in buona parte si annullano. Il modello non perde l'11% delle conoscenze.

Qualcosa però perde, e non in modo uniforme. Di solito soffrono di più i compiti fragili, come il codice, i calcoli e le
lingue meno presenti nell'addestramento. L'italiano può risentirne più dell'inglese. I metodi moderni limitano il danno
trattando con più riguardo i pesi che contano di più.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Meglio un modello grande a 4 bit o uno piccolo a 16?</summary>
<p>A parità di memoria, di solito quello grande a 4 bit. Sotto i 3 bit il vantaggio si assottiglia. L'unico giudice serio
resta una prova sui vostri compiti.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Quantizzare è arrotondare con criterio. Il criterio sta nel gruppo: arrotondare insieme solo numeri che si somigliano.

Un modello più piccolo occupa meno. Ma c'è un secondo regalo, meno ovvio: va anche più veloce. Nel [prossimo capitolo]({{< relref "post/locale-velocita-memoria" >}}) scopriamo che la
colpa della lentezza non era del processore.

La mappa completa è nella
[pagina della serie]({{< relref "post/modello-in-locale-la-serie" >}}).
