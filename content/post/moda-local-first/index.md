---
title: "Due telefoni offline e una sola lista della spesa"
description: "Anna toglie il latte, Bruno lo rimette, nessuno dei due ha campo. Come fanno a trovarsi d'accordo dopo, senza un server che decida."
slug: "moda-local-first"
date: 2026-12-24T08:14:00+01:00
lastmod: 2026-12-24T08:14:00+01:00
categories:
    - Software
tags:
    - "Local-first"
    - "CRDT"
    - "Python"
keywords:
    - "CRDT"
    - "local-first"
    - "sincronizzazione"
    - "offline"
image: "cover.png"
toc: true
links:
  - title: "crdt.tech"
    description: "Raccolta di articoli e librerie sui CRDT."
    website: https://crdt.tech/
---

## Il problema: chi ha ragione?

La lista è condivisa. In metropolitana, senza rete, Anna toglie il latte: l'ha comprato. Anche Bruno lo toglie, poi ci ripensa e lo rimette, perché ne serve un altro. Tornano in superficie. Il latte c'è o no?

La risposta tradizionale è un server che comanda. Chi arriva ultimo vince, e il lavoro dell'altro sparisce. Oppure compare la finestra "conflitto: quale versione vuoi tenere?", che nessuno ha mai saputo compilare.

La moda **local-first** parte da un'altra idea: i dati stanno sul vostro dispositivo, l'app funziona sempre, e quando c'è rete ci si allinea. Serve però un modo per allinearsi **senza un giudice**.

## Dati che si sanno unire

Un **CRDT** è una struttura costruita perché l'unione dia sempre lo stesso risultato, in qualunque ordine arrivino i messaggi, anche ripetuti.

Il trucco per la lista: non si scrive "latte c'è" o "latte non c'è". Ogni aggiunta riceve un'**etichetta unica**, e togliere vuol dire segnare come tolte *le etichette che ho visto*.

```mermaid
flowchart LR
    L1["ico:documento latte · anna-1"] -- "tolto da entrambi" --> X["ico:stop sparisce"]
    L2["ico:documento latte · bruno-1"] -- "aggiunto dopo,<br/>Anna non l'ha visto" --> R["ico:ok resta"]
```

Anna non può aver cancellato il latte di Bruno, perché non sapeva che esistesse. Quindi il latte resta. È proprio quello che volevano.

## Lab

La storia di sopra, poi una prova di forza: quattro dispositivi che fanno duecento azioni a caso, con messaggi sparsi e doppi. Mille volte. Salvate come `spesa.py`:

```python
import itertools
import random

class Lista:
    """Lista della spesa condivisa: ogni aggiunta ha un'etichetta unica."""
    def __init__(self, nome):
        self.nome, self.n = nome, 0
        self.aggiunte, self.tolte = set(), set()

    def aggiungi(self, cosa):
        self.n += 1
        self.aggiunte.add((cosa, self.nome, self.n))

    def togli(self, cosa):
        # toglie solo le aggiunte che questo dispositivo ha visto
        self.tolte |= {a for a in self.aggiunte if a[0] == cosa}

    def unisci(self, altra):
        self.aggiunte |= altra.aggiunte
        self.tolte |= altra.tolte

    def vedi(self):
        return sorted({a[0] for a in self.aggiunte - self.tolte})

anna, bruno = Lista("anna"), Lista("bruno")
anna.aggiungi("latte")
anna.aggiungi("pane")
bruno.unisci(anna)

# In metropolitana, senza rete
anna.togli("latte")                 # l'ho comprato
bruno.togli("latte")
bruno.aggiungi("latte")             # no, ne serve un altro
bruno.aggiungi("uova")
print("anna, offline: ", anna.vedi())
print("bruno, offline:", bruno.vedi())
anna.unisci(bruno)
bruno.unisci(anna)
print("dopo:          ", anna.vedi(), "uguali:", anna.vedi() == bruno.vedi())

# Tanti dispositivi, messaggi in ordine sparso e ripetuti
def caos(seme):
    rng = random.Random(seme)
    d = [Lista(i) for i in range(4)]
    for _ in range(200):
        x = rng.choice(d)
        azione = rng.choice(["aggiungi", "togli", "unisci"])
        if azione == "unisci":
            x.unisci(rng.choice(d))
        else:
            getattr(x, azione)(rng.choice("abcdef"))
    for a, b in list(itertools.permutations(d, 2)) * 2:
        a.unisci(b)
    return len({tuple(x.vedi()) for x in d})

print("1000 prove nel caos, versioni finali diverse:", max(caos(s) for s in range(1000)))
```

Eseguitelo con `python3 spesa.py`:

```text
anna, offline:  ['pane']
bruno, offline: ['latte', 'pane', 'uova']
dopo:           ['latte', 'pane', 'uova'] uguali: True
1000 prove nel caos, versioni finali diverse: 1
```

In mille prove, alla fine, i quattro dispositivi hanno **sempre** la stessa lista. Nessun server, nessun orologio in comune.

L'unione è un'unione di insiemi, tutto qui. Farla due volte non cambia niente, e l'ordine non conta. Le due proprietà che servono arrivano gratis dalla matematica.

## Il conto

- **Le cose tolte restano.** L'insieme `tolte` cresce per sempre. Ripulirlo in sicurezza vuol dire sapere che tutti hanno visto tutto, e non è facile.
- **Uguale non vuol dire sensato.** Se tutti e due aggiungono "uova", ne compare una voce sola. Se due persone prenotano l'ultima sedia, il CRDT le accontenta entrambe. Per i soldi e per i posti limitati serve ancora qualcuno
  che dica di no.
- **I testi sono più difficili.** Per scrivere insieme un documento ogni lettera ha la sua etichetta. Le librerie esistono e sono buone: non è un lavoro da rifare da soli.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Allora il server non serve più?</summary>
<p>Spesso serve ancora, ma cambia ruolo. Diventa un postino che tiene i messaggi quando gli altri dispositivi sono spenti. Se sparisce, i vostri dati sono ancora sul vostro disco.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il conflitto non si risolve meglio alla fine: si evita scegliendo bene che cosa registrare all'inizio. Non lo stato, ma chi ha fatto che cosa.

Dati che vanno ovunque. E programmi che vanno ovunque? Nel [prossimo capitolo]({{< relref "post/moda-webassembly" >}}) ne scriviamo uno da 44 byte, a mano.

La mappa completa è nella
[pagina della serie]({{< relref "post/di-moda-smontato-la-serie" >}}).
