---
title: "L'agente che si è dimenticato la regola"
description: "Dopo un'ora di lavoro un agente comincia a ignorare la prima istruzione. Non è disobbedienza: quella riga non c'è più."
slug: "agente-memoria"
date: 2026-12-24T08:15:00+01:00
lastmod: 2026-12-24T08:15:00+01:00
categories:
    - AI
tags:
    - "Agenti"
    - "LLM"
    - "Python"
keywords:
    - "finestra di contesto"
    - "compaction"
    - "memoria agenti"
    - "context engineering"
image: "cover.png"
toc: true
links:
  - title: "Building effective agents"
    description: "Disegni semplici per agenti che durano."
    website: https://www.anthropic.com/engineering/building-effective-agents
---

## Il problema: venti passi dopo

"Metti in ordine il disco, ma non cancellare mai la cartella foto". L'agente parte bene. Venti passi dopo la
cartella foto non c'è più, e lui è sinceramente soddisfatto.

Un modello non ha memoria propria. Sa solo quello che trova nel testo di questo giro, e quel testo ha una
lunghezza massima: la **finestra di contesto**. Ogni file letto, ogni errore, ogni risposta la riempie. Quando
trabocca, qualcosa va tolto.

## Che cosa si toglie

La scelta più naturale è buttare i messaggi più vecchi. È anche la peggiore, perché in cima alla conversazione
ci sono di solito le cose importanti: la richiesta e i divieti.

```mermaid
flowchart TB
    S["ico:documento Conversazione troppo lunga"] --> A["Taglio cieco"]
    S --> B["Riassunto"]
    A --> A1["ico:bug La regola è sparita"]
    B --> B1["ico:regole Regole: intatte"]
    B --> B2["Mezzo: riassunto"]
    B --> B3["Ultimi passi: intatti"]
    style A1 fill:#fde2e4,stroke:#e63946
```

L'alternativa è trattare tre parti in tre modi:

- **le regole** restano parola per parola;
- **il mezzo** diventa un riassunto: conta che cosa è stato fatto, non come;
- **gli ultimi passi** restano interi, perché il lavoro è ancora lì.

## Lab

Venti passi, una finestra da sessanta parole e una regola in cima. Salvate come `memoria.py`:

```python
FINESTRA = 60          # quante parole entrano nel "contesto"

STORIA = ["REGOLA: non cancellare mai la cartella foto"] + [
    f"passo {n}: ho controllato il file numero {n} e non c'era niente di strano"
    for n in range(1, 21)]

def parole(righe):
    return sum(len(r.split()) for r in righe)

def taglia(storia):
    """Butta i messaggi piu' vecchi finche' ci sta."""
    s = list(storia)
    while parole(s) > FINESTRA:
        s.pop(0)
    return s

def riassumi(storia):
    """Tiene le regole, riassume il mezzo, lascia intatti gli ultimi."""
    regole = [r for r in storia if r.startswith("REGOLA")]
    resto = [r for r in storia if not r.startswith("REGOLA")]
    ultimi = resto[-3:]
    vecchi = resto[:-3]
    return regole + [f"RIASSUNTO: {len(vecchi)} file controllati, tutti a posto"] + ultimi

for nome, s in [("intera", STORIA), ("tagliata", taglia(STORIA)),
                ("riassunta", riassumi(STORIA))]:
    regola = any("non cancellare" in r for r in s)
    print(f"{nome:10} {parole(s):4} parole  ci sta: {parole(s) <= FINESTRA!s:5}  "
          f"ricorda la regola: {regola}")
print()
print("\n".join(riassumi(STORIA)))
```

Eseguitelo con `python3 memoria.py`:

```text
intera      287 parole  ci sta: False  ricorda la regola: True
tagliata     56 parole  ci sta: True   ricorda la regola: False
riassunta    56 parole  ci sta: True   ricorda la regola: True

REGOLA: non cancellare mai la cartella foto
RIASSUNTO: 17 file controllati, tutti a posto
passo 18: ho controllato il file numero 18 e non c'era niente di strano
passo 19: ho controllato il file numero 19 e non c'era niente di strano
passo 20: ho controllato il file numero 20 e non c'era niente di strano
```

Le due versioni ridotte occupano **le stesse 56 parole**. Una ricorda il divieto, l'altra no. Lo spazio non era il
problema: lo era la scelta.

Nel lab le regole si riconoscono perché cominciano con `REGOLA`. È un trucco, ma il principio vale anche fuori:
un'istruzione permanente va tenuta in un posto suo, non dispersa nella chat.

## Che cosa si perde comunque

- **I dettagli del mezzo.** Se al passo 7 c'era un numero di versione utile, il riassunto può averlo perso. Le
  cose da ricordare vanno scritte in un file, e il file si può rileggere.
- **Gli sbagli già fatti.** Un riassunto troppo ottimista cancella i tentativi falliti, e l'agente li ripete.
- **La fiducia nel riassunto.** Se lo scrive un modello, può contenere errori. Da lì in poi sono "fatti".

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Con finestre enormi il problema non sparisce?</summary>
<p>Si sposta. Una finestra più grande costa memoria e tempo a ogni giro. E un'informazione sola in mezzo a centomila
parole può sfuggire anche quando tecnicamente c'è. Tenere il testo corto resta una buona abitudine.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Se una regola non deve essere dimenticata, non può stare soltanto in una conversazione. Ancora meglio se non è una
regola ma un limite del programma: un agente senza il permesso di cancellare le foto può anche dimenticarsi del
divieto.

Tra le cose da ricordare ci sono i vostri documenti, che nella finestra non entreranno mai tutti. Nel [prossimo capitolo]({{< relref "post/agente-cercare-appunti" >}}) l'agente
impara a cercarli.

La mappa completa è nella
[pagina della serie]({{< relref "post/agenti-in-casa-la-serie" >}}).
