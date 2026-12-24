---
title: "Il GPS non sa dove siete. Ve lo calcolate voi"
description: "I satelliti ripetono soltanto che ore sono. La posizione esce da quattro ritardi, e uno serve a correggere l'orologio che avete in tasca."
slug: "succede-il-telefono-sa-dove-sei"
date: 2026-12-24T11:23:00+01:00
lastmod: 2026-12-24T11:23:00+01:00
categories:
    - Software
tags:
    - "GPS"
    - "Python"
    - "Matematica"
keywords:
    - "GPS"
    - "trilaterazione"
    - "satelliti"
    - "orologi"
image: "cover.png"
toc: true
esegui: true
links:
  - title: "GPS"
    description: "La spiegazione interattiva di Bartosz Ciechanowski, con modelli da ruotare."
    website: https://ciechanow.ski/gps/
---

## Il problema: nessuno vi sta guardando

Si dice "il satellite mi ha localizzato". È il contrario. I satelliti GPS trasmettono e basta, come una radio, e non sanno che esistete. Per questo il GPS funziona anche in modalità aereo.

Il messaggio che ripetono, all'osso, è: *sono il satellite tale, sono qui, sono le ore tali*. Tutto il resto lo fa il telefono.

## Il ritardo diventa distanza

Il messaggio viaggia alla velocità della luce. Se arriva in ritardo di 70 millesimi di secondo, il satellite è a circa 21.000 chilometri. Con tre distanze si trova un punto.

C'è un guaio. I satelliti hanno orologi atomici, voi un pezzetto di quarzo. Se sbaglia di un **milionesimo** di secondo, la distanza sbaglia di 300 metri.

```mermaid
flowchart LR
    S1["ico:orologio Satellite 1"] --> T["ico:telefono Telefono<br/>quattro ritardi"]
    S2["ico:orologio Satellite 2"] --> T
    S3["ico:orologio Satellite 3"] --> T
    S4["ico:orologio Satellite 4"] --> T
    T --> P["ico:globo Dove sono"]
    T --> O["ico:ok Che ore sono davvero"]
```

La soluzione è elegante. L'errore dell'orologio è lo stesso per tutti i satelliti, quindi è **una quarta incognita**. Per quattro incognite servono quattro satelliti.

## Lab

Qui sotto il codice gira davvero: premete **Esegui**, e Python parte nel vostro browser senza installare niente. Con **Modifica** potete cambiare i numeri.

Quattro satelliti in posizioni verosimili, un telefono dalle parti di Roma con l'orologio avanti di un millisecondo. Si parte dal centro della Terra e si corregge il tiro. Se preferite il vostro computer, salvate come `satelliti.py`:

```python
from math import dist

C = 299_792.458                                    # km al secondo
SATELLITI = [(15600, 7540, 20140), (18760, 2750, 18610),
             (17610, 14630, 13480), (19170, 610, 18390)]   # km
VERO = (4642.0, 1028.0, 4236.0)                    # dalle parti di Roma
RITARDO = 0.001                                    # orologio avanti di un millisecondo

# Il telefono misura solo tempi: ora di arrivo meno ora scritta nel messaggio.
misure = [C * (dist(s, VERO) / C + RITARDO) for s in SATELLITI]

def risolvi(a, b):
    """Sistema lineare, metodo di Gauss."""
    n, m = len(b), [r[:] + [v] for r, v in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    return [m[i][n] / m[i][i] for i in range(n)]

def posizione(quanti, giri=8):
    stima = [0.0] * quanti                         # partenza: il centro della Terra
    for giro in range(giri):
        righe, scarti = [], []
        for s, misura in zip(SATELLITI[:quanti], misure):
            d = dist(s, stima[:3])
            righe.append(([(stima[i] - s[i]) / d for i in range(3)] + [1.0])[:quanti])
            scarti.append(misura - d - (stima[3] if quanti == 4 else 0))
        stima = [x + dx for x, dx in zip(stima, risolvi(righe, scarti))]
        if quanti == 4 and giro < 5:
            print(f"  giro {giro + 1}: errore {dist(stima[:3], VERO):12.6f} km")
    return stima

print("quattro satelliti:")
s = posizione(4)
print(f"  orologio del telefono avanti di {s[3] / C * 1000:.6f} millisecondi")
print(f"tre satelliti, orologio creduto giusto: errore {dist(posizione(3), VERO):.0f} km")
print(f"un milionesimo di secondo vale {C / 1e6 * 1000:.0f} metri")
```

Il risultato, uguale a quello di `python3 satelliti.py`:

```text
quattro satelliti:
  giro 1: errore  1928.049749 km
  giro 2: errore   172.585016 km
  giro 3: errore     1.393148 km
  giro 4: errore     0.000091 km
  giro 5: errore     0.000000 km
  orologio del telefono avanti di 1.000000 millisecondi
tre satelliti, orologio creduto giusto: errore 317 km
un milionesimo di secondo vale 300 metri
```

Partendo da oltre seimila chilometri di distanza, in quattro giri l'errore scende sotto i dieci centimetri. In più il telefono ha scoperto l'ora esatta. Fidandosi del proprio orologio, invece, finisce **a 317 chilometri**.

### Provate a romperlo

- **Un orologio pessimo.** Mettete `RITARDO = 1`, un secondo intero. Con quattro satelliti la posizione resta giusta: l'errore finisce tutto nella quarta incognita.
- **Un altro posto.** Cambiate `VERO` con le coordinate di un altro punto, per esempio `(4201.0, 172.0, 4780.0)`, dalle parti di Parigi.

## Il mondo vero disturba

- **L'aria rallenta il segnale.** L'atmosfera aggiunge metri di errore, e i telefoni recenti ne tolgono una parte ascoltando due frequenze.
- **I palazzi fanno eco.** In una via stretta il segnale rimbalza e la strada sembra più lunga. Ecco perché il puntino salta sul marciapiede opposto.
- **All'inizio è lento.** Per sapere dove sono i satelliti bisogna ascoltarli per una trentina di secondi. I telefoni barano: scaricano le orbite da internet, e per questo il puntino compare subito.
- **Einstein presenta il conto.** Gli orologi in orbita corrono più dei nostri di circa 38 milionesimi di secondo al giorno. Senza correzione, l'errore crescerebbe di chilometri ogni giorno.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> E allora chi sa dove sono?</summary>
<p>Le app a cui avete dato il permesso. Il calcolo è privato, quello che il telefono fa del risultato no. Al chiuso, poi, usa le reti Wi-Fi e le antenne vicine, e spesso per farlo chiede aiuto a un server.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il GPS è un sistema per distribuire l'ora. La posizione è un effetto collaterale, molto ben riuscito.

Sapete dove siete. Per sapere come arrivare a destinazione serve un'altra idea, nel [prossimo capitolo]({{< relref "post/succede-la-mappa-trova-la-strada" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/cosa-succede-quando-la-serie" >}}).
