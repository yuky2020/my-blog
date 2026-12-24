---
title: "Il QR macchiato di caffè si legge lo stesso"
description: "Un codice strappato in un angolo funziona ancora, perché le lettere mancanti si ricalcolano. Basta far passare una curva per qualche punto."
slug: "succede-inquadri-un-qr"
date: 2026-12-24T11:22:00+01:00
lastmod: 2026-12-24T11:22:00+01:00
categories:
    - Software
tags:
    - "QR code"
    - "Codici correttori"
    - "Python"
keywords:
    - "QR code"
    - "Reed-Solomon"
    - "correzione errori"
image: "cover.png"
toc: true
esegui: true
links:
  - title: "QR Code: error correction"
    description: "La spiegazione di DENSO WAVE, che ha inventato il QR."
    website: https://www.qrcode.com/en/about/error_correction.html
---

## Il problema: la carta si sporca

Un codice QR vive in posti difficili: menù unti, pacchi graffiati, manifesti sotto la pioggia. Eppure si legge quasi sempre. Alcuni hanno perfino un logo stampato in mezzo, che copre un pezzo vero del codice.

Non è la fotocamera a essere brava. È che dentro c'è **più di quello che serve**.

## Una curva per quattro punti

L'idea più semplice sarebbe scrivere tutto due volte. Ma se le due copie non vanno d'accordo, quale delle due ha ragione?

Si fa di meglio. Per due punti passa una sola retta, per quattro una sola curva di un certo tipo. Allora si trasformano le lettere in punti, si trova la curva e si scrivono **anche altri punti della stessa curva**.

```mermaid
flowchart LR
    L["ico:documento 4 lettere"] --> C["ico:ingranaggi Una sola curva"]
    C --> P["ico:pacchetto 8 punti stampati"]
    P -- "macchia" --> R["ico:bug 6 buoni, 2 sbagliati"]
    R --> T["ico:lente La curva che ne tocca 6"]
    T --> F["ico:ok Di nuovo 4 lettere"]
```

Un punto rovinato si riconosce perché **non sta sulla curva degli altri**.

## Lab

Quattro lettere, quattro punti in più, macchie sempre più grandi. Per ritrovare la curva proviamo tutte le combinazioni: con otto punti si può. Premete **Esegui** qui sotto: gira nel vostro browser. Oppure salvate come `macchia.py`:

```python
from itertools import combinations

P = 257                      # si conta "in tondo": dopo 256 si riparte da 0

def valore(punti, x):
    """Il valore in x dell'unica curva che passa per i punti dati (Lagrange)."""
    totale = 0
    for i, (xi, yi) in enumerate(punti):
        sopra = sotto = 1
        for j, (xj, _) in enumerate(punti):
            if i != j:
                sopra, sotto = sopra * (x - xj) % P, sotto * (xi - xj) % P
        totale += yi * sopra * pow(sotto, -1, P)
    return totale % P

def codifica(testo, extra):
    dati = list(enumerate(testo.encode()))
    return dati + [(x, valore(dati, x)) for x in range(len(dati), len(dati) + extra)]

def ripara(punti, k):
    """Cerca la curva su cui sta d'accordo la maggioranza dei punti."""
    n = len(punti)
    for scelta in combinations(punti, k):
        d_accordo = sum(valore(scelta, x) == y for x, y in punti)
        if d_accordo >= n - (n - k) // 2:
            lettere = [valore(scelta, x) for x in range(k)]
            return bytes(v % 256 for v in lettere).decode("latin-1"), n - d_accordo
    return None, None

codice = codifica("CIAO", extra=4)
print("simboli scritti:", [y for _, y in codice])
for rovinati in ([], [1], [1, 6], [0, 1, 6]):
    sporco = [(x, (y + 91) % P if x in rovinati else y) for x, y in codice]
    testo, errori = ripara(sporco, 4)
    esito = f"letto {testo!r}, {errori} simboli corretti" if testo else "illeggibile"
    print(f"macchia su {str(rovinati):10} -> {esito}")
```

Il risultato, uguale a quello di `python3 macchia.py`:

```text
simboli scritti: [67, 73, 65, 79, 151, 60, 99, 47]
macchia su []         -> letto 'CIAO', 0 simboli corretti
macchia su [1]        -> letto 'CIAO', 1 simboli corretti
macchia su [1, 6]     -> letto 'CIAO', 2 simboli corretti
macchia su [0, 1, 6]  -> illeggibile
```

Con quattro simboli di scorta se ne riparano due, senza sapere in anticipo quali sono rovinati. Al terzo il programma **ammette di non farcela**. Un codice fatto bene preferisce tacere che inventare.

## Nel QR vero

- **Stessa famiglia, conti più furbi.** Si chiama codice di Reed-Solomon. I lettori non provano le combinazioni: risolvono un sistema, in un attimo.
- **Quattro livelli.** Chi crea il codice sceglie quanta scorta mettere, dal 7% al 30% circa. Più scorta significa quadretti più fitti.
- **I tre quadrati grandi** negli angoli servono a trovare il codice e a raddrizzarlo. Se si rovinano quelli, la scorta spesso non basta.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Un QR può contenere un virus?</summary>
<p>Contiene testo, quasi sempre un indirizzo. Il pericolo è il sito dove vi porta, e un adesivo incollato sopra quello originale basta a cambiarlo. Leggete l'indirizzo prima di aprirlo, soprattutto sui parchimetri.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Gli stessi codici tengono in vita i CD graffiati e le trasmissioni delle sonde spaziali. Non impediscono l'errore: lo mettono in conto.

Anche il prossimo segnale arriva da lontano e debolissimo. Nel [prossimo capitolo]({{< relref "post/succede-il-telefono-sa-dove-sei" >}}) il telefono scopre dove si trova, ascoltando e basta.

La mappa completa è nella
[pagina della serie]({{< relref "post/cosa-succede-quando-la-serie" >}}).
