---
title: "Il database che è solo un file"
description: "Niente server, niente porte, niente password: SQLite è tornato di moda anche in produzione. Il merito è di tre lettere, WAL, che vediamo all'opera."
slug: "moda-sqlite"
date: 2026-12-24T08:34:00+01:00
lastmod: 2026-12-24T08:34:00+01:00
categories:
    - Software
tags:
    - "SQLite"
    - "Database"
    - "Python"
keywords:
    - "SQLite"
    - "WAL"
    - "concorrenza"
    - "database in produzione"
image: "cover.png"
toc: true
links:
  - title: "Write-Ahead Logging"
    description: "La pagina ufficiale, con vantaggi e limiti."
    website: https://www.sqlite.org/wal.html
---

## Il problema: un database per dieci utenti

Avete scritto un'applicazione piccola. La guida dice: installa un server di database, crea utenti e password, apri una porta, configura i backup, aggiorna. Per dieci utenti e un file da 40 megabyte.

SQLite è una libreria che scrive in **un file**. È nel vostro telefono, nel browser, probabilmente nell'auto. Per anni si è detto: va bene per le prove, non per il lavoro vero. Oggi molti la pensano diversamente.

## L'accusa era fondata

Nella modalità classica, chi scrive ha bisogno del file tutto per sé. Se qualcuno sta leggendo, aspetta. Un rapporto che impiega dieci secondi ferma tutte le vendite per dieci secondi.

La modalità **WAL**, *write-ahead log*, cambia il gesto. Chi scrive non tocca il file principale: aggiunge le novità in fondo a un **diario** a parte.

```mermaid
flowchart LR
    S["ico:terminale Chi scrive"] --> W["ico:documento Diario WAL"]
    L["ico:utente Chi legge"] --> D["ico:database File principale"]
    L -- "le novità fino<br/>a quando ho iniziato" --> W
    W -- "ogni tanto" --> D
```

Chi legge guarda il file più la parte di diario che esisteva **quando ha cominciato**. Ognuno ha una fotografia coerente, e nessuno disturba.

## Lab

Un rapporto lungo che legge, e una vendita che arriva nel mezzo. Prima alla vecchia maniera, poi con WAL. Salvate come `diario.py`:

```python
import sqlite3
from pathlib import Path
from tempfile import mkdtemp

def prova(modo):
    f = Path(mkdtemp()) / "negozio.db"
    a = sqlite3.connect(f, isolation_level=None)
    a.execute(f"PRAGMA journal_mode={modo}")
    a.execute("CREATE TABLE ordini(euro INT)")
    a.execute("INSERT INTO ordini VALUES (10), (20)")

    lettore = sqlite3.connect(f, isolation_level=None)
    scrittore = sqlite3.connect(f, isolation_level=None, timeout=0.2)

    # Un rapporto lungo comincia a leggere e tiene aperta la transazione
    lettore.execute("BEGIN")
    prima = lettore.execute("SELECT sum(euro) FROM ordini").fetchone()[0]
    try:
        scrittore.execute("INSERT INTO ordini VALUES (100)")
        esito = "riuscita"
    except sqlite3.OperationalError as e:
        esito = f"fallita: {e}"
    durante = lettore.execute("SELECT sum(euro) FROM ordini").fetchone()[0]
    lettore.execute("COMMIT")
    dopo = lettore.execute("SELECT sum(euro) FROM ordini").fetchone()[0]
    print(f"{modo:7} scrittura {esito}")
    print(f"        il rapporto vede {prima}, poi {durante}; appena finito {dopo}")

    # E due che scrivono insieme?
    a.execute("BEGIN IMMEDIATE")
    try:
        scrittore.execute("INSERT INTO ordini VALUES (1)")
        print("        due scrittori insieme: si'")
    except sqlite3.OperationalError as e:
        print("        due scrittori insieme: no,", e)
    a.execute("ROLLBACK")

for modo in ("DELETE", "WAL"):
    prova(modo)
```

Eseguitelo con `python3 diario.py`:

```text
DELETE  scrittura fallita: database is locked
        il rapporto vede 30, poi 30; appena finito 30
        due scrittori insieme: no, database is locked
WAL     scrittura riuscita
        il rapporto vede 30, poi 30; appena finito 130
        due scrittori insieme: no, database is locked
```

Alla vecchia maniera la vendita **fallisce**: `database is locked`. È il messaggio che ha rovinato la reputazione di SQLite.

Con WAL riesce. E guardate i numeri: il rapporto vede 30 dall'inizio alla fine, anche se intanto sono entrati altri 100. Solo quando ricomincia vede 130. Un totale che cambia a metà conto sarebbe peggio di uno vecchio.

L'ultima riga dice il limite: **due che scrivono insieme no**, in nessuna modalità. Ne passa uno alla volta.

## Quando basta e quando no

Basta più spesso di quanto si creda. Una scrittura dura di solito una frazione di millisecondo o pochi millisecondi, quindi "una alla volta" può voler dire centinaia al secondo. È molto più di quello che serve a gran parte dei siti.

Non basta se:

- l'applicazione gira su **più macchine** che scrivono sugli stessi dati;
- il file sta su un **disco di rete**: WAL lì non funziona, lo dice la documentazione;
- ci sono scritture **lunghe**, che tengono fuori tutti gli altri.

Tre abitudini per la produzione: attivare WAL, che resta impostato nel file. Mettere un `timeout`, così chi trova occupato aspetta invece di fallire. E fare i backup con il comando apposito, perché copiare il file mentre qualcuno scrive può
darvi una copia rotta.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Che cosa ci si guadagna rispetto a un server?</summary>
<p>Tempo. Una domanda non attraversa la rete: è una chiamata di funzione. Si possono fare cento piccole interrogazioni per una pagina senza pensarci. E per provare una modifica con dati veri si copia un file.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Lo strumento giusto non è quello che regge un milione di utenti. È quello che regge i vostri, e che capite alle tre di notte.

Quel diario in cui si scrive prima di agire è un'idea più grande di un database. Nel [prossimo capitolo]({{< relref "post/moda-esecuzione-durevole" >}}) salva un ordine quando va via la corrente a metà.

La mappa completa è nella
[pagina della serie]({{< relref "post/di-moda-smontato-la-serie" >}}).
