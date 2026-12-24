---
title: "Come si dà un voto a un agente"
description: "\"L'ho provato dieci volte e va meglio\" non vuol dire quasi niente. Quante prove servono per dire che un agente è migliorato davvero."
slug: "agente-voto"
date: 2026-12-24T08:50:00+01:00
lastmod: 2026-12-24T08:50:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "Statistica"
    - "Python"
keywords:
    - "valutazione agenti"
    - "evals"
    - "intervallo di confidenza"
    - "Wilson"
image: "cover.png"
toc: true
links:
  - title: "Intervallo di Wilson"
    description: "La formula usata nel lab, spiegata."
    website: https://en.wikipedia.org/wiki/Binomial_proportion_confidence_interval
---

## Il problema: "mi sembra meglio"

Cambiate una frase nel prompt. Provate cinque volte, quattro vanno bene. Prima ne andavano bene tre. Migliorato?

Con cinque prove non lo sapete. Un agente non dà sempre la stessa risposta, quindi ogni prova è un po' come lanciare
una moneta truccata. Quattro teste su cinque capitano anche con la moneta di ieri.

## Che cosa serve per misurare

```mermaid
flowchart LR
    C["ico:documento Compiti veri<br/>con un esito noto"] --> A["ico:ingranaggi Agente A"]
    C --> B["ico:ingranaggi Agente B"]
    A --> V["ico:lente Controllo automatico"]
    B --> V
    V --> R["Percentuale<br/>e margine d'errore"]
```

- **Compiti veri.** Venti richieste prese dal vostro uso valgono più di una classifica famosa.
- **Un controllo automatico.** Il file esiste? Il test passa? Il totale è giusto? Se serve leggere a mano, dopo una
  settimana si smette.
- **Un margine.** Non "78%", ma "tra 76 e 87". Il margine dice quanto fidarsi.

## Lab

Due agenti di cui conosciamo il valore vero: A riesce al 70%, B al 78%. Vediamo quando le prove riescono a
distinguerli. Salvate come `voto.py`:

```python
import math
import random

def wilson(ok, n, z=1.96):
    p = ok / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    d = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - d, c + d

rng = random.Random(7)
VERO = {"A": 0.70, "B": 0.78}        # nella realta' non li conosciamo

print("prove    A            B            intervalli separati")
for n in (10, 50, 200, 1000):
    r = {k: wilson(sum(rng.random() < p for _ in range(n)), n)
         for k, p in VERO.items()}
    a, b = r["A"], r["B"]
    print(f"{n:5}  {a[0]:4.0%}-{a[1]:4.0%}    {b[0]:4.0%}-{b[1]:4.0%}    {a[1] < b[0]}")

def vince_il_peggiore(n, giri=20000):
    k = 0
    for _ in range(giri):
        a = sum(rng.random() < VERO["A"] for _ in range(n))
        b = sum(rng.random() < VERO["B"] for _ in range(n))
        k += a > b
    return k / giri

print(f"\nCon 10 prove il peggiore arriva primo nel {vince_il_peggiore(10):.0%} dei casi.")
print(f"Un compito che riesce al 78%, ripetuto 5 volte di fila: {0.78 ** 5:.0%}.")
```

Eseguitelo con `python3 voto.py`:

```text
prove    A            B            intervalli separati
   10   72%-100%     49%- 94%    False
   50   63%- 86%     63%- 86%    False
  200   63%- 75%     76%- 87%    True
 1000   67%- 73%     75%- 80%    True

Con 10 prove il peggiore arriva primo nel 25% dei casi.
Un compito che riesce al 78%, ripetuto 5 volte di fila: 29%.
```

Con dieci prove A sembra **migliore** di B. Con cinquanta sono identici. Solo a duecento gli intervalli si separano. E
con dieci prove ciascuno, il peggiore arriva primo in un caso su quattro.

La differenza tra i due è di otto punti, che non sono pochi. Per differenze più piccole ne servono molte di più.

## L'ultima riga

Un agente che riesce al 78% dei tentativi sembra buono. Ma se lo usate tutti i giorni vi interessa un'altra domanda: **ci
riesce sempre?** Cinque volte di fila, solo il 29%. Per un lavoro da lasciare solo, questo è il numero che conta.

Due trappole, per chiudere:

- **Allenarsi sull'esame.** Se correggete il prompt finché passa quei venti compiti, avete imparato quei venti. Tenetene
  da parte qualcuno mai guardato.
- **Farsi dare il voto da un altro modello.** Si può, ma prima va confrontato con il vostro giudizio su una cinquantina di
  casi.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Duecento prove per ogni modifica sono tante. C'è un trucco?</summary>
<p>Usare gli stessi compiti per A e per B, e guardare solo quelli in cui il risultato cambia. Si elimina la differenza tra
compiti facili e difficili, e le prove necessarie calano. In locale, poi, le prove girano di notte e costano solo
corrente.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Misurare è la parte noiosa, ed è quella che separa un esperimento da un'impressione. Venti compiti in un file di testo
sono già un inizio migliore di qualunque classifica.

Con questo la serie è completa: un ciclo, strumenti chiari, una memoria scelta, una gabbia, controlli e un voto. Manca
solo il modello. Per farlo girare sul proprio computer c'è la serie
[Un modello sul tuo PC]({{< relref "post/modello-in-locale-la-serie" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-in-casa-la-serie" >}}).
