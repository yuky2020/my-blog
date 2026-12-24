---
title: "Ricominciare dal punto esatto in cui è andata via la corrente"
description: "Il cliente ha pagato, poi il server si è spento. Rifacendo tutto paga due volte. L'esecuzione durevole scrive un diario e rilegge invece di rifare."
slug: "moda-esecuzione-durevole"
date: 2026-12-24T08:39:00+01:00
lastmod: 2026-12-24T08:39:00+01:00
categories:
    - Software
tags:
    - "Sistemi distribuiti"
    - "Affidabilità"
    - "Python"
keywords:
    - "durable execution"
    - "workflow"
    - "idempotenza"
    - "retry"
    - "saga"
image: "cover.png"
toc: true
links:
  - title: "Idempotenza"
    description: "Il concetto che regge tutto il resto."
    website: https://en.wikipedia.org/wiki/Idempotence
---

## Il problema: a metà strada

Un ordine ha due passi: addebitare la carta, spedire il pacco. Tra il primo e il secondo il server si spegne. Al riavvio che cosa fate?

- **Niente**: il cliente ha pagato e non riceve nulla.
- **Tutto da capo**: il cliente paga due volte.

Chi ha scritto applicazioni serie conosce il rimedio artigianale: una colonna `stato`, un programma che ogni minuto cerca gli ordini a metà, una coda, e molti casi dimenticati. La logica di due righe diventa un sistema.

## Il diario dei passi

L'**esecuzione durevole**, che oggi si trova in molti prodotti, propone un'altra strada. Scrivete il codice normale, dall'alto in basso. Ogni passo importante, appena finito, viene annotato su disco con il suo risultato.

Se tutto crolla, il programma riparte **dalla prima riga**. Ma quando incontra un passo già annotato non lo esegue: **rilegge il risultato** e prosegue.

```mermaid
flowchart LR
    I["ico:orologio Riavvio"] --> A{"Addebito<br/>nel diario?"}
    A -- "sì: ricevuta-501" --> S{"Spedizione<br/>nel diario?"}
    A -- "no" --> E["Esegui e annota"]
    S -- "no" --> F["ico:pacchetto Esegui e annota"]
    F --> O["ico:ok Finito"]
```

Sembra che il programma si sia addormentato e risvegliato nello stesso punto. In realtà ha ripercorso la strada in fretta, su binari già posati.

## Lab

Un ordine, un crollo a metà, un secondo tentativo. Salvate come `ordine.py`:

```python
import json
from pathlib import Path
from tempfile import mkdtemp

class Crollo(Exception):
    pass

class Flusso:
    """Esegue i passi una volta sola, annotando ogni risultato su disco."""
    def __init__(self, diario):
        self.diario = diario
        self.fatti = {}
        if diario.exists():
            for r in diario.read_text().splitlines():
                nome, esito = json.loads(r)
                self.fatti[nome] = esito

    def passo(self, nome, funzione):
        if nome in self.fatti:
            print(f"   {nome}: gia' fatto, rileggo {self.fatti[nome]!r}")
            return self.fatti[nome]
        esito = funzione()
        with self.diario.open("a") as f:
            f.write(json.dumps([nome, esito]) + "\n")
        print(f"   {nome}: eseguito -> {esito!r}")
        return esito

MONDO = {"addebiti": 0, "spedizioni": 0}
corrente_ok = False

def addebita():
    MONDO["addebiti"] += 1
    return "ricevuta-501"

def spedisci():
    if not corrente_ok:
        raise Crollo("salta la corrente")
    MONDO["spedizioni"] += 1
    return "pacco-77"

def ordine(flusso):
    ricevuta = flusso.passo("addebito", addebita)
    pacco = flusso.passo("spedizione", spedisci)
    return f"{ricevuta} e {pacco}"

diario = Path(mkdtemp()) / "ordine-1.log"
for tentativo in (1, 2):
    print(f"tentativo {tentativo}")
    try:
        print("   finito:", ordine(Flusso(diario)))
    except Crollo as e:
        print("   CROLLO:", e)
        corrente_ok = True
print(MONDO)
```

Eseguitelo con `python3 ordine.py`:

```text
tentativo 1
   addebito: eseguito -> 'ricevuta-501'
   CROLLO: salta la corrente
tentativo 2
   addebito: gia' fatto, rileggo 'ricevuta-501'
   spedizione: eseguito -> 'pacco-77'
   finito: ricevuta-501 e pacco-77
{'addebiti': 1, 'spedizioni': 1}
```

La funzione `ordine` è di tre righe, e non sa niente di crolli. Al secondo giro l'addebito viene **riletto**: un addebito, una spedizione.

## La crepa, e il suo rattoppo

C'è un istante scoperto. L'addebito riesce, e la corrente va via **prima** di scrivere nel diario. Al riavvio il passo risulta mai fatto, e il cliente paga due volte.

Il diario da solo non può chiudere quella fessura. Serve l'aiuto di chi sta dall'altra parte: gli si manda, insieme alla richiesta, un **numero d'ordine sempre uguale**. "Addebita 30 euro, operazione ordine-1". Se la riceve due volte, la seconda
risponde "già fatto". Si chiama **idempotenza**, e i servizi di pagamento seri la offrono.

L'altra regola: il codice tra un passo e l'altro deve comportarsi sempre allo stesso modo. Se decide in base all'ora o a un numero casuale, al secondo giro può prendere un'altra strada, e il diario non combacia più. Anche l'ora, quindi, va presa
dentro un passo.

## Perché proprio adesso

Per gli agenti. Un agente che lavora un'ora fa decine di chiamate lente e costose, e ognuna può fallire. Ricominciare da zero al quarantesimo passo vuol dire ripagare tutto, e ottenere risposte **diverse** dalle prime. Il diario è la soluzione naturale.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Mi serve un prodotto apposito?</summary>
<p>Per un caso semplice no: una tabella con passo e risultato fa molta strada. I prodotti aggiungono quello che è noioso scrivere: attese di giorni, tentativi con pause crescenti, una pagina per vedere dove si è fermato tutto.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un sistema affidabile non è quello che non cade. È quello che, rialzandosi, sa che cosa aveva già fatto.

Il diario prova che cosa è successo. E chi prova che un testo l'ha scritto una macchina? Nel [prossimo capitolo]({{< relref "post/moda-filigrana" >}}) si nasconde una firma tra le parole.

La mappa completa è nella
[pagina della serie]({{< relref "post/di-moda-smontato-la-serie" >}}).
