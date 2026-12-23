---
title: "Anna era qui dodici minuti fa"
description: "Un accesso che si rinnova da solo non chiede mai niente. Come chiedere una prova fresca solo per l'app delle paghe, senza stancare tutti gli altri."
slug: "opensase-accedi-di-nuovo"
date: 2026-12-23T20:16:00+01:00
lastmod: 2026-12-23T20:16:00+01:00
categories:
    - Security
tags:
    - OpenSASE
    - Autenticazione
    - Zero Trust
    - Python
keywords:
    - "step-up authentication"
    - "auth_time"
    - "OIDC"
    - "riautenticazione"
image: "cover.png"
toc: true
links:
  - title: "ADR-0048 di OpenSASE"
    description: "Una nuova autenticazione per le app sensibili."
    website: https://yuky2020.github.io/opensase/adr/0048-step-up-auth/
---

## Il problema: un accesso che non finisce mai

Vi iscrivete una volta, con il vostro account aziendale. Da quel momento il certificato si rinnova da solo, ogni
giorno. Comodissimo: non chiede mai niente.

Appunto, non chiede **mai niente**. Dopo sei mesi il sistema sa che quello è il vostro portatile. Non sa se
davanti ci siete voi, un collega o un figlio che cercava un gioco.

Per leggere il wiki va bene così. Per aprire le buste paga, forse no.

## Chiedere solo dove serve

Far rifare l'accesso a tutti ogni mattina è la soluzione pigra. Le persone imparano a digitare la password
senza guardare, che è proprio ciò che serve a chi fa phishing.

L'alternativa è una condizione sulla singola regola: per *questa* app, l'ultimo accesso deve avere meno di
quindici minuti. Per tutto il resto non cambia nulla. In inglese si chiama *step-up authentication*.

## La terza risposta

Una regola di firewall di solito dice sì o no. Qui nessuna delle due è corretta: l'utente ha diritto all'app,
gli manca solo una prova fresca. Serve una terza risposta, **chiedi**.

```mermaid
sequenceDiagram
    participant U as Utente
    participant C as Client
    participant P as Control Plane
    participant I as Provider di identità
    U->>C: apre l'app delle paghe
    C-->>U: accedi di nuovo per aprirla
    U->>I: accesso
    I-->>P: è Anna, adesso
    P-->>C: nuovo documento firmato
    U->>C: riprova
    C-->>U: app aperta
```

## Dove sta scritta l'ora

L'ora dell'ultimo accesso deve essere nota a chi applica le regole, cioè al Client e all'Edge. Chiederla al
Control Plane a ogni connessione sarebbe lento, e si fermerebbe tutto quando non risponde.

L'ora viaggia allora **dentro il documento firmato** del dispositivo. Il Client non può ritoccarla. L'Edge fa lo
stesso confronto per conto suo, quindi un Client modificato non ottiene nulla. E dopo un nuovo accesso si
ricompila un documento solo, quello di quel dispositivo.

## Tre dettagli che contano

- **Il provider deve chiedere davvero.** Molti provider ricordano la sessione e rispondono "è Anna" senza
  mostrare niente. La richiesta specifica quindi che l'accesso va rifatto, e si legge l'ora in cui è avvenuto,
  non l'ora in cui è arrivata la risposta.
- **Deve essere la stessa persona.** Se Bruno accede dal portatile di Anna, l'accesso è valido ma non è quello
  giusto. Il Control Plane confronta con il proprietario del dispositivo.
- **"Mai" è diverso da "tanto tempo fa", ma vale uguale.** Un dispositivo iscritto con una chiave, senza nessun
  accesso personale, non supera la condizione finché qualcuno non entra davvero.

C'è anche un limite inferiore: meno di cinque minuti non si può impostare. Il giro stesso richiede tempo, e una
finestra troppo stretta diventerebbe una porta che non si apre mai.

## Che cosa non copre

- **Le connessioni già aperte.** Il controllo avviene quando inizia un flusso. Una sessione aperta al quinto
  minuto non viene chiusa al sedicesimo.
- **La qualità dell'accesso.** Si sa *quando*, non *come*. Pretendere una chiave fisica anti-phishing non è
  ancora possibile.
- **Chi è seduto lì adesso.** Quindici minuti bastano per andare a prendere un caffè. Il blocco schermo resta
  necessario.

## Lab

Una regola con scadenza e tre persone. Salvate come `riaccesso.py`:

```python
ORA = 1_000_000  # secondi, un orologio qualunque
REGOLA = {"id": "paghe", "app": "paghe.corp", "eta_massima": 900}


def valuta(app, accesso, adesso):
    """accesso: quando l'utente ha dimostrato chi è. None = mai."""
    if app != REGOLA["app"]:
        return "consenti"
    if accesso is None or adesso - accesso > REGOLA["eta_massima"]:
        return "chiedi stepup:" + REGOLA["id"]
    return "consenti"


def riautentica(proprietario, chi_entra, accesso, adesso):
    """Conta solo se a entrare è il proprietario del dispositivo."""
    return adesso if chi_entra == proprietario else accesso


accesso = ORA
print("subito, wiki:       ", valuta("wiki.corp", accesso, ORA + 5))
print("subito, paghe:      ", valuta("paghe.corp", accesso, ORA + 5))
dopo = ORA + 3600
print("dopo un'ora, wiki:  ", valuta("wiki.corp", accesso, dopo))
print("dopo un'ora, paghe: ", valuta("paghe.corp", accesso, dopo))

accesso = riautentica("anna", "bruno", accesso, dopo)
print("entra Bruno, paghe: ", valuta("paghe.corp", accesso, dopo))
accesso = riautentica("anna", "anna", accesso, dopo)
print("entra Anna, paghe:  ", valuta("paghe.corp", accesso, dopo))
print("mai entrata, paghe: ", valuta("paghe.corp", None, dopo))
```

Eseguitelo con `python3 riaccesso.py`:

```text
subito, wiki:        consenti
subito, paghe:       consenti
dopo un'ora, wiki:   consenti
dopo un'ora, paghe:  chiedi stepup:paghe
entra Bruno, paghe:  chiedi stepup:paghe
entra Anna, paghe:   consenti
mai entrata, paghe:  chiedi stepup:paghe
```

Il wiki non chiede mai niente, nemmeno dopo un'ora. L'attrito esiste solo dove qualcuno ha deciso che ne valeva
la pena.

E quando entra Bruno non cambia nulla: ha dimostrato di essere Bruno, e la domanda era un'altra.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché non far scadere semplicemente il certificato del dispositivo?</summary>
<p>Perché rispondono a due domande diverse. Il certificato dice "questo è il portatile di Anna". L'accesso dice
"Anna era qui dodici minuti fa". Unendole, per proteggere un'app si finirebbe per scollegare il portatile da
tutte.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Chiedere spesso non è sicurezza, è abitudine. Chiedere di rado, nel momento in cui conta, fa sì che la domanda
venga letta.

Tutto questo si regge sulla risposta del provider: "è Anna". Il [prossimo capitolo]({{< relref "post/opensase-saml-firma" >}}) mostra come una risposta con una firma
perfettamente valida possa raccontare una bugia.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
