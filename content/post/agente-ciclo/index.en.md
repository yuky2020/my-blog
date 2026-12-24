---
title: "An agent is a while loop"
description: "Behind the word 'agent' sits a twenty-line loop: the model proposes, the program runs, the result comes back. Let's build one."
slug: "agente-ciclo"
date: 2026-12-24T08:05:00+01:00
lastmod: 2026-12-24T08:05:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "Python"
    - "LLM"
keywords:
    - "AI agents"
    - "tool calling"
    - "agent loop"
    - "Python"
image: "cover-en.jpg"
toc: true
links:
  - title: "Building effective agents"
    description: "Anthropic's guide to the simplest designs."
    website: https://www.anthropic.com/engineering/building-effective-agents
---

## The problem: a model does nothing

A language model takes text in and sends text out. It does not open files, does not send email, does
not know what time it is. Yet agents book trips, write code, and tidy up folders. Who moves the hands?

An ordinary program wrapped around the model does. The model **asks**, the program **runs**. That is all.

## The loop

```mermaid
flowchart LR
    U["ico:utente Question"] --> M["ico:ingranaggi Model"]
    M -- "use this tool" --> P["ico:terminale Program"]
    P -- "here is the result" --> M
    M -- "I am done" --> R["ico:ok Answer"]
```

On every turn the model gets the entire conversation and picks one of two paths:

- **it asks for a tool**, writing its name and arguments;
- **it answers**, and the loop ends.

If it asks for a tool, the program runs it, appends the result to the conversation, and goes again. The
model does not remember the previous turn: it rereads it. An agent's entire memory is that growing text.

## Three details that matter

**A cap on steps.** Without a limit, a confused model spins forever. A `for` with a ceiling costs one
extra word over a `while True`.

**An error is a result.** If the file does not exist, the program must not crash. It has to tell the
model, so the model can correct itself on the next turn. That is why an agent looks like it "reasons"
through mistakes: we tell it about them.

**The list is closed.** The model can ask for anything it wants, even a made-up tool. The program only
runs the ones on its list, and replies with an error for everything else. An agent's power does not live
in the model; it lives in that list. If `cancella` is not on it, it cannot delete anything.

## Lab

A complete agent, with a fake model standing in for a real one: it decides with two `if` statements,
but it speaks the same language. Save it as `agente.py`:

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

Run it with `python3 agente.py`:

```text
passo 1: elenca({}) -> ['note.txt', 'spesa.txt']
passo 2: leggi({'nome': 'spesa.txt'}) -> 'latte\npane\nuova\n'
Devi comprare 3 cose: latte, pane, uova.
```

To turn it into a real one, all you have to do is rewrite the `modello` function so it sends the
messages to a local model and reads the reply back. The loop stays identical.

Try asking for a file that is not there: change `spesa.txt` to `spese.txt`. The agent does not blow up:
the error enters the conversation like any other result. Our fake model does not understand it, though,
and reads it as if it were the shopping list:

```text
Devi comprare 9 cose: errore:, [Errno, 2], No, such, file, or, directory:, ...
```

A real model will usually reread the file list and try again. The loop is the same; the difference is
who makes the decisions.

One warning before you hand it real files: `leggi` accepts any path, even outside the folder. How to
close that door is in the [chapter on the sandbox]({{< relref "post/agente-gabbia" >}}).

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Then why do some agents work much better than others?</summary>
<p>Given the same model, the difference is in everything around it: which tools exist, how they are
described, how clear the errors are, and what stays in the conversation. The remaining chapters are
almost entirely about that.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Strip away the mystique and an agent is a bounded loop, a list of functions, and a growing piece of
text. Understanding that removes a bit of magic and a lot of fear: everything it can do goes through a
line of code you wrote.

The fragile spot is in the middle: the model writes text, and the program expects a precise call. In
the [next chapter]({{< relref "post/agente-json-valido" >}}) we force it not to miss a single comma.

The full map is on the
[series page]({{< relref "post/agenti-in-casa-la-serie" >}}).
