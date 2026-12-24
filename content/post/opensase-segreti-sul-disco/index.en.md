---
title: "The encrypted secret that was still on disk"
description: "You updated the row: it now holds the ciphertext. But SQLite doesn't delete, it moves. How OpenSASE protects credentials in the database and why UPDATE isn't enough."
slug: "opensase-segreti-sul-disco"
date: 2026-12-23T13:21:00+01:00
lastmod: 2026-12-23T13:21:00+01:00
categories:
    - Security
    - Cryptography
tags:
    - OpenSASE
    - SQLite
    - Secrets
    - AES-GCM
keywords:
    - secure_delete SQLite
    - write-ahead log
    - cifratura a riposo
    - AES-GCM AAD
    - rotazione chiavi
image: "cover-en.jpg"
toc: true
links:
  - title: "OpenSASE ADR-0062"
    description: "Sealed secrets and key rotation."
    website: https://yuky2020.github.io/opensase/adr/0062-sealed-secrets-and-admin-guessing-limit/
  - title: "SQLite, PRAGMA secure_delete"
    description: "The official documentation."
    website: https://www.sqlite.org/pragma.html#pragma_secure_delete
  - title: "SQLite, Write-Ahead Logging"
    description: "How the -wal file works."
    website: https://www.sqlite.org/wal.html
---

## The problem: the backup nobody watches

To connect to a company's identity provider, OpenSASE has to store a password. It can't keep just the hash,
as it does for users: it has to *use* it, so it needs the real one.

Until recently it sat in the database in the clear. The database is protected, sure. But every database has
**backups**, which end up on another disk, in a bucket, on the laptop of someone trying out a migration.
That's where secrets get lost.

## Seal it, and tie it to the right place

The solution is well known: you encrypt the value with a key that is **not** in the database. Whoever steals
the backup gets unreadable text. OpenSASE uses AES-256-GCM, with a key kept in a separate file.

There is however an attack that encryption alone doesn't stop. Someone who can write to the database, even
without reading, can **copy** another customer's encrypted value into their own row. The program decrypts it
without trouble, and uses it for them.

For this GCM accepts *associated data*: it is neither encrypted nor secret, but if it changes, decryption
fails. OpenSASE puts the purpose and the owner in it:

```text
opensase-secret:oidc-client-secret:acme
```

Globex's value, pasted into Acme's row, no longer opens. Every ciphertext knows whose it is.

## The bug: UPDATE doesn't delete

That left the existing installations. At the first start after the upgrade the program reads the plaintext
values, encrypts them and writes them back. A query confirms it: there's only ciphertext. Done?

No. Someone opening the database **file** could still have found the password. To see why, you have to look
at how SQLite works:

- **Space isn't cleaned.** When a value changes, the old one can stay in the page as free space, waiting to
  be overwritten. Maybe tomorrow, maybe never.
- **Changes don't go straight into the main file.** In WAL mode they first go into a second file, `-wal`.
  Until the checkpoint, the main file contains the **old** version.

```mermaid
flowchart LR
    U["UPDATE:<br/>encrypted secret"] --> W["-wal file<br/>new value"]
    W -. "checkpoint, later" .-> D[".db file<br/>password in the clear"]
    Q["SELECT"] --> W
    B["backup, cp, thief"] --> D
    style D fill:#fde2e4,stroke:#e63946
```

The query and the thief look at two different things. The query asks the database *what is the value*. The
thief asks the disk *which bytes are there*.

The fix is two statements. `secure_delete` makes freed space get overwritten with zeros. A forced checkpoint
empties the `-wal` file, which otherwise could keep earlier versions of the pages.

## Changing the key

If the key file ends up in the wrong hands, you have to replace it. Before, there was no way.

Now a command does it, with the service stopped: it opens every secret with the old key and reseals it with
the new one, in **a single transaction**. If one value doesn't open, nothing changes. A half-done rotation,
with rows locked by different keys, would be worse than no rotation.

