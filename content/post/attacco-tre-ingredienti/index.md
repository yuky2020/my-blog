---
title: "Tre poteri innocui che insieme rubano tutto"
description: "Leggere la posta, aprire pagine web, mandare messaggi. Da soli vanno bene. Un programma di venti righe trova le combinazioni che non dovete mai attivare."
slug: "attacco-tre-ingredienti"
date: 2026-12-24T08:13:00+01:00
lastmod: 2026-12-24T08:13:00+01:00
categories:
    - Security
tags:
    - "Agenti"
    - "Sicurezza"
    - "Python"
keywords:
    - "lethal trifecta"
    - "esfiltrazione dati"
    - "sicurezza agenti"
    - "MCP"
image: "cover.png"
toc: true
links:
  - title: "The lethal trifecta"
    description: "Il testo di Simon Willison che ha dato il nome al problema."
    website: https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/
---

## Il problema: ogni interruttore, da solo, è ragionevole

Nelle impostazioni dell'assistente ci sono tanti interruttori. Accesso alla posta: comodo. Navigazione web: certo. Calendario, documenti: perché no. Nessuno, preso da solo, fa
paura.

È come la chimica in cucina: due barattoli innocui, mescolati, liberano un gas.

## I tre ingredienti

Per rubare qualcosa attraverso un agente servono tre condizioni **insieme**. Simon Willison le ha chiamate *lethal trifecta*:

1. **dati privati**: qualcosa che valga la pena rubare;
2. **testo di estranei**: il posto in cui l'attaccante scrive le sue istruzioni;
3. **una via d'uscita**: un modo per spedire fuori il bottino.

```mermaid
flowchart LR
    E["ico:posta Testo di estranei<br/>porta le istruzioni"] --> A["ico:ingranaggi Agente"]
    D["ico:database Dati privati"] --> A
    A --> U["ico:globo Via d'uscita"]
    U --> L["ico:attaccante Attaccante"]
    style L fill:#fde2e4,stroke:#e63946
```

Togliendone uno qualunque, il furto non si completa. È una bella notizia: non bisogna vincere su tutti i fronti, ne basta uno.

## Le etichette nascoste

La parte insidiosa è capire quali ingredienti porta ogni strumento, perché alcuni ne portano due.

- **La posta** è privata, ma dentro ci scrive chiunque.
- **Il calendario** anche: un invito lo può mandare uno sconosciuto.
- **Aprire una pagina web** sembra solo leggere. Ma l'indirizzo richiesto arriva a un server, e in un indirizzo si possono scrivere dati. È anche una via d'uscita.

## Lab

Sei strumenti comuni, etichettati, e tutte le combinazioni possibili. Salvate come `ingredienti.py`:

```python
from itertools import combinations

# Che cosa porta con se' ogni strumento
STRUMENTI = {
    "leggi_posta":     {"dati privati", "testo di estranei"},
    "leggi_documenti": {"dati privati"},
    "apri_pagina_web": {"testo di estranei", "uscita"},
    "manda_posta":     {"uscita"},
    "calcolatrice":    set(),
    "calendario":      {"dati privati", "testo di estranei"},
}
TRE = {"dati privati", "testo di estranei", "uscita"}

def analizza(scelti):
    ha = set().union(*(STRUMENTI[s] for s in scelti))
    return TRE <= ha, TRE - ha

for scelti in (["leggi_documenti", "calcolatrice"],
               ["leggi_posta", "calcolatrice"],
               ["leggi_posta", "manda_posta"],
               ["leggi_documenti", "apri_pagina_web"]):
    male, manca = analizza(scelti)
    print(f"{' + '.join(scelti):34} "
          f"{'PERICOLO' if male else 'ok, manca: ' + ', '.join(sorted(manca))}")

print()
for n in range(1, len(STRUMENTI) + 1):
    c = list(combinations(STRUMENTI, n))
    k = sum(analizza(x)[0] for x in c)
    print(f"{n} strumenti: {k:2} combinazioni pericolose su {len(c):2}  ({k / len(c):.0%})")
```

Eseguitelo con `python3 ingredienti.py`:

```text
leggi_documenti + calcolatrice     ok, manca: testo di estranei, uscita
leggi_posta + calcolatrice         ok, manca: uscita
leggi_posta + manda_posta          PERICOLO
leggi_documenti + apri_pagina_web  PERICOLO

1 strumenti:  0 combinazioni pericolose su  6  (0%)
2 strumenti:  5 combinazioni pericolose su 15  (33%)
3 strumenti: 14 combinazioni pericolose su 20  (70%)
4 strumenti: 14 combinazioni pericolose su 15  (93%)
5 strumenti:  6 combinazioni pericolose su  6  (100%)
6 strumenti:  1 combinazioni pericolose su  1  (100%)
```

Con due strumenti una combinazione su tre è pericolosa. Con tre, il **70%**. Da quattro in su, praticamente tutte.

Ecco perché "colleghiamo tutto, poi si vede" non è una strategia. La comodità cresce un poco per volta, il pericolo scatta di colpo.

## Come si usa in pratica

- **Più agenti, invece di uno.** Uno legge il web e non vede i vostri dati. Un altro vede i dati e non esce in rete. Tra i due passa solo quello che approvate.
- **Una via d'uscita stretta.** "Manda posta" diventa "manda posta **a me**". Il terzo ingrediente quasi scompare.
- **Rifare il conto a ogni aggiunta.** Le sei etichette stanno in un foglietto. Quando collegate uno strumento nuovo, guardate che cosa completa.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Togliere un ingrediente protegge da tutto?</summary>
<p>Protegge dal <strong>furto di dati</strong>. Un agente senza via d'uscita può comunque essere spinto a cancellare o a modificare qualcosa. Per quello servono gli altri strumenti: la gabbia, le
conferme, i permessi stretti.</p>
</details>
{{< /rawhtml >}}

## Conclusione

La sicurezza di un agente non è la somma della sicurezza dei suoi strumenti. È una proprietà della combinazione, e va guardata tutta insieme.

La terza condizione, la via d'uscita, ama nascondersi. Nel [prossimo capitolo]({{< relref "post/attacco-immagine" >}}) è un'immagine che nessuno ha cliccato.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-sotto-attacco-la-serie" >}}).
