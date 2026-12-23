---
title: "Il segreto cifrato che era ancora sul disco"
description: "Avete aggiornato la riga: ora contiene il testo cifrato. Ma SQLite non cancella, sposta. Come OpenSASE protegge le credenziali nel database e perché UPDATE non basta."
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
image: "cover.png"
toc: true
links:
  - title: "ADR-0062 di OpenSASE"
    description: "Segreti sigillati e rotazione della chiave."
    website: https://yuky2020.github.io/opensase/adr/0062-sealed-secrets-and-admin-guessing-limit/
  - title: "SQLite, PRAGMA secure_delete"
    description: "La documentazione ufficiale."
    website: https://www.sqlite.org/pragma.html#pragma_secure_delete
  - title: "SQLite, Write-Ahead Logging"
    description: "Come funziona il file -wal."
    website: https://www.sqlite.org/wal.html
---

## Il problema: il backup che nessuno sorveglia

Per collegarsi al fornitore di identità di un'azienda, OpenSASE deve conservare una password. Non può
tenerne solo l'hash, come per gli utenti: deve *usarla*, quindi gli serve quella vera.

Fino a poco fa stava nel database in chiaro. Il database è protetto, certo. Ma ogni database ha dei
**backup**, che finiscono su un altro disco, in un bucket, sul portatile di chi stava provando una
migrazione. È lì che i segreti si perdono.

## Sigillare, e legare al posto giusto

La soluzione è nota: si cifra il valore con una chiave che **non** sta nel database. Chi ruba il backup ha un
testo illeggibile. OpenSASE usa AES-256-GCM, e una chiave conservata in un file a parte.

C'è però un attacco che la cifratura da sola non ferma. Chi può scrivere nel database, pur senza leggere,
può **copiare** il valore cifrato di un altro cliente nella propria riga. Il programma lo decifra senza
problemi, e lo usa per lui.

Per questo GCM accetta dei *dati associati*: non sono cifrati né segreti, ma se cambiano la decifratura
fallisce. OpenSASE ci mette lo scopo e il proprietario:

```text
opensase-secret:oidc-client-secret:acme
```

Il valore di Globex, incollato nella riga di Acme, non si apre più. Ogni testo cifrato sa di chi è.

## Il bug: UPDATE non cancella

Restavano le installazioni esistenti. Al primo avvio dopo l'aggiornamento il programma legge i valori in
chiaro, li cifra e li riscrive. Una query conferma: c'è solo testo cifrato. Finito?

No. Chi avesse aperto **il file** del database avrebbe potuto trovare ancora la password. Per capire perché,
bisogna guardare come lavora SQLite:

- **Lo spazio non viene pulito.** Quando un valore cambia, quello vecchio può restare nella pagina come
  spazio libero, in attesa di essere sovrascritto. Forse domani, forse mai.
- **Le modifiche non vanno subito nel file principale.** Nella modalità WAL finiscono prima in un secondo
  file, `-wal`. Fino al travaso, il file principale contiene la versione **vecchia**.

```mermaid
flowchart LR
    U["UPDATE:<br/>segreto cifrato"] --> W["file -wal<br/>valore nuovo"]
    W -. "travaso, più tardi" .-> D["file .db<br/>password in chiaro"]
    Q["SELECT"] --> W
    B["backup, cp, ladro"] --> D
    style D fill:#fde2e4,stroke:#e63946
```

La query e il ladro guardano due cose diverse. La query chiede al database *qual è il valore*. Il ladro
chiede al disco *quali byte ci sono*.

La correzione è di due istruzioni. `secure_delete` fa sovrascrivere con zeri ciò che si libera. Un travaso
forzato svuota il file `-wal`, che altrimenti potrebbe conservare versioni precedenti delle pagine.

## Cambiare la chiave

Se il file della chiave finisce nelle mani sbagliate, bisogna sostituirlo. Prima non c'era modo.

Ora lo fa un comando, a servizio fermo: apre ogni segreto con la chiave vecchia e lo richiude con la nuova,
in **una sola transazione**. Se un valore non si apre, non cambia nulla. Una rotazione a metà, con righe
chiuse da chiavi diverse, sarebbe peggio di nessuna rotazione.

Si poteva fare senza fermare il servizio, dando a ogni valore l'indicazione della propria chiave. È stato
scartato: complicherebbe ogni lettura, per un'operazione che si fa una volta ogni tanto.

## Che cosa non copre

- **Chi è già dentro.** Il programma deve decifrare, quindi ha la chiave in memoria e il file sul disco. La
  cifratura protegge il database *separato* dalla macchina: backup, copie, dischi dismessi.
- **I backup vecchi.** Quelli fatti prima dell'aggiornamento contengono ancora i valori in chiaro. Nessun
  programma può correggerli. Vanno eliminati, e le password cambiate.
- **Il disco sotto SQLite.** Un SSD, o un filesystem con snapshot, può conservare blocchi che SQLite crede
  di aver azzerato. Lì serve la
  [cifratura dell'intero disco]({{< relref "post/cifratura-dischi-luks" >}}).
- **PostgreSQL.** La pulizia riguarda i file di SQLite. Anche PostgreSQL conserva versioni vecchie delle
  righe finché non le ripulisce.
- **La perdita della chiave.** Senza quel file i segreti sono irrecuperabili. Va salvato, ma **non** insieme
  ai backup del database.

## Lab

Python include SQLite, quindi basta poco per vedere il problema. Salvate come `wal.py`:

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
    c.execute("PRAGMA wal_checkpoint(TRUNCATE)")          # il segreto è nel file principale

    c.execute("UPDATE oidc SET segreto = 'sealed:v1:Zm9v'")   # ora è "cifrato"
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

Eseguitelo con `python3 wal.py`:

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

Nel primo caso la query mostra il valore cifrato, e il file contiene la password. Chi copiasse solo il `.db`,
come fanno molti script di backup, porterebbe via il segreto.

Provate a cambiare il primo caso aggiungendo il travaso ma non `secure_delete`. Il risultato dipende da dove
finisce il valore nuovo: a volte copre quello vecchio, a volte no. È il motivo per non affidarsi al caso.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché non cifrare l'intero database?</summary>
<p>È una buona protezione in più, e non esclude questa. Ma chi legge attraverso il programma, o con un
backup esportato in SQL, vede tutto in chiaro. Sigillare i singoli segreti li protegge ovunque la riga
venga copiata, e permette ai dati meno delicati di restare consultabili per capire un guasto.</p>
</details>
{{< /rawhtml >}}

## Conclusione

"Il valore non c'è più" può voler dire due cose: la query non lo restituisce, oppure i byte non esistono. Per
un segreto conta solo la seconda.

La prossima volta che migrate dati sensibili, dopo la query fate anche un `grep` sul file. Costa un secondo.

Nell'[ultimo capitolo di questo giro]({{< relref "post/opensase-corsa-lockout" >}}), un blocco che scatta dopo cinque password sbagliate e ne lascia provare
duecento. La mappa completa è nella [pagina della serie]({{< relref "post/opensase-la-serie" >}}).
