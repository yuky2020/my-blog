---
title: "Bravo al 95%, sbagliato quasi sempre"
description: "Un agente che azzecca 95 passi su 100 fallisce due compiti lunghi su tre. L'aritmetica degli errori che si sommano, e l'unica cosa che la batte."
slug: "agente-decimo-passo"
date: 2026-12-24T08:35:00+01:00
lastmod: 2026-12-24T08:35:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "Affidabilità"
    - "Python"
keywords:
    - "affidabilità agenti"
    - "errori composti"
    - "verifica"
    - "retry"
image: "cover.png"
toc: true
links:
  - title: "Let's Verify Step by Step"
    description: "Uno studio sul controllare i singoli passaggi."
    website: https://arxiv.org/abs/2305.20050
---

## Il problema: la demo funziona sempre

Nella dimostrazione l'agente fa tre passi ed è perfetto. A casa ne deve fare venti, e al dodicesimo prende una strada
sbagliata. I passi successivi sono corretti, ma partono da una premessa falsa.

Non è peggiorato. È la moltiplicazione.

## Il conto

Se ogni passo riesce 95 volte su 100, due di fila riescono 0,95 × 0,95 = 90 volte. Venti di fila, 36. È la stessa
ragione per cui una catena lunga si rompe più spesso di una corta, anche se gli anelli sono identici.

Le strade per migliorare sono tre: anelli più forti, catene più corte, oppure **qualcuno che controlla gli anelli**.

```mermaid
flowchart LR
    P["ico:ingranaggi Fa un passo"] --> C["ico:lente Controllo"]
    C -- "va bene" --> N["ico:ok Passo dopo"]
    C -- "no: rifallo" --> P
    C -. "errore non visto" .-> X["ico:bug Avanti, ma sbagliato"]
    style X fill:#fde2e4,stroke:#e63946
```

Il controllo deve venire **da fuori**. Un test che passa o fallisce, un compilatore, una somma che torna. Chiedere al
modello "sei sicuro?" aiuta poco: chi ha sbagliato tende a trovarsi d'accordo con sé stesso.

## Lab

Lo stesso agente al 95%, senza controlli e con un controllo che scopre 9 errori su 10. Al massimo tre tentativi per
passo. Salvate come `passi.py`:

```python
import random

def compito(rng, passi, p, controllo=0.0, tentativi=3):
    """Ogni passo riesce con probabilita' p. Un controllo scopre
    una parte degli errori e fa ripetere il passo."""
    costo = 0
    for _ in range(passi):
        for _ in range(tentativi):
            costo += 1
            giusto = rng.random() < p
            if giusto or rng.random() >= controllo:
                break              # va avanti, anche se l'errore non e' visto
        if not giusto:
            return False, costo
    return True, costo

rng = random.Random(1)
N = 20000
print("passi   senza controllo   controllo 90%   passi eseguiti")
for passi in (1, 5, 10, 20, 50):
    a = sum(compito(rng, passi, 0.95)[0] for _ in range(N)) / N
    esiti = [compito(rng, passi, 0.95, 0.90) for _ in range(N)]
    b = sum(e[0] for e in esiti) / N
    c = sum(e[1] for e in esiti) / N
    print(f"{passi:5}   {a:14.0%}   {b:12.0%}   {c:13.1f}")
```

Eseguitelo con `python3 passi.py`:

```text
passi   senza controllo   controllo 90%   passi eseguiti
    1              95%           100%             1.0
    5              77%            97%             5.2
   10              60%            95%            10.2
   20              36%            90%            19.9
   50               8%            77%            46.1
```

A venti passi si va dal **36%** al **90%**, e il modello non è cambiato. Il costo è di circa un passo in più su
venti. Nella riga dei cinquanta il numero di passi scende sotto cinquanta solo perché chi sbaglia si ferma lì.

Il controllo non è perfetto e si vede: a cinquanta passi si torna al 77%. L'aritmetica rallenta, non sparisce.

## Che cosa ne viene in pratica

- **Tagliare il compito.** Quattro lavori da cinque passi, con un punto fermo dopo ciascuno, battono un lavoro da
  venti.
- **Dargli il metro.** Prima di chiedere il codice, dategli il test. Un agente con un modo per sapere se ha finito è un
  altro agente.
- **Salvare i punti buoni.** Un commit dopo ogni passo verificato permette di tornare indietro di uno, non di venti.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Nella realtà gli errori sono davvero indipendenti?</summary>
<p>No, e il lab semplifica. Un compito difficile fa sbagliare più passi insieme, e un buon agente a volte si accorge da
solo dell'errore. I numeri esatti cambiano, la forma della curva resta.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Quando un agente delude, la tentazione è cercare un modello più bravo. Spesso rende di più un controllo stupido e
affidabile messo nel punto giusto.

C'è però un controllo che lo può intrappolare: quello che fallisce sempre allo stesso modo. Nel [prossimo capitolo]({{< relref "post/agente-in-tondo" >}}) l'agente gira in
tondo.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-in-casa-la-serie" >}}).
