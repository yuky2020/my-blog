---
title: "La regola con l'errore di battitura"
description: "Un campo scritto male e il firewall lascia passare tutto, senza dirlo. Perché le regole di OpenSASE sono dati e non un linguaggio, e perché rifiutano ciò che non conoscono."
slug: "opensase-regole-non-linguaggio"
date: 2026-12-23T20:00:00+01:00
lastmod: 2026-12-23T20:00:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - Policy
    - JSON
    - Firewall
keywords:
    - "policy as code"
    - "validazione JSON"
    - "JSON Schema"
    - "firewall"
image: "cover.png"
toc: true
links:
  - title: "ADR-0005 di OpenSASE"
    description: "Il linguaggio delle regole."
    website: https://yuky2020.github.io/opensase/adr/0005-policy-language/
---

## Il problema: la regola che non fa niente

Un amministratore vuole bloccare un sito. Scrive la regola, la salva, il sistema risponde "ok". Il sito
continua ad aprirsi.

Nella regola c'era scritto `azzione` invece di `azione`. Il programma ha letto i campi che conosceva, ha
ignorato quello strano e ha usato il valore predefinito: consenti. Nessun errore, nessun avviso.

In un'app di ricette è un fastidio. In un firewall è una porta aperta che tutti credono chiusa.

## La tentazione: un linguaggio

Le regole di OpenSASE decidono su ogni connessione e su ogni nome DNS. Per scriverle si potevano prendere
tre strade più potenti di un semplice elenco:

- un **motore di policy generico**, con un linguaggio logico tutto suo;
- un **linguaggio di espressioni**, più piccolo e con esecuzione limitata;
- un **linguaggio inventato apposta**.

Tutte permettono di esprimere quasi qualunque cosa. Ed è qui che nasce il conto da pagare. Le stesse regole
girano in tre posti: sul telefono, sull'Edge e sul Control Plane. Un interprete andrebbe portato in tutti e
tre, compresa l'app Android, dove spazio e memoria contano. E un linguaggio che permette cicli può metterci
un tempo imprevedibile, proprio sul percorso di ogni pacchetto.

C'è poi una ragione meno tecnica. Il portale mostra le regole in un modulo con caselle e menù. Trasformare
un modulo in codice è facile. Trasformare codice qualunque in un modulo, no.

## La scelta: dati, non programmi

Le regole sono un documento JSON con campi fissi. Un solo valutatore, scritto in Go, viene compilato dentro
tutti i componenti: non possono interpretare la stessa regola in due modi.

```mermaid
flowchart LR
    A["ico:utente Amministratore<br/>modulo o riga di comando"] --> C{"Compilazione<br/>campi, reti, riferimenti"}
    C -- "errore con il nome<br/>del campo" --> A
    C -- "valida" --> F["ico:documento Regole firmate"]
    F --> T["ico:telefono Client"]
    F --> E["ico:server Edge"]
    style C fill:#fde2e4,stroke:#e63946
```

Prima di essere salvata, la regola viene **compilata**. Il Control Plane controlla che le reti esistano, che
le porte siano nei limiti, che i riferimenti puntino a qualcosa. Se trova un problema risponde con il
percorso esatto, per esempio `web.rules[0].domains`.

E soprattutto **rifiuta i campi che non conosce**. In Go è una riga, `DisallowUnknownFields`, ma non è il
comportamento predefinito: bisogna chiederlo.

## Severi in scrittura, tolleranti in lettura

Qui c'è una sottigliezza. Il Control Plane rifiuta i campi sconosciuti, ma un Client più vecchio li
**ignora**. Sembra una contraddizione, e invece sono due situazioni diverse.

Chi scrive ha davanti una persona che può correggere. Chi legge riceve un documento già controllato e
firmato: se non conosce un campo, è perché il campo è più nuovo di lui.

Ne segue una regola per chi sviluppa: ogni campo nuovo va definito in modo che ignorarlo sia **sicuro**.
Se non è possibile, il Control Plane deve trattenerlo finché tutti gli Edge lo capiscono.

## Che cosa non copre

- **Gli errori sensati.** Se bloccate `giochi.example` ma il sito è `gioco.example`, la regola è valida e
  inutile. Nessun compilatore conosce le vostre intenzioni.
- **La logica complicata.** "Consenti solo se il ticket è aperto e il turno è di notte" non si può scrivere.
  Se un giorno servisse, la decisione prevede un traduttore sul Control Plane, non un interprete sull'Edge.
- **Il costo per chi sviluppa.** Ogni possibilità nuova richiede di toccare il codice, lo schema e i
  controlli.

## Lab

Due lettori della stessa regola sbagliata. Salvate come `regola.py`:

```python
import json

CAMPI = {"id", "domini", "azione"}


def indulgente(testo):
    """Legge i campi che conosce e ignora gli altri."""
    r = json.loads(testo)
    return {"domini": r.get("domini", []), "azione": r.get("azione", "consenti")}


def severo(testo):
    """Un campo sconosciuto è un errore, con il suo nome."""
    r = json.loads(testo)
    for campo in r:
        if campo not in CAMPI:
            raise ValueError(f"rules[0].{campo}: campo sconosciuto")
    if r.get("azione") not in ("consenti", "blocca"):
        raise ValueError("rules[0].azione: valore mancante o non valido")
    return {"domini": r.get("domini", []), "azione": r["azione"]}


def decide(regola, host):
    if host in regola["domini"]:
        return regola["azione"]
    return "consenti"


# L'amministratore voleva bloccare un sito, ma ha scritto "azzione"
regola = '{"id": "no-giochi", "domini": ["giochi.example"], "azzione": "blocca"}'

print("indulgente:", decide(indulgente(regola), "giochi.example"))
try:
    severo(regola)
except ValueError as errore:
    print("severo:     rifiutata,", errore)

giusta = regola.replace("azzione", "azione")
print("corretta:  ", decide(severo(giusta), "giochi.example"))
```

Eseguitelo con `python3 regola.py`:

```text
indulgente: consenti
severo:     rifiutata, rules[0].azzione: campo sconosciuto
corretta:   blocca
```

Il primo lettore non è scritto male: `get` con un valore predefinito è lo stile che si trova ovunque. Il
problema è che trasforma un errore in un permesso.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Non basta uno schema JSON per controllare tutto?</summary>
<p>Aiuta, e OpenSASE ne pubblica uno: l'editor lo usa per suggerire i campi e segnalare gli errori mentre si
scrive. Ma uno schema descrive la forma, non il significato. Non sa se una rete è scritta bene o se l'app
citata esiste davvero. Per questo l'ultima parola resta al compilatore.</p>
</details>
{{< /rawhtml >}}

## Conclusione

La potenza di un linguaggio si paga ogni volta che qualcuno deve capire che cosa fa una regola. Un formato
più povero, con errori chiari, rende di più, almeno finché basta.

Una di queste regole ha un effetto più pesante delle altre: `inspect`, che chiede all'Edge di aprire il
traffico cifrato. Per farlo serve una chiave molto pericolosa. Il [prossimo capitolo]({{< relref "post/opensase-chiave-ispezione" >}}) racconta dove la teniamo.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