It could have been done without stopping the service, by giving every value an indication of its own key.
That was rejected: it would complicate every read, for an operation you do once in a while.

## What it doesn't cover

- **Someone already inside.** The program has to decrypt, so it has the key in memory and the file on disk.
  Encryption protects the database *separated* from the machine: backups, copies, discarded disks.
- **Old backups.** Those made before the upgrade still contain the plaintext values. No program can fix them.
  They have to be deleted, and the passwords changed.
- **The disk under SQLite.** An SSD, or a filesystem with snapshots, can keep blocks SQLite believes it has
  zeroed. There you need
  [full disk encryption]({{< relref "post/cifratura-dischi-luks" >}}).
- **PostgreSQL.** The cleanup concerns SQLite's files. PostgreSQL too keeps old row versions until it cleans
  them up.
- **Losing the key.** Without that file the secrets are unrecoverable. It must be backed up, but **not**
  together with the database backups.

## Lab

Python includes SQLite, so little is needed to see the problem. Save it as `wal.py`:

```python
import os
import sqlite3
import tempfile

SEGRETO = b"password-del-provider"
cartella = tempfile.mkdtemp()


def prova(nome, pulisci):
    db = os.path.join(cartella, nome + ".db")
    c = sqlite3.connect(db, isolation_level=None)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA secure_delete=" + ("ON" if pulisci else "OFF"))
    c.execute("CREATE TABLE oidc (id INTEGER PRIMARY KEY, segreto TEXT)")
    c.execute("INSERT INTO oidc VALUES (1, ?)", (SEGRETO.decode(),))
    c.execute("PRAGMA wal_checkpoint(TRUNCATE)")          # the secret is in the main file

    c.execute("UPDATE oidc SET segreto = 'sealed:v1:Zm9v'")   # now it's "encrypted"
    if pulisci:
        c.execute("PRAGMA wal_checkpoint(TRUNCATE)")

    print(nome)
    print("  la query dice:", c.execute("SELECT segreto FROM oidc").fetchone()[0])
    for f in (db, db + "-wal"):
        dati = open(f, "rb").read() if os.path.exists(f) else b""
        print(f"  {os.path.basename(f):16} {len(dati):6} byte, segreto in chiaro: {SEGRETO in dati}")
    c.close()


prova("ingenuo", pulisci=False)
prova("pulito", pulisci=True)
```

Run it with `python3 wal.py`:

```text
ingenuo
  la query dice: sealed:v1:Zm9v
  ingenuo.db         8192 byte, segreto in chiaro: True
  ingenuo.db-wal     4152 byte, segreto in chiaro: False
pulito
  la query dice: sealed:v1:Zm9v
  pulito.db          8192 byte, segreto in chiaro: False
  pulito.db-wal         0 byte, segreto in chiaro: False
```

In the first case the query shows the encrypted value,
and the file contains the password. Someone copying only the `.db`, as many backup scripts do, would walk off
with the secret.

Try changing the first case by adding the checkpoint but not `secure_delete`. The result depends on where the
new value ends up: sometimes it covers the old one, sometimes not. That's the reason not to leave it to chance.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> why not encrypt the whole database?</summary>
<p>It's a good extra protection, and it doesn't rule this one out. But whoever reads through the program, or
with a backup exported to SQL, sees everything in the clear. Sealing the individual secrets protects them
wherever the row is copied, and lets the less sensitive data stay browsable to understand a fault.</p>
</details>
{{< /rawhtml >}}

## Conclusion

"The value is gone" can mean two things: the query doesn't return it, or the bytes don't exist. For a secret
only the second one counts.

Next time you migrate sensitive data, after the query also run a `grep` on the file. It costs a second.

In the [last chapter of this round]({{< relref "post/opensase-corsa-lockout" >}}), a lockout that triggers after five wrong passwords lets you try two
hundred. The full map is on the [series page]({{< relref "post/opensase-la-serie" >}}).
