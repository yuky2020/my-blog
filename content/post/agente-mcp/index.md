---
title: "MCP: una presa sola per tutti gli strumenti"
description: "Il protocollo che collega i modelli ai programmi è fatto di righe JSON. Un server e un client completi, con la versione del 2026 che ha tolto la stretta di mano."
slug: "agente-mcp"
date: 2026-12-24T08:25:00+01:00
lastmod: 2026-12-24T08:25:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "MCP"
    - "Python"
keywords:
    - "Model Context Protocol"
    - "MCP server"
    - "JSON-RPC"
    - "stdio"
image: "cover.png"
toc: true
links:
  - title: "Specifica MCP 2026-07-28"
    description: "Le novità della versione usata qui."
    website: https://modelcontextprotocol.io/specification/2026-07-28/changelog
---

## Il problema: ogni strumento, un adattatore

Volete collegare a un assistente il calendario, i file e la domotica. Con tre assistenti diversi e tre servizi, gli
adattatori da scrivere sono nove.

Il **Model Context Protocol** fa quello che ha fatto la presa USB: una forma sola in mezzo. Chi scrive un server lo
scrive una volta, chi scrive un assistente anche. Tre più tre, sei.

## Che cosa passa nel cavo

Meno di quanto si immagini. In locale il server è un programma qualunque, avviato dall'assistente. I due si parlano
sui canali standard: una riga JSON in ingresso, una riga JSON in uscita.

```mermaid
sequenceDiagram
    participant C as Agente
    participant S as Server MCP
    C->>S: server/discover
    S-->>C: versioni e capacità
    C->>S: tools/list
    S-->>C: nome, descrizione, schema
    C->>S: tools/call somma(19, 23)
    S-->>C: "42"
```

La `description` di ogni strumento è la parte sottovalutata. La legge il modello, e in base a quella decide se
usarlo. Una descrizione vaga produce chiamate sbagliate, come un'etichetta scritta male sul quadro elettrico.

## La stretta di mano che non c'è più

Se seguite una guida di un anno fa, troverete una prima richiesta chiamata `initialize`. La versione **2026-07-28**
l'ha tolta. Ogni richiesta porta con sé la versione del protocollo e l'identità di chi chiama, dentro `_meta`.

Il motivo è pratico: senza una sessione da ricordare, un server può essere spostato, duplicato o riavviato fra una
richiesta e l'altra. In cambio ogni messaggio è un po' più lungo.

## Lab

Server e client nello stesso file, senza librerie. Salvate come `mcp_mini.py`:

```python
import json
import subprocess
import sys

SERVER = r'''
import json, sys
VERSIONE = "2026-07-28"
STRUMENTI = [{"name": "somma", "description": "Somma due numeri",
  "inputSchema": {"type": "object", "required": ["a", "b"],
    "properties": {"a": {"type": "number"}, "b": {"type": "number"}}}}]
for riga in sys.stdin:
    m = json.loads(riga)
    p, r, errore = m.get("params", {}), None, None
    if m["method"] == "server/discover":
        r = {"supportedVersions": [VERSIONE], "capabilities": {"tools": {}},
             "_meta": {"io.modelcontextprotocol/serverInfo":
                       {"name": "calcoli", "version": "1.0"}},
             "ttlMs": 60000, "cacheScope": "public"}
    elif m["method"] == "tools/list":
        r = {"tools": STRUMENTI, "ttlMs": 60000, "cacheScope": "public"}
    elif m["method"] == "tools/call" and p["name"] == "somma":
        a = p["arguments"]
        r = {"content": [{"type": "text", "text": str(a["a"] + a["b"])}]}
    else:
        errore = {"code": -32601, "message": "metodo sconosciuto"}
    fine = {"error": errore} if errore else {"result": {"resultType": "complete", **r}}
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], **fine}), flush=True)
'''

p = subprocess.Popen([sys.executable, "-c", SERVER], text=True,
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientInfo": {"name": "prova", "version": "1.0"},
        "io.modelcontextprotocol/clientCapabilities": {}}
conta = 0

def chiedi(metodo, **parametri):
    global conta
    conta += 1
    m = {"jsonrpc": "2.0", "id": conta, "method": metodo,
         "params": {**parametri, "_meta": META}}
    p.stdin.write(json.dumps(m) + "\n")
    p.stdin.flush()
    r = json.loads(p.stdout.readline())
    return r.get("result") or r["error"]

print("server:   ", chiedi("server/discover")["supportedVersions"])
for s in chiedi("tools/list")["tools"]:
    print("strumento:", s["name"], "-", s["description"])
r = chiedi("tools/call", name="somma", arguments={"a": 19, "b": 23})
print("risultato:", r["content"][0]["text"])
print("errore:   ", chiedi("balla"))
p.stdin.close()
p.wait()
```

Eseguitelo con `python3 mcp_mini.py`:

```text
server:    ['2026-07-28']
strumento: somma - Somma due numeri
risultato: 42
errore:    {'code': -32601, 'message': 'metodo sconosciuto'}
```

Manca molto, per esempio la gestione delle versioni diverse. Per un server da usare davvero conviene una delle
librerie ufficiali. Ma la forma è questa, e con questa in mente i registri di un server MCP si leggono a occhio.

Un inciampo classico: un `print` di troppo per fare debug. Lo standard output è il canale del protocollo, e una riga
che non è JSON lo rompe. I messaggi per voi vanno su standard error.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Un server MCP è sicuro?</summary>
<p>È un programma che gira con i vostri permessi, quindi va trattato come ogni programma scaricato da Internet. In più,
le sue descrizioni finiscono davanti al modello. Installate solo quelli di cui conoscete l'origine, e pochi alla
volta.</p>
</details>
{{< /rawhtml >}}

## Conclusione

MCP non rende intelligente nessuno. Mette d'accordo due programmi su come si chiede e come si risponde, e questo
basta a far nascere un ecosistema.

Tra gli strumenti più utili c'è anche il più pericoloso: la riga di comando. Nel [prossimo capitolo]({{< relref "post/agente-gabbia" >}}) gliela diamo, dentro una gabbia.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-in-casa-la-serie" >}}).
