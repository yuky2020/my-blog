---
title: "L'agente che gira in tondo"
description: "Stesso comando, stesso errore, trenta volte. Come accorgersi che un agente si è incantato, senza fermare quello che sta lavorando bene."
slug: "agente-in-tondo"
date: 2026-12-24T08:40:00+01:00
lastmod: 2026-12-24T08:40:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "Affidabilità"
    - "Python"
keywords:
    - "loop agenti"
    - "budget"
    - "rilevamento cicli"
    - "costi LLM"
image: "cover.png"
toc: true
links:
  - title: "Building effective agents"
    description: "Perché servono condizioni di arresto."
    website: https://www.anthropic.com/engineering/building-effective-agents
---

## Il problema: quaranta minuti per niente

Lasciate un agente a sistemare un test. Tornate dopo pranzo e lo trovate al lavoro: ha lanciato lo stesso test
quaranta volte. Manca una libreria, il messaggio lo dice, e lui riprova con immutato ottimismo.

Per il modello ogni giro è una decisione ragionevole. Il problema si vede solo guardando **la sequenza**, e il
modello non è bravo a guardarsi da fuori. È un lavoro per il programma attorno.

## Quattro modi di non finire

```mermaid
flowchart TB
    T["Testardo<br/>A, A, A, A"] --> G["ico:lente Guardiano"]
    I["Indeciso<br/>A, B, A, B"] --> G
    V["Vago<br/>A, B, C, D, E..."] --> G
    B["Bravo<br/>4 errori, 3, 2, 1"] --> G
    G -- "si ripete" --> F["ico:stop Fermo"]
    G -- "budget finito" --> F
    G -- "progredisce" --> O["ico:ok Avanti"]
```

Il **testardo** ripete. L'**indeciso** oscilla tra due scelte. Il **vago** cambia sempre qualcosa e non arriva mai. Il
**bravo** ripete anche lui: lancia lo stesso test quattro volte, ma ogni volta con un errore in meno.

Qui sta il punto. Contare i comandi uguali fermerebbe anche il bravo. Bisogna contare le coppie uguali: **stesso
comando e stesso risultato**. Se il risultato cambia, qualcosa si muove.

## Lab

I quattro caratteri davanti allo stesso guardiano. Salvate come `guardiano.py`:

```python
import hashlib
import json

def impronta(strumento, argomenti, esito):
    t = json.dumps([strumento, argomenti, esito], sort_keys=True)
    return hashlib.sha256(t.encode()).hexdigest()[:8]

class Guardiano:
    def __init__(self, passi=30, ripetizioni=3):
        self.passi, self.ripetizioni = passi, ripetizioni
        self.visti, self.n = {}, 0

    def controlla(self, strumento, argomenti, esito):
        self.n += 1
        i = impronta(strumento, argomenti, esito)
        self.visti[i] = self.visti.get(i, 0) + 1
        if self.visti[i] >= self.ripetizioni:
            return f"stessa mossa e stesso esito per {self.visti[i]} volte"
        if self.n >= self.passi:
            return "budget di passi finito"

def testardo():
    while True:
        yield "test", {"file": "app.py"}, "ImportError: yaml"

def indeciso():
    while True:
        yield "modifica", {"timeout": 5}, "ok"
        yield "modifica", {"timeout": 10}, "ok"

def bravo():
    for n in (3, 2, 1, 0):
        yield "test", {"file": "app.py"}, f"{n} errori"

def vago():
    n = 0
    while True:
        n += 1
        yield "cerca", {"testo": f"soluzione {n}"}, "niente"

for agente in (testardo, indeciso, bravo, vago):
    g = Guardiano()
    motivo = None
    for mossa in agente():
        motivo = g.controlla(*mossa)
        if motivo:
            break
    print(f"{agente.__name__:9} {g.n:2} passi  {motivo or 'finito da solo'}")
```

Eseguitelo con `python3 guardiano.py`:

```text
testardo   3 passi  stessa mossa e stesso esito per 3 volte
indeciso   5 passi  stessa mossa e stesso esito per 3 volte
bravo      4 passi  finito da solo
vago      30 passi  budget di passi finito
```

Il testardo dura tre passi, l'indeciso cinque. Il bravo finisce senza accorgersi di nulla. Il vago sfugge al
controllo delle ripetizioni, e lo ferma il budget: per questo servono tutti e due.

## Che cosa fare dopo l'allarme

Spegnere è l'ultima scelta. Prima si può provare a **cambiare qualcosa**:

- dire al modello che cosa sta succedendo: "hai già provato tre volte, con lo stesso errore";
- togliergli lo strumento che sta abusando;
- fermarsi e chiedere a una persona, con un riassunto di due righe.

Il budget non è fatto solo di passi. Contano anche il tempo, i token e, se il modello è a pagamento, i soldi. Il
limite va messo prima di partire, quando si è ancora lucidi.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> E se il risultato contiene l'ora, e quindi cambia sempre?</summary>
<p>L'impronta non coinciderà mai, e il guardiano resterà cieco. Prima di confrontare conviene togliere orari, durate e
numeri di processo. È la stessa pulizia che si fa per raggruppare gli errori nei registri.</p>
</details>
{{< /rawhtml >}}

## Conclusione

L'ostinazione è una virtù solo se il mondo risponde in modo diverso. Un programma che confronta due impronte lo
capisce meglio di chi ci sta dentro.

Quando non gira in tondo, un agente scrive. E modificare un file già esistente è più insidioso di quanto sembri. Nel
[prossimo capitolo]({{< relref "post/agente-modificare-file" >}}) una riga finisce nella funzione sbagliata.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-in-casa-la-serie" >}}).
