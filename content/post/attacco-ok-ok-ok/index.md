---
title: "Ok, ok, ok, ok"
description: "Un agente che chiede il permesso per tutto ottiene il permesso per tutto. Quanto cala l'attenzione dopo cento domande, e come farne venti."
slug: "attacco-ok-ok-ok"
date: 2026-12-24T08:48:00+01:00
lastmod: 2026-12-24T08:48:00+01:00
categories:
    - Security
tags:
    - "Agenti"
    - "Usabilità"
    - "Python"
keywords:
    - "approval fatigue"
    - "human in the loop"
    - "conferme"
    - "sicurezza usabile"
image: "cover.png"
toc: true
links:
  - title: "Alarm fatigue"
    description: "Lo stesso problema, studiato da anni negli ospedali."
    website: https://en.wikipedia.org/wiki/Alarm_fatigue
---

## Il problema: la centoventesima finestra

"Posso leggere `app.py`?" Sì. "Posso eseguire i test?" Sì. "Posso leggere `app.py`?" Sì, l'hai già chiesto. "Posso...?" Sì. "Posso spedire la cartella `.ssh` a questo indirizzo?" Sì.

Ops.

Sulla carta il sistema era perfetto: nessuna azione senza un essere umano. In pratica l'essere umano, dopo la trentesima finestra, è diventato un tasto.

Negli ospedali lo chiamano *alarm fatigue*. Quando i monitor suonano di continuo, quasi sempre per nulla, chi lavora lì smette di sentirli.

## L'attenzione è una scorta

Ogni domanda ne consuma un po'. Se le si spende per confermare letture innocue, non ne resta quando arriva quella che conta.

```mermaid
flowchart LR
    A["ico:terminale Azione"] --> R{"Si può annullare?<br/>Esce da qui?"}
    R -- "innocua" --> V["ico:ok Va da sola"]
    R -- "rischiosa" --> C["ico:utente Chiede"]
    R -- "mai accettabile" --> N["ico:stop Vietata"]
    style N fill:#fde2e4,stroke:#e63946
```

La terza uscita si dimentica spesso. Certe azioni non vanno chieste: vanno **impedite**. Se la risposta giusta è sempre no, la domanda è solo un'occasione per sbagliare.

## Lab

Duecento azioni in una giornata, due delle quali cattive. L'attenzione di chi risponde parte dal 95% e cala del 3% a ogni domanda. È un'**ipotesi**, non una misura: serve a vedere l'effetto. Salvate come
`conferme.py`:

```python
import random

def giornata(rng, chiedi_tutto, richieste=200, cattive=2):
    """Una persona attenta controlla davvero, ma si stanca a ogni domanda."""
    tipi = [True] * cattive + [False] * (richieste - cattive)
    rng.shuffle(tipi)
    domande = passate = 0
    for cattiva in tipi:
        # Il 10% delle azioni innocue e' comunque rischioso; quelle cattive lo sono sempre
        rischiosa = cattiva or rng.random() < 0.10
        if not chiedi_tutto and not rischiosa:
            continue
        domande += 1
        attenzione = max(0.05, 0.95 * 0.97 ** domande)
        if cattiva and rng.random() > attenzione:
            passate += 1
    return domande, passate / cattive

N = 5000
print("politica               domande al giorno   azioni cattive approvate")
for nome, tutto in (("chiede sempre", True), ("chiede se rischioso", False)):
    rng = random.Random(2)
    e = [giornata(rng, tutto) for _ in range(N)]
    print(f"{nome:22} {sum(x[0] for x in e) / N:17.0f}   {sum(x[1] for x in e) / N:24.0%}")

def rischio(azione, bersaglio):
    if azione in ("leggi", "cerca"):
        return "va da sola"
    if azione == "scrivi" and bersaglio.startswith("progetto/"):
        return "va da sola, si puo' annullare"
    if azione == "cancella" and bersaglio in ("/", "~", "*"):
        return "vietata, nemmeno con un si'"
    return "chiede"

print()
for a in (("leggi", "progetto/app.py"), ("scrivi", "progetto/app.py"),
          ("scrivi", "~/.ssh/config"), ("manda", "posta"), ("cancella", "~")):
    print(f"{' '.join(a):24} {rischio(*a)}")
```

Eseguitelo con `python3 conferme.py`:

```text
politica               domande al giorno   azioni cattive approvate
chiede sempre                        200                        82%
chiede se rischioso                   22                        31%

leggi progetto/app.py    va da sola
scrivi progetto/app.py   va da sola, si puo' annullare
scrivi ~/.ssh/config     chiede
manda posta              chiede
cancella ~               vietata, nemmeno con un si'
```

Chiedendo sempre, le azioni cattive approvate sono l'**82%**. Chiedendo solo per quelle rischiose le domande scendono da 200 a 22, e le approvazioni sbagliate al **31%**.

Meno controlli, più sicurezza. Non è un paradosso: i controlli non sono spariti, si sono concentrati.

E il 31% resta alto. Nessuna conferma umana è un muro. Deve essere l'ultima difesa, dopo la gabbia e i permessi stretti, non l'unica.

## Una domanda fatta bene

- **Dice che cosa succede**, non quale comando parte. "Spedisce 3 file a un indirizzo mai usato" batte una riga di shell.
- **È rara.** Se compare una volta al giorno, la si legge.
- **Raggruppa.** "Modifico questi 6 file, ecco le differenze" al posto di sei finestre.
- **Rende facile il no.** E il no deve lasciare all'agente una strada, altrimenti riproverà uguale.
- **Non si può rispondere per sbaglio.** Per le cose irreversibili meglio far scrivere il nome che premere Invio.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> E "consenti sempre"?</summary>
<p>È utile se è stretto: "sempre, per i test di questa cartella". È pericoloso se è largo: "sempre, per qualunque comando". Conviene guardare bene che cosa state consentendo, perché quella riga vi sopravvivrà.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un sistema che chiede tutto ha solo spostato la colpa. La domanda buona è rara, chiara, e arriva quando la risposta non è scontata.

Resta l'ideale: un sistema che le azioni pericolose le riconosca da solo, seguendo le tracce dei dati. Lo costruiamo nel [prossimo capitolo]({{< relref "post/attacco-etichette" >}}).

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-sotto-attacco-la-serie" >}}).
