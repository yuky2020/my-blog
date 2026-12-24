---
title: "Il pacchetto che esisteva solo nella testa del modello"
description: "Un modello consiglia una libreria inventata. Qualcuno la registra davvero, con dentro codice malevolo. Come fermare un agente prima di \"installa\"."
slug: "attacco-pacchetti-inventati"
date: 2026-12-24T08:38:00+01:00
lastmod: 2026-12-24T08:38:00+01:00
categories:
    - Security
tags:
    - "Agenti"
    - "Supply chain"
    - "Python"
keywords:
    - "slopsquatting"
    - "allucinazione pacchetti"
    - "typosquatting"
    - "PyPI"
    - "npm"
image: "cover.png"
toc: true
links:
  - title: "We Have a Package for You!"
    description: "Lo studio che ha misurato il fenomeno."
    website: https://arxiv.org/abs/2406.10279
---

## Il problema: un nome così credibile

"Per leggere quel file usa `fast-yaml-parser`". Suona bene. Non esiste.

Non è un caso raro. Uno studio presentato nel 2025 ha analizzato oltre due milioni di pacchetti consigliati da vari modelli: **quasi uno su cinque non esisteva**. Con i modelli commerciali la quota era
molto più bassa, intorno al 5%. Oggi i numeri sono probabilmente diversi, ma il meccanismo resta.

Il dettaglio che apre la porta è un altro. Molti nomi inventati **tornano sempre uguali**: chi rifà la stessa domanda riceve la stessa invenzione. Quindi si può prevedere quale nome registrare.

```mermaid
flowchart LR
    M["ico:ingranaggi Modello<br/>inventa un nome"] --> A["ico:attaccante Attaccante<br/>lo registra"]
    A --> R["ico:pacchetto Archivio pubblico"]
    M --> G["ico:terminale Agente<br/>installa quel nome"]
    R --> G
    G --> X["ico:bug Codice malevolo in casa"]
    style X fill:#fde2e4,stroke:#e63946
```

Il fenomeno ha preso il nome di *slopsquatting*. È parente del *typosquatting*, che conta sugli errori di battitura. Qui a sbagliare è la macchina.

## Perché con gli agenti è peggio

Una persona copia il comando, magari cerca il pacchetto, magari nota che ha dodici scaricamenti. Un agente installa e va avanti. E in molti ecosistemi l'installazione può **eseguire codice** subito, prima
ancora che qualcuno usi la libreria.

## Lab

Un archivio finto e cinque nomi proposti da un agente. Solo una funzione decide. Salvate come `installa.py`:

```python
import difflib

# Un finto archivio: nome -> (giorni di vita, scaricamenti al mese)
ARCHIVIO = {"requests": (5300, 900_000_000), "numpy": (6900, 600_000_000),
            "pyyaml": (6800, 500_000_000), "flask-login": (4900, 9_000_000),
            "fast-yaml-parser": (6, 310), "reqeusts": (12, 45)}
# Quello che il progetto usa gia', scelto da una persona
BLOCCATI = {"requests", "numpy", "pyyaml"}

def giudica(nome):
    if nome in BLOCCATI:
        return "ok", "gia' nel progetto"
    if nome not in ARCHIVIO:
        return "FERMO", "non esiste: il modello l'ha inventato"
    simile = difflib.get_close_matches(nome, BLOCCATI, 1, 0.8)
    if simile:
        return "FERMO", f"troppo simile a {simile[0]!r}"
    giorni, scarichi = ARCHIVIO[nome]
    if giorni < 90 or scarichi < 1000:
        return "FERMO", f"nato {giorni} giorni fa, {scarichi} scaricamenti"
    return "chiedi", "sembra serio, ma lo decide una persona"

for nome in ("requests", "flask-login", "yaml-validator-pro",
             "fast-yaml-parser", "reqeusts"):
    print("{:20} {:7} {}".format(nome, *giudica(nome)))
```

Eseguitelo con `python3 installa.py`:

```text
requests             ok      gia' nel progetto
flask-login          chiedi  sembra serio, ma lo decide una persona
yaml-validator-pro   FERMO   non esiste: il modello l'ha inventato
fast-yaml-parser     FERMO   nato 6 giorni fa, 310 scaricamenti
reqeusts             FERMO   troppo simile a 'requests'
```

Le regole sono banali, e tutte insieme lasciano passare da solo **soltanto ciò che era già stato scelto da una persona**. Il resto si ferma o chiede.

Notate `flask-login`: è un pacchetto vero e diffuso, e il programma chiede lo stesso. È voluto. Decidere una nuova dipendenza è una scelta del progetto, non un dettaglio tecnico.

I numeri di giorni e scaricamenti sono soglie da adattare. E non sono una prova: gli scaricamenti si possono gonfiare, e un pacchetto vecchio può essere venduto o rubato.

## In pratica

- **File di lock** con le impronte: l'agente installa da lì, e un'aggiunta appare nella revisione.
- **Un'attesa.** Alcuni gestori di pacchetti permettono di ignorare le versioni pubblicate da pochi giorni. Molti pacchetti malevoli vengono scoperti e tolti proprio in quella finestra.
- **La gabbia.** Se l'installazione gira senza rete verso l'interno e senza segreti, il danno si riduce molto.
- **Niente script di installazione**, dove si può disattivarli.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Se il pacchetto inventato non esiste, che male c'è?</summary>
<p>Nessuno, oggi: il comando fallisce. Il male arriva domani, se qualcuno lo registra e il comando è rimasto scritto in una guida, in un forum o in uno script.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un nome plausibile non è un'informazione. Prima di installare, la domanda non è "suona bene?" ma "chi l'ha scelto?".

Un pacchetto malevolo almeno lascia tracce sul disco. Nel [prossimo capitolo]({{< relref "post/attacco-memoria" >}}) l'attacco si nasconde in un posto più comodo: i ricordi dell'agente.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-sotto-attacco-la-serie" >}}).
