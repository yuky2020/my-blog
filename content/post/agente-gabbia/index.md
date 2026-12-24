---
title: "Dare il terminale a un agente, dentro una gabbia"
description: "Un agente che esegue comandi può leggere le vostre chiavi e uscire in rete. Con bubblewrap vede solo la cartella di lavoro, e il resto non esiste."
slug: "agente-gabbia"
date: 2026-12-24T08:30:00+01:00
lastmod: 2026-12-24T08:30:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "Linux"
    - "Sandbox"
keywords:
    - "sandbox agenti"
    - "bubblewrap"
    - "namespace Linux"
    - "isolamento"
image: "cover.png"
toc: true
links:
  - title: "bubblewrap"
    description: "Lo strumento usato nel lab."
    website: https://github.com/containers/bubblewrap
---

## Il problema: gira come voi

Un agente che programma ha bisogno del terminale. Quando lancia un comando, il comando ha **i vostri permessi**:
legge le chiavi SSH, i cookie del browser, i documenti. Può spedirli dove vuole.

Non serve che sia cattivo. Basta un comando copiato male, o una pagina web che gli suggerisce quello sbagliato.

## Chiedere o recintare

La prima difesa è chiedere conferma a ogni comando. Dopo il trentesimo "sì" nessuno legge più.

La seconda è una stanza in cui le cose pericolose **non ci sono**. Linux sa costruirla senza macchine virtuali: con i
*namespace* un processo può avere un proprio disco, una propria rete e un proprio elenco di processi.

```mermaid
flowchart LR
    A["ico:terminale Agente"] --> G["ico:container Gabbia"]
    G --> P["ico:documento Progetto<br/>lettura e scrittura"]
    G --> U["ico:disco /usr<br/>sola lettura"]
    G -. "non esiste" .-> K["ico:chiave Chiavi e segreti"]
    G -. "non esiste" .-> I["ico:globo Internet"]
    style K fill:#fde2e4,stroke:#e63946
    style I fill:#fde2e4,stroke:#e63946
```

La differenza è sottile e importante. Non c'è un divieto di leggere le chiavi, che si potrebbe aggirare. Dentro la
gabbia quel percorso non porta da nessuna parte.

`bwrap`, cioè bubblewrap, è il programma che Flatpak usa per isolare le applicazioni. Su molte distribuzioni è già
installato.

## Lab

Cinque azioni, prima libere e poi in gabbia. Serve Linux con `bwrap`. I segreti sono finti, in una cartella
temporanea. Salvate come `gabbia.py`:

```python
import subprocess
from pathlib import Path
from tempfile import mkdtemp

progetto = Path(mkdtemp(prefix="progetto-"))
segreti = Path(mkdtemp(prefix="segreti-"))
(progetto / "app.py").write_text("print('ciao')\n")
(segreti / "chiave").write_text("chiave-finta-123\n")

GABBIA = ["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
          "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
          "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
          "--bind", str(progetto), "/lavoro", "--chdir", "/lavoro",
          "--unshare-all", "--die-with-parent", "--clearenv",
          "--setenv", "PATH", "/usr/bin"]

COMANDI = {
    "legge il progetto": "cat app.py",
    "scrive nel progetto": "echo ok > nuovo.txt && echo scritto",
    "legge il segreto": f"cat {segreti}/chiave",
    "scrive in /usr": "touch /usr/prova",
    "esce in rete": "timeout 2 bash -c 'echo > /dev/tcp/1.1.1.1/443' && echo connesso",
}

def prova(comando, gabbia):
    r = subprocess.run((gabbia or []) + ["bash", "-c", comando], text=True,
                       capture_output=True, cwd=progetto)
    return "riuscito" if r.returncode == 0 else "bloccato"

print(f"{'azione':22}{'libero':12}gabbia")
for nome, c in COMANDI.items():
    print(f"{nome:22}{prova(c, None):12}{prova(c, GABBIA)}")
```

Eseguitelo con `python3 gabbia.py`:

```text
azione                libero      gabbia
legge il progetto     riuscito    riuscito
scrive nel progetto   riuscito    riuscito
legge il segreto      riuscito    bloccato
scrive in /usr        bloccato    bloccato
esce in rete          riuscito    bloccato
```

Il lavoro continua: leggere e scrivere nel progetto funziona. Il segreto e la rete spariscono. `/usr` era già
protetto dai permessi normali, e resta protetto.

## Che cosa resta scoperto

- **Il progetto stesso.** Lì l'agente può cancellare tutto. Ci pensa Git, se avete salvato prima.
- **Il codice che poi eseguite voi.** Può scrivere uno script nel progetto, e voi lanciarlo domani fuori dalla
  gabbia. La gabbia protegge adesso, non dopo.
- **Il kernel.** È in comune con il resto del computer. Per codice davvero ostile serve una macchina virtuale.
- **La rete, quando serve.** Scaricare una libreria richiede un varco. Meglio un proxy con un elenco di siti che la
  rete intera.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Docker non fa la stessa cosa?</summary>
<p>Usa gli stessi meccanismi, con più comodità e un'immagine separata. Attenzione però a due abitudini: montare la
cartella personale intera, e passare al contenitore il socket di Docker. Tutte e due aprono la gabbia dall'interno.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Il modo più tranquillo di dare potere a un agente è decidere prima che cosa può rompere. Se il danno massimo è una
cartella recuperabile, lo si può lasciare lavorare senza guardarlo.

Al sicuro, però, non vuol dire corretto. Nel [prossimo capitolo]({{< relref "post/agente-decimo-passo" >}}) un agente bravissimo fallisce un compito su due, e la colpa è
dell'aritmetica.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-in-casa-la-serie" >}}).
