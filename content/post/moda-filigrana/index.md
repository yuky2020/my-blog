---
title: "La firma nascosta tra le parole"
description: "Si può marcare un testo generato senza cambiarne il senso, e riconoscerlo con un conteggio. Funziona bene, finché qualcuno non lo riscrive."
slug: "moda-filigrana"
date: 2026-12-24T08:44:00+01:00
lastmod: 2026-12-24T08:44:00+01:00
categories:
    - AI
tags:
    - "LLM"
    - "Watermark"
    - "Python"
keywords:
    - "watermark testo AI"
    - "filigrana"
    - "rilevatori AI"
    - "z-score"
image: "cover.png"
toc: true
links:
  - title: "A Watermark for Large Language Models"
    description: "Lo studio da cui viene questo metodo."
    website: https://arxiv.org/abs/2301.10226
---

## Il problema: l'ha scritto lui?

Un professore riceve un tema troppo ben scritto. Lo passa a un "rilevatore di AI", che risponde "98% artificiale". Ma l'aveva scritto lo studente, che magari ha imparato l'italiano da adulto e usa frasi regolari.

Quei rilevatori **indovinano dallo stile**, e lo stile non è una prova. Esiste un modo più solido, ma deve cominciare prima: chi genera il testo ci lascia un segno.

## Verde e rosso

Un modello, a ogni passo, ha spesso diverse parole ugualmente buone. "Tuttavia" o "però"? È lì che si può nascondere qualcosa.

Una chiave segreta divide il vocabolario in due metà, **verdi** e non verdi. La divisione cambia a ogni parola, in base alla precedente. A parità di merito, il modello preferisce le verdi.

```mermaid
flowchart LR
    P["Parola precedente"] --> H["ico:chiave Chiave segreta"]
    H --> V["Metà verde<br/>preferita"]
    H --> N["L'altra metà"]
    V --> T["ico:documento Testo:<br/>quasi tutto verde"]
    T --> C["ico:lente Chi ha la chiave<br/>conta i verdi"]
```

Leggendo non si nota nulla. Ma chi ha la chiave può contare. Una persona usa parole verdi circa metà delle volte, per puro caso. Un testo marcato, molte di più.

## Lab

Parole finte, quattro alternative a ogni passo. Il valore `z` dice quanto il conteggio è lontano dal caso. Salvate come `filigrana.py`:

```python
import hashlib
import math
import random

PAROLE = [f"parola{i}" for i in range(1000)]
CHIAVE = "segreto-del-laboratorio"

def verde(prima, parola):
    """La chiave divide le parole in due meta', diverse a ogni passo."""
    return hashlib.sha256(f"{CHIAVE}{prima}{parola}".encode()).digest()[0] < 128

def scrivi(n, rng, filigrana):
    testo = ["inizio"]
    for _ in range(n):
        scelte = rng.sample(PAROLE, 4)          # quattro parole ugualmente buone
        if filigrana:
            scelte.sort(key=lambda p: not verde(testo[-1], p))
        testo.append(scelte[0])
    return testo

def punteggio(testo):
    n = len(testo) - 1
    v = sum(verde(a, b) for a, b in zip(testo, testo[1:]))
    return v / n, (v - n / 2) / math.sqrt(n / 4)

def riscrivi(testo, quota, rng):
    return [rng.choice(PAROLE) if rng.random() < quota else p for p in testo]

rng = random.Random(11)
print("testo                      verdi      z")
for nome, t in [("umano, 200 parole", scrivi(200, rng, False)),
                ("segnato, 200 parole", scrivi(200, rng, True)),
                ("segnato, 10 parole", scrivi(10, rng, True))]:
    q, z = punteggio(t)
    print(f"{nome:24} {q:6.0%} {z:6.1f}")
lungo = scrivi(200, rng, True)
for quota in (0.2, 0.5, 0.8):
    q, z = punteggio(riscrivi(lungo, quota, rng))
    print(f"riscritto al {quota:.0%}{'':9} {q:6.0%} {z:6.1f}")
print("\nsopra z = 4 il caso e' quasi escluso")
```

Eseguitelo con `python3 filigrana.py`:

```text
testo                      verdi      z
umano, 200 parole           52%    0.4
segnato, 200 parole         95%   12.7
segnato, 10 parole         100%    3.2
riscritto al 20%             85%    9.9
riscritto al 50%             58%    2.4
riscritto al 80%             46%   -1.3

sopra z = 4 il caso e' quasi escluso
```

Il testo umano ha il 52% di verdi: normale. Quello marcato il **95%**, con z oltre 12. Per caso non succede mai.

Ma guardate le altre righe:

- con **dieci parole** z è 3,2. Tutte verdi, eppure non basta: è troppo poco testo;
- riscrivendone **una su cinque** il segno resiste bene;
- riscrivendone **metà** è quasi sparito.

## Che cosa si può promettere

Una filigrana così dimostra che un testo **è** marcato. Non dimostra che un testo **non** è artificiale: può venire da un altro modello, o essere passato da un traduttore.

E ha altri limiti:

- **Dove non c'è scelta non c'è segno.** Una data, una formula, una citazione hanno una sola versione giusta.
- **Funziona se il modello è di chi mette il segno.** Chi fa girare un modello sul proprio computer può semplicemente non attivarlo.
- **La chiave è delicata.** Chi la ruba può marcare testi altrui, e far passare per artificiale una cosa scritta da una persona.

Per foto e video si usa anche un'altra strada: una **dichiarazione firmata** allegata al file, che racconta con quale strumento è nato e come è stato modificato. È più informativa, ma basta uno screenshot per perderla.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Allora come faccio a sapere se un testo è artificiale?</summary>
<p>Spesso non si può, e conviene dirlo. Se conta davvero, guardate il processo invece del risultato: le bozze, le fonti, una conversazione di cinque minuti con chi dice di averlo scritto.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Una filigrana è una prova statistica: forte quando dice sì, muta quando dice no. Il guaio nasce quando si scambia il silenzio per una risposta.

Dalle prove sui testi a quelle sulle persone. Nel [prossimo capitolo]({{< relref "post/moda-wallet" >}}) si dimostra di essere maggiorenni senza dire quando si è nati.

La mappa completa è nella
[pagina della serie]({{< relref "post/di-moda-smontato-la-serie" >}}).
