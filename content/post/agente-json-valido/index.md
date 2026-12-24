---
title: "Costringere un modello a scrivere JSON valido"
description: "Chiederlo per favore funziona quasi sempre, e \"quasi\" rompe i programmi. Come si toglie al modello la possibilità di sbagliare virgola."
slug: "agente-json-valido"
date: 2026-12-24T08:10:00+01:00
lastmod: 2026-12-24T08:10:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "JSON"
    - "Python"
keywords:
    - "structured output"
    - "constrained decoding"
    - "grammatica"
    - "JSON Schema"
image: "cover.png"
toc: true
links:
  - title: "JSON Schema"
    description: "Il linguaggio per descrivere la forma di un JSON."
    website: https://json-schema.org/learn/getting-started-step-by-step
---

## Il problema: la virgola in più

Il programma aspetta questo:

```json
{"azione": "accendi", "stanza": "cucina"}
```

Il modello risponde "Certo! Ecco il JSON:" e poi il JSON. Oppure dimentica una virgoletta. Oppure inventa la
stanza "salotto", che in casa non esiste. Nel prompt c'è scritto "rispondi **solo** con JSON", in grassetto. Non
basta, perché è una richiesta e non un vincolo.

## Il punto in cui intervenire

Un modello non scrive una frase. A ogni passo assegna un voto a **tutti** i pezzi di testo possibili, poi se ne
sceglie uno. Tra il voto e la scelta c'è uno spazio, e lì può infilarsi il nostro programma.

```mermaid
flowchart LR
    M["ico:ingranaggi Modello"] -- "un voto per ogni pezzo" --> F["ico:regole Maschera"]
    F -- "restano solo i pezzi ammessi" --> S["Scelta"]
    S --> T["ico:documento Testo"]
    T -- "che cosa può venire dopo?" --> F
```

Dopo `{"azione": "` possono arrivare solo `accendi` o `spegni`. Tutto il resto viene cancellato prima della
scelta. Il modello conserva le sue preferenze, ma può esprimerle solo tra le mosse legali. Si chiama
**decodifica vincolata**.

I programmi che fanno girare modelli in locale di solito la offrono: si passa uno schema o una grammatica, e
loro costruiscono la maschera.

## Lab

Un modello finto che conosce la risposta ma ogni tanto divaga. Prima libero, poi con la maschera. Salvate come
`vincolo.py`:

```python
import json
import random

SCHEMA = {"azione": ["accendi", "spegni"], "stanza": ["cucina", "studio"]}

# Tutte le uscite ammesse: qui sono poche, quindi le elenchiamo.
VALIDE = [json.dumps({"azione": a, "stanza": s})
          for a in SCHEMA["azione"] for s in SCHEMA["stanza"]]
ALFABETO = sorted(set("".join(VALIDE)) | set("!?xyz\n"))

def voti(testo, rng):
    """Finto modello: preferisce il testo giusto, ma ogni tanto divaga."""
    v = {c: rng.random() for c in ALFABETO}
    for ok in VALIDE:
        if ok.startswith(testo) and len(ok) > len(testo):
            v[ok[len(testo)]] += 0.55
    return v

def ammessi(testo):
    return {ok[len(testo)] for ok in VALIDE
            if ok.startswith(testo) and len(ok) > len(testo)}

def genera(rng, vincolo):
    testo = ""
    while len(testo) < 60 and testo not in VALIDE:
        v = voti(testo, rng)
        if vincolo:
            v = {c: p for c, p in v.items() if c in ammessi(testo)}
        testo += max(v, key=v.get)
    return testo

for vincolo in (False, True):
    rng = random.Random(4)
    uscite = [genera(rng, vincolo) for _ in range(500)]
    buone = sum(u in VALIDE for u in uscite)
    print(f"vincolo={vincolo!s:5}  valide {buone}/500  es. {uscite[0]!r}")
```

Eseguitelo con `python3 vincolo.py`:

```text
vincolo=False  valide 10/500  es. '{"azione": "accendi", "stanza": "cucigeuz\nxxe}iipzpxd,{cscz\n'
vincolo=True   valide 500/500  es. '{"azione": "accendi", "stanza": "cucina"}'
```

Libero, ne azzecca **10 su 500**. Con la maschera, 500 su 500. Il modello è lo stesso: gli abbiamo solo tolto le
strade sbagliate. Un modello vero sbaglia molto meno del nostro, ma il ragionamento non cambia. Una probabilità
piccola, moltiplicata per ogni carattere, smette di essere piccola.

Qui le risposte ammesse sono quattro e le elenchiamo tutte. Con uno schema vero sono infinite, e al posto
dell'elenco c'è un automa che tiene il conto di dove si trova nella grammatica.

## Che cosa non garantisce

- **Che sia vero.** `{"stanza": "cucina"}` è valido anche se avevate chiesto lo studio. La forma è salva, il
  contenuto va controllato.
- **Che ci sia una via d'uscita.** Se lo schema non prevede "non ho capito", il modello sceglierà una stanza a
  caso. Conviene aggiungere sempre un valore per il dubbio.
- **Che finisca.** Se si esaurisce lo spazio a metà, il JSON resta tronco.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Non basta controllare dopo e richiedere?</summary>
<p>Spesso sì, ed è la soluzione più semplice con un servizio esterno. Costa un giro in più a ogni errore, e con un
modello piccolo gli errori sono tanti. In locale la maschera è quasi gratis, quindi conviene usarla.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Quando un componente può sbagliare, le strade sono due: pregarlo di non farlo, o rendere l'errore impossibile. La
seconda è quasi sempre più breve.

Ora l'agente parla in modo preciso. Ma la conversazione cresce, e prima o poi non ci sta più. Nel [prossimo capitolo]({{< relref "post/agente-memoria" >}}) bisogna
scegliere che cosa dimenticare.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-in-casa-la-serie" >}}).
