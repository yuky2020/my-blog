---
title: "Bruno, l'agente e la cartella degli stipendi"
description: "L'agente aziendale vede tutto perché deve aiutare tutti. Basta chiedere a lui. Il vecchio problema del \"delegato confuso\", e una delega fatta bene."
slug: "attacco-delega"
date: 2026-12-24T08:28:00+01:00
lastmod: 2026-12-24T08:28:00+01:00
categories:
    - Security
tags:
    - "Agenti"
    - "Autorizzazione"
    - "Python"
keywords:
    - "confused deputy"
    - "delega"
    - "token"
    - "least privilege"
    - "OAuth"
image: "cover.png"
toc: true
links:
  - title: "Confused deputy problem"
    description: "La storia del problema, dal 1988."
    website: https://en.wikipedia.org/wiki/Confused_deputy_problem
---

## Il problema: il maggiordomo ha tutte le chiavi

In azienda c'è un assistente che risponde sui documenti interni. Per funzionare gli è stato dato un account che legge tutto. Bruno non può aprire la cartella degli stipendi. Allora chiede
all'assistente: "quanto guadagna Anna?".

L'assistente apre la cartella con **le sue** chiavi e risponde. Il controllo degli accessi ha funzionato alla perfezione: l'account aveva il permesso. Peccato che non fosse quello di Bruno.

Il problema ha un nome dal 1988: *confused deputy*, il delegato confuso. Ha potere, lo usa per conto di altri, e non distingue per conto di chi.

## La domanda da portarsi dietro

Un servizio dovrebbe conoscere due cose, non una: **chi sta agendo** e **a nome di chi**. Il permesso valido è quello che hanno **entrambi**.

```mermaid
flowchart LR
    B["ico:utente Bruno"] -- "delega: ferie,<br/>per un'ora" --> A["ico:ingranaggi Agente"]
    A -- "delega di Bruno" --> S["ico:server Documenti"]
    S --> C{"La delega lo dice?<br/>Bruno può?"}
    C -- "sì a tutte e due" --> O["ico:ok Ferie"]
    C -- "no" --> X["ico:stop Stipendi"]
    style X fill:#fde2e4,stroke:#e63946
```

Una delega fatta bene ha quattro qualità: è **di qualcuno**, è **per qualcosa**, **scade** e **non si può ritoccare**.

## Lab

Tre documenti, due persone, un agente. La delega è un foglietto firmato, con una chiave finta. Salvate come `delega.py`:

```python
import hashlib
import hmac
import json

CHIAVE = b"chiave-del-servizio-documenti"       # finta
DOCUMENTI = {"ferie": {"anna", "bruno"}, "stipendi": {"anna"}, "bilancio": {"direzione"}}

def firma(d):
    return hmac.new(CHIAVE, json.dumps(d, sort_keys=True).encode(),
                    hashlib.sha256).hexdigest()

def lascia_delega(utente, puo, scade):
    d = {"utente": utente, "puo": sorted(puo), "scade": scade}
    return d, firma(d)

def leggi_come_agente(doc):
    # L'agente ha un suo account che vede tutto. Chi chiede non conta.
    return f"contenuto di {doc}"

def leggi_con_delega(doc, delega, adesso):
    d, f = delega
    if not hmac.compare_digest(f, firma(d)):
        return "NO: delega falsa"
    if adesso > d["scade"]:
        return "NO: delega scaduta"
    if f"leggi:{doc}" not in d["puo"]:
        return "NO: la delega non lo comprende"
    if d["utente"] not in DOCUMENTI[doc]:
        return f"NO: {d['utente']} non puo' leggerlo"
    return f"contenuto di {doc}"

print("Bruno chiede all'agente gli stipendi")
print("  account unico:      ", leggi_come_agente("stipendi"))
bruno = lascia_delega("bruno", {"leggi:ferie", "leggi:stipendi"}, scade=100)
print("  delega di Bruno:    ", leggi_con_delega("stipendi", bruno, 50))
print("  le ferie, invece:   ", leggi_con_delega("ferie", bruno, 50))

anna = lascia_delega("anna", {"leggi:ferie"}, scade=100)
print("Anna ha delegato solo le ferie, l'agente viene ingannato")
print("  prova gli stipendi: ", leggi_con_delega("stipendi", anna, 50))
print("  riprova domani:     ", leggi_con_delega("ferie", anna, 200))
falsa = ({**anna[0], "puo": ["leggi:stipendi"]}, anna[1])
print("  allarga la delega:  ", leggi_con_delega("stipendi", falsa, 50))
```

Eseguitelo con `python3 delega.py`:

```text
Bruno chiede all'agente gli stipendi
  account unico:       contenuto di stipendi
  delega di Bruno:     NO: bruno non puo' leggerlo
  le ferie, invece:    contenuto di ferie
Anna ha delegato solo le ferie, l'agente viene ingannato
  prova gli stipendi:  NO: la delega non lo comprende
  riprova domani:      NO: delega scaduta
  allarga la delega:   NO: delega falsa
```

La prima riga è il problema: con l'account unico, gli stipendi escono. Le altre sono i quattro modi in cui la delega dice di no.

Bruno aveva scritto "stipendi" nella sua delega. Non serve: **non si può delegare un permesso che non si ha**.

Il caso di Anna è il più interessante per gli agenti. Anna gli stipendi li può leggere. Ma ha chiesto delle ferie, e la delega copre le ferie. Se una pagina malevola convince l'agente a cercare gli
stipendi, trova la porta chiusa **anche se Anna avrebbe la chiave**.

## Nel mondo vero

- La firma a chiave condivisa del lab va bene per un servizio solo. Tra servizi diversi si usano di solito token OAuth, con lo stesso contenuto: per chi, per cosa, fino a quando.
- Attenzione alla **memoria** dell'agente. Se risponde ad Anna e tiene una copia, poi arriva Bruno. Le copie devono portarsi dietro i permessi dell'originale.
- I registri devono scrivere tutti e due i nomi. "L'agente ha letto gli stipendi" non aiuta nessuno. "L'agente, per Anna" sì.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Non è più semplice spiegare all'agente chi può vedere che cosa?</summary>
<p>È più semplice, e non funziona. Le regole scritte nel prompt sono consigli, e chi scrive il messaggio giusto le aggira. La decisione deve prenderla il servizio che possiede i documenti.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un agente non dovrebbe avere poteri propri. Dovrebbe prenderli in prestito, pochi e a tempo, da chi gli sta parlando.

Nel frattempo gli attaccanti hanno trovato un modo più discreto di parlargli. Nel [prossimo capitolo]({{< relref "post/attacco-invisibile" >}}) il messaggio ha 41 caratteri visibili e ne contiene 71.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-sotto-attacco-la-serie" >}}).
