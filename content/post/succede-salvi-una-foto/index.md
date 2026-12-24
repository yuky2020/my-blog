---
title: "La foto pesa un decimo, e non ve ne siete accorti"
description: "Il JPEG butta via quasi tutto di un cielo e fa pasticci con le scritte. In 64 puntini si vede perché."
slug: "succede-salvi-una-foto"
date: 2026-12-24T11:29:00+01:00
lastmod: 2026-12-24T11:29:00+01:00
categories:
    - Software
tags:
    - "Immagini"
    - "Compressione"
    - "Python"
keywords:
    - "JPEG"
    - "compressione"
    - "DCT"
    - "formato immagini"
image: "cover.png"
toc: true
esegui: true
links:
  - title: "Unraveling the JPEG"
    description: "Un articolo interattivo in cui si modificano i byte di una foto."
    website: https://parametric.press/issue-01/unraveling-the-jpeg/
---

## Il problema: dodici milioni di puntini

Una foto da 12 megapixel, scritta puntino per puntino, occupa 36 megabyte. Il file sul telefono ne pesa tre o quattro. Dove sono finiti gli altri?

Non sono stati piegati meglio. **Sono stati buttati**, scegliendo quelli che l'occhio non rimpiange.

## Da puntini a onde

Il JPEG taglia la foto in quadretti da 8 per 8. Ogni quadretto si può descrivere in due modi: con 64 puntini, oppure con la somma di 64 disegni fissi, dal grigio uniforme alla scacchiera più fitta.

I numeri sono sempre 64, quindi finora non si guadagna niente. Ma in un pezzo di cielo **quasi tutti i disegni valgono zero**.

```mermaid
flowchart LR
    F["ico:browser 64 puntini"] --> O["ico:ingranaggi 64 onde"]
    O --> A["ico:stop Si arrotonda,<br/>di più le onde fitte"]
    A --> Z["ico:disco Quasi tutti zeri:<br/>si scrivono in poco"]
```

L'occhio nota poco i dettagli finissimi. Quindi quelle onde si arrotondano senza pietà, e altre diventano zero. È qui, e solo qui, che si perde qualcosa. Il cursore "qualità" regola quanto.

## Lab

Due quadretti: un pezzo di cielo sfumato e un pezzo di scritta nera su bianco. Il *passo* dice quanto si arrotonda. Premete **Esegui** qui sotto: gira nel vostro browser. Oppure salvate come `quadretto.py`:

```python
import math

N = 8
def c(k): return math.sqrt((1 if k == 0 else 2) / N)
COS = [[c(k) * math.cos((2 * x + 1) * k * math.pi / 16) for x in range(N)]
       for k in range(N)]

def onde(q):
    """Da 64 punti a 64 onde: quanto di ogni disegno serve per rifare il quadretto."""
    return [[sum(q[y][x] * COS[v][y] * COS[u][x] for y in range(N) for x in range(N))
             for u in range(N)] for v in range(N)]

def punti(w):
    return [[sum(w[v][u] * COS[v][y] * COS[u][x] for v in range(N) for u in range(N))
             for x in range(N)] for y in range(N)]

def prova(nome, quadretto, passo):
    w = onde([[p - 128 for p in r] for r in quadretto])
    # Piu' l'onda e' fitta, piu' l'arrotondamento e' grossolano.
    q = [[round(w[v][u] / (passo * (1 + u + v))) for u in range(N)] for v in range(N)]
    r = punti([[q[v][u] * passo * (1 + u + v) for u in range(N)] for v in range(N)])
    tenuti = sum(x != 0 for riga in q for x in riga)
    errore = max(abs(r[y][x] + 128 - quadretto[y][x]) for y in range(N) for x in range(N))
    print(f"{nome:8} passo {passo:2}: {tenuti:2} numeri su 64, "
          f"errore massimo {errore:2.0f} su 255")
    return q

cielo = [[180 + 3 * y + x for x in range(N)] for y in range(N)]
scritta = [[20 if x in (2, 3) or y == 4 else 240 for x in range(N)] for y in range(N)]
for passo in (3, 10, 25):
    prova("scritta", scritta, passo)
for passo in (25, 10):
    resto = prova("cielo", cielo, passo)
print("\nche cosa resta del cielo:")
for riga in resto[:3]:
    print("  ", riga)
```

Il risultato, uguale a quello di `python3 quadretto.py`:

```text
scritta  passo  3: 47 numeri su 64, errore massimo 30 su 255
scritta  passo 10: 26 numeri su 64, errore massimo 66 su 255
scritta  passo 25: 15 numeri su 64, errore massimo 95 su 255
cielo    passo 25:  2 numeri su 64, errore massimo  6 su 255
cielo    passo 10:  3 numeri su 64, errore massimo  2 su 255

che cosa resta del cielo:
   [53, -1, 0, 0, 0, 0, 0, 0]
   [-3, 0, 0, 0, 0, 0, 0, 0]
   [0, 0, 0, 0, 0, 0, 0, 0]
```

Il cielo sta in **tre numeri** invece di 64, e nessun puntino sbaglia di più di 2 su 255. Invisibile.

La scritta no. Un bordo netto ha bisogno di molte onde insieme. Con lo stesso passo ne servono 26, e qualche puntino sbaglia di 66: è quell'alone sporco attorno alle lettere che avete visto mille volte.

## Quindi, in pratica

- **Foto in JPEG, schermate in PNG.** Il PNG non butta niente, ed è ottimo con testi e colori uniformi.
- **Ogni salvataggio può arrotondare di nuovo.** Una foto modificata e risalvata dieci volte, o passata di chat in chat, si rovina un po' alla volta.
- **I formati nuovi**, come HEIC, AVIF e WebP, partono dalla stessa idea e indovinano meglio che cosa c'è in ogni quadretto. A parità di qualità pesano sensibilmente meno.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Ridurre la qualità toglie anche i dati nascosti nella foto?</summary>
<p>No. Il luogo e l'ora dello scatto stanno in una parte separata del file, e l'arrotondamento non la tocca. Molte app la tolgono quando inviate, altre no: se vi importa, controllate prima.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Comprimere bene non è una questione di spazio. È sapere **che cosa nessuno noterà**.

Buttare via i dettagli è facile. Buttare via un file intero, sul serio, è l'argomento dell'ultimo capitolo: ci arriviamo nel [prossimo capitolo]({{< relref "post/succede-cancelli-un-file" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/cosa-succede-quando-la-serie" >}}).
