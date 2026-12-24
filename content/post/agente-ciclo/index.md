---
title: "Un agente è un ciclo while"
description: "Dietro la parola \"agente\" c'è un ciclo di venti righe: il modello propone, il programma esegue, il risultato torna indietro. Costruiamolo."
slug: "agente-ciclo"
date: 2026-12-24T08:05:00+01:00
lastmod: 2026-12-24T08:05:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "Python"
    - "LLM"
keywords:
    - "agenti AI"
    - "tool calling"
    - "agent loop"
    - "Python"
image: "cover.png"
toc: true
links:
  - title: "Building effective agents"
    description: "La guida di Anthropic ai disegni più semplici."
    website: https://www.anthropic.com/engineering/building-effective-agents
---

## Il problema: un modello non fa niente

Un modello linguistico riceve testo e restituisce testo. Non apre file, non manda posta, non sa che ore sono.
Eppure gli agenti prenotano, programmano, mettono in ordine cartelle. Chi muove le mani?

Le muove un programma normale, attorno al modello. Il modello **chiede**, il programma **esegue**. Tutto qui.

## Il ciclo

```mermaid
flowchart LR
    U["ico:utente Domanda"] --> M["ico:ingranaggi Modello"]
    M -- "usa questo strumento" --> P["ico:terminale Programma"]
    P -- "ecco il risultato" --> M
    M -- "ho finito" --> R["ico:ok Risposta"]
```

A ogni giro il modello riceve la conversazione intera e sceglie una di due strade:

- **chiede uno strumento**, scrivendone il nome e gli argomenti;
- **risponde**, e il ciclo finisce.

Se chiede uno strumento, il programma lo esegue, aggiunge il risultato alla conversazione e ricomincia. Il
modello non ricorda il giro precedente: lo rilegge. Tutta la memoria di un agente è quel testo che si allunga.

## Tre dettagli che contano

**Il tetto ai passi.** Senza un limite, un modello confuso gira per sempre. Un `for` con un massimo costa una
parola in più di un `while True`.

**L'errore è un risultato.** Se il file non esiste, il programma non deve morire. Deve dirlo al modello, che al
giro dopo può correggersi. È il motivo per cui un agente sembra "ragionare" sugli sbagli: glieli raccontiamo.

**L'elenco è chiuso.** Il modello può chiedere quello che vuole, anche uno strumento inventato. Il programma esegue solo quelli in elenco, e per gli altri risponde con un errore. Il potere di un agente non sta nel
modello, sta in quell'elenco. Se non c'è `cancella`, non cancella.

## Lab

Un agente completo, con un modello finto al posto di quello vero: decide con due `if`, ma parla la stessa
lingua. Salvate come `agente.py`:

```python
import json
from pathlib import Path
from tempfile import mkdtemp

CASA = Path(mkdtemp())
(CASA / "spesa.txt").write_text("latte\npane\nuova\n")
(CASA / "note.txt").write_text("chiamare l'idraulico\n")

STRUMENTI = {
    "elenca": lambda: sorted(p.name for p in CASA.iterdir()),
    "leggi": lambda nome: (CASA / nome).read_text(),
}

def modello(messaggi):
    """Finto modello: guarda la conversazione e decide la prossima mossa."""
    fatti = [m for m in messaggi if m["ruolo"] == "strumento"]
    if len(fatti) == 0:
        return {"strumento": "elenca", "argomenti": {}}
    if len(fatti) == 1:
        return {"strumento": "leggi", "argomenti": {"nome": "spesa.txt"}}
    righe = json.loads(fatti[-1]["testo"]).split()
    return {"risposta": f"Devi comprare {len(righe)} cose: {', '.join(righe)}."}

def agente(domanda, passi=8):
    messaggi = [{"ruolo": "utente", "testo": domanda}]
    for n in range(1, passi + 1):
        mossa = modello(messaggi)
        if "risposta" in mossa:
            return mossa["risposta"]
        nome, arg = mossa["strumento"], mossa["argomenti"]
        try:
            esito = STRUMENTI[nome](**arg)
        except Exception as e:
            esito = f"errore: {e}"
        print(f"passo {n}: {nome}({arg}) -> {esito!r}")
        messaggi.append({"ruolo": "strumento", "testo": json.dumps(esito)})
    return "Mi fermo: troppi passi."

print(agente("Che cosa devo comprare?"))
```

Eseguitelo con `python3 agente.py`:

```text
passo 1: elenca({}) -> ['note.txt', 'spesa.txt']
passo 2: leggi({'nome': 'spesa.txt'}) -> 'latte\npane\nuova\n'
Devi comprare 3 cose: latte, pane, uova.
```

Per farne uno vero basta riscrivere la funzione `modello`, in modo che spedisca i messaggi a un modello in
locale e ne legga la risposta. Il ciclo resta identico.

Provate a chiedere un file che non c'è: cambiate `spesa.txt` in `spese.txt`. L'agente non esplode: l'errore
entra nella conversazione come un risultato qualsiasi. Il nostro modello finto però non lo capisce, e lo legge
come se fosse la lista:

```text
Devi comprare 9 cose: errore:, [Errno, 2], No, such, file, or, directory:, ...
```

Uno vero, di solito, rilegge l'elenco e ritenta. Il ciclo è lo stesso, la differenza la fa chi decide.

Un avvertimento prima di dargli file veri: `leggi` accetta qualunque percorso, anche fuori dalla cartella. Come si
chiude quella porta è nel [capitolo sulla gabbia]({{< relref "post/agente-gabbia" >}}).

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Allora perché alcuni agenti funzionano molto meglio di altri?</summary>
<p>A parità di modello, la differenza sta nel contorno: quali strumenti ci sono, come sono descritti, quanto sono
chiari gli errori, che cosa resta nella conversazione. Gli altri capitoli parlano quasi solo di questo.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Tolta l'aura, un agente è un ciclo con un limite, un elenco di funzioni e un testo che cresce. Capirlo toglie un
po' di magia e molta paura: ogni cosa che può fare passa da una riga che avete scritto voi.

Il punto fragile è in mezzo: il modello scrive testo, il programma si aspetta una chiamata precisa. Nel [prossimo capitolo]({{< relref "post/agente-json-valido" >}}) lo
costringiamo a non sbagliare una virgola.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-in-casa-la-serie" >}}).
