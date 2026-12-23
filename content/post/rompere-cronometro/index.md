---
title: "Rubare un token con il cronometro"
description: "Un confronto che si ferma al primo carattere sbagliato rivela il segreto con il tempo di risposta. Il laboratorio ruba un token e mostra che cosa cambia con compare_digest."
slug: "rompere-cronometro"
date: 2026-12-23T18:50:00+01:00
lastmod: 2026-12-23T18:50:00+01:00
categories:
    - Security
tags:
    - Python
    - Cryptography
keywords:
    - timing attack
    - compare_digest
    - tempo costante
image: "cover.png"
toc: true
links:
  - title: "Python: hmac.compare_digest"
    description: "La funzione e i suoi limiti."
    website: https://docs.python.org/3/library/hmac.html
  - title: "Remote timing attacks are practical"
    description: "Brumley e Boneh, 2003."
    website: https://crypto.stanford.edu/~dabo/papers/ssl-timing.pdf
---

## Il problema: un confronto diligente

Un'API riceve un token e lo confronta con quello giusto, un carattere alla volta. Al primo carattere sbagliato
smette, perché continuare sarebbe lavoro sprecato.

È il modo più naturale di scrivere un confronto. È anche un modo per dire all'attaccante quanti caratteri ha
indovinato: più sono giusti, più il programma ci mette a rispondere no.

## Dal tempo al token

Un token di 16 cifre esadecimali ha 16¹⁶ combinazioni, un numero di venti cifre. Ma se ogni carattere si può verificare
da solo, bastano 16 prove per posizione.

```mermaid
flowchart LR
    P["ico:attaccante Prova<br/>9a______"] --> C{"1° carattere<br/>giusto?"}
    C -- "no" --> V["ico:orologio Risposta<br/>veloce"]
    C -- "sì" --> D{"2° carattere<br/>giusto?"}
    D -- "no" --> L["ico:orologio Risposta<br/>un po' più lenta"]
    style L fill:#fde2e4,stroke:#e63946
```

La differenza è di pochi miliardesimi di secondo, molto meno del rumore di un computer che intanto fa altro. Per
questo la misura si ripete centinaia di volte e si prende la **mediana**, che ignora i valori assurdi. Inoltre
i sedici candidati si provano a rotazione. Se il computer rallenta per un attimo, rallenta per tutti.

## Lab

Il programma ruba un token da tre confronti diversi: il ciclo ingenuo, l'operatore `==` e
`hmac.compare_digest`. Salvate come `cronometro.py`:

```python
import hmac
import secrets
from statistics import median
from time import perf_counter_ns

ALFABETO = "0123456789abcdef"
SEGRETO = secrets.token_hex(8)


def ingenuo(a, b):
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if x != y:
            return False  # esce al primo errore
    return True


def tempi(confronta, tentativi, giri):
    """Alterna i tentativi: un rallentamento li colpisce tutti."""
    misure = {t: [] for t in tentativi}
    for _ in range(giri):
        for t in tentativi:
            t0 = perf_counter_ns()
            for _ in range(20):
                confronta(t, SEGRETO)
            misure[t].append(perf_counter_ns() - t0)
    return {t: median(m) for t, m in misure.items()}


def attacca(confronta, giri=300):
    noto = ""
    while len(noto) < 16:
        prove = [(noto + c).ljust(16, "_") for c in ALFABETO]
        if len(noto) == 15:  # l'ultimo lo dice il sì/no
            noto = next((p for p in prove if confronta(p, SEGRETO)), noto + "?")
            break
        t = tempi(confronta, prove, giri)
        noto = max(t, key=t.get)[:len(noto) + 1]
    return noto


print("segreto:       ", SEGRETO)
for nome, f in [("ingenuo", ingenuo), ("==", str.__eq__), ("compare_digest", hmac.compare_digest)]:
    trovato = attacca(f)
    giusti = next((i for i in range(16) if trovato[i] != SEGRETO[i]), 16)
    print(f"{nome:15}", trovato, f"primi {giusti} giusti")
```

Eseguitelo con `python3 cronometro.py`:

```text
segreto:        7288a4660a1cf3c1
ingenuo         7288a4660a1cf3c1 primi 16 giusti
==              4237f599d4d523b? primi 0 giusti
compare_digest  44bd76ba83f39dc? primi 0 giusti
```

Il ciclo ingenuo consegna tutto il token in una frazione di secondo. Gli altri due no: l'attacco tira a caso già
sul primo carattere.

## Attenzione a leggere il secondo risultato

Sarebbe facile concludere che `==` va bene. Il programma non lo dimostra. Dimostra che *questo* attacco, su
*questo* computer, con sedici caratteri, non vede differenze.

L'operatore `==` confronta blocchi di memoria con istruzioni molto veloci, che lavorano su più byte insieme. Con
stringhe più lunghe, un altro processore o misure migliori il risultato può cambiare. Nessuno promette il
contrario. `compare_digest` è l'unico dei tre scritto apposta per non dipendere dal contenuto.

## La correzione

```python
import hmac

if hmac.compare_digest(ricevuto.encode(), atteso.encode()):
    ...
```

Scorre sempre tutto, anche se il primo carattere è sbagliato. Ogni linguaggio ha un equivalente:
`crypto.timingSafeEqual` in Node.js, `subtle.ConstantTimeCompare` in Go, `hash_equals` in PHP.

La lunghezza può comunque trapelare. Per questo spesso si confrontano gli HMAC dei due valori, che sono sempre
lunghi uguale. Il ragionamento completo è in
[HMAC e autenticazione dei messaggi]({{< relref "post/hmac-autenticazione-messaggi" >}}).

## Che cosa è semplificato

- **Non c'è la rete.** L'attaccante misura dentro lo stesso programma. Attraverso Internet il rumore è enorme, e
  una differenza di pochi nanosecondi è spesso fuori portata. Non sempre, però: nel 2003 Brumley e Boneh
  ricavarono la chiave privata di un server web misurando i tempi in una rete locale.
- **Nessuno limita i tentativi.** Un limite di richieste rende l'attacco molto più lento, ma non corregge il
  confronto.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> e se aggiungo un ritardo casuale a ogni risposta?</summary>
<p>Il rumore casuale si toglie con la statistica. Se il ritardo ha sempre la stessa distribuzione, aggiunge in
media la stessa quantità a tutte le prove, e la differenza resta sotto. L'attaccante dovrà fare più misure.
Nel frattempo avrete rallentato il servizio per tutti gli utenti onesti.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il programma rispondeva solo "no", ed era la risposta giusta. L'informazione era in *quando* la dava.

Nell'[ultimo capitolo]({{< relref "post/rompere-unicode-sosia" >}}) non si misura nulla. Si guarda lo schermo,
e lo schermo mente.
