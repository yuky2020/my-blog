---
title: "The database that is just a file"
description: "No server, no ports, no passwords: SQLite is back in fashion, even in production. The credit goes to three letters, WAL, which we see at work."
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
image: "cover-en.jpg"
toc: true
links:
  - title: "Write-Ahead Logging"
    description: "The official page, with advantages and limits."
    website: https://www.sqlite.org/wal.html
---

## The problem: a database for ten users

You have written a small application. The guide says: install a database server, create users and passwords, open a port, set up backups, keep it updated. For ten users and a 40-megabyte file.

SQLite is a library that writes to **one file**. It is in your phone, in your browser, probably in your car. For years people said: fine for experiments, not for real work. Today many think differently.

## The charge was fair

In the classic mode, whoever writes needs the file all to themselves. If someone is reading, they wait. A report that takes ten seconds stops all sales for ten seconds.

**WAL** mode, *write-ahead log*, changes the gesture. The writer doesn't touch the main file: it appends the changes to the end of a separate **journal**.

```mermaid
flowchart LR
    S["ico:terminale Writer"] --> W["ico:documento WAL journal"]
    L["ico:utente Reader"] --> D["ico:database Main file"]
    L -- "changes up to<br/>when I started" --> W
    W -- "now and then" --> D
```

The reader looks at the file plus the part of the journal that existed **when it started**. Everyone has a consistent snapshot, and nobody gets in the way.

## Lab

A long report that reads, and a sale that arrives in the middle. First the old way, then with WAL. Save it as `diario.py`:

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

    # A long report starts reading and keeps the transaction open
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

    # And two writing at the same time?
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

Run it with `python3 diario.py`:

```text
DELETE  scrittura fallita: database is locked
        il rapporto vede 30, poi 30; appena finito 30
        due scrittori insieme: no, database is locked
WAL     scrittura riuscita
        il rapporto vede 30, poi 30; appena finito 130
        due scrittori insieme: no, database is locked
```

The old way, the sale **fails**: `database is locked`. It is the message that ruined SQLite's reputation.

With WAL it succeeds. And look at the numbers: the report sees 30 from start to finish, even though another 100 came in meanwhile. Only when it starts again does it see 130. A total that changes halfway through the count would be worse than an old one.

The last line states the limit: **two writing at the same time, no**, in either mode. One goes through at a time.

## When it is enough and when it isn't

It is enough more often than you'd think. A write usually takes a fraction of a millisecond or a few milliseconds, so "one at a time" can mean hundreds per second. That is far more than what most sites need.

It isn't enough if:

- the application runs on **several machines** writing to the same data;
- the file sits on a **network disk**: WAL doesn't work there, the documentation says so;
- there are **long** writes, which keep everyone else out.

Three habits for production: turn on WAL, which stays set in the file. Set a `timeout`, so whoever finds it busy waits instead of failing. And take backups with the dedicated command, because copying the file while someone is writing can
give you a broken copy.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> What do you gain compared with a server?</summary>
<p>Time. A query doesn't cross the network: it is a function call. You can run a hundred small queries for one page without thinking about it. And to try a change with real data you copy a file.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The right tool isn't the one that handles a million users. It is the one that handles yours, and that you understand at three in the morning.

That journal you write in before acting is an idea bigger than a database. In the [next chapter]({{< relref "post/moda-esecuzione-durevole" >}}) it saves an order when the power goes out halfway.

The full map is on the
[series page]({{< relref "post/di-moda-smontato-la-serie" >}}).
