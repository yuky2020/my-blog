---
title: "MCP: one plug for every tool"
description: "The protocol connecting models to programs is just lines of JSON. A complete server and client, using the 2026 version that dropped the handshake."
slug: "agente-mcp"
date: 2026-12-24T08:25:00+01:00
lastmod: 2026-12-24T08:25:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "MCP"
    - "Python"
keywords:
    - "Model Context Protocol"
    - "MCP server"
    - "JSON-RPC"
    - "stdio"
image: "cover-en.jpg"
toc: true
links:
  - title: "MCP Specification 2026-07-28"
    description: "What is new in the version used here."
    website: https://modelcontextprotocol.io/specification/2026-07-28/changelog
---

## The problem: one adapter per tool

Say you want to connect your calendar, files, and home automation to an assistant. With three different assistants and three services, that is nine adapters to write.

The **Model Context Protocol** does what USB did: one shared shape in the middle. Anyone writing a server writes it once, and anyone writing an assistant does the same. Three plus three equals six.

## What goes over the wire

Less than you might think. Locally, the server is an ordinary program launched by the assistant. The two talk over standard I/O: one line of JSON in, one line of JSON out.

```mermaid
sequenceDiagram
    participant C as Agent
    participant S as MCP Server
    C->>S: server/discover
    S-->>C: versions and capabilities
    C->>S: tools/list
    S-->>C: name, description, schema
    C->>S: tools/call somma(19, 23)
    S-->>C: "42"
```

The `description` of each tool is the underrated part. The model reads it and uses it to decide whether to call the tool. A vague description leads to wrong calls, like a badly written label on a fuse box.

## The handshake that is gone

If you follow a guide from a year ago, you will see an initial request called `initialize`. Version **2026-07-28** removed it. Every request now carries the protocol version and the caller's identity inside `_meta`.

The reason is practical: with no session state to remember, a server can be moved, duplicated, or restarted between requests. In exchange, each message is a bit longer.

## Lab

Server and client in the same file, with no libraries. Save this as `mcp_mini.py`:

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

Run it with `python3 mcp_mini.py`:

```text
server:    ['2026-07-28']
strumento: somma - Somma due numeri
risultato: 42
errore:    {'code': -32601, 'message': 'metodo sconosciuto'}
```

Plenty is missing here, such as handling multiple versions. For a server you actually plan to use, stick to one of the official libraries. Still, this is the shape of it, and with this in mind you can read an MCP server's logs by eye.

One classic trap: an extra `print` left in for debugging. Standard output is the protocol channel, and any non-JSON line breaks it. Messages meant for you belong on standard error.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Is an MCP server safe?</summary>
<p>It is a program running with your permissions, so treat it like any program downloaded from the internet. On top of that, its descriptions end up right in front of the model. Only install servers whose origin you know, and only a few at a time.</p>
</details>
{{< /rawhtml >}}

## Conclusion

MCP does not make anything smarter. It gets two programs to agree on how to ask and how to answer, and that is enough for an ecosystem to grow.

Among the most useful tools is also the most dangerous one: the command line. In the [next chapter]({{< relref "post/agente-gabbia" >}}) we hand it over, inside a cage.

The full map is on the [series page]({{< relref "post/agenti-in-casa-la-serie" >}}).
