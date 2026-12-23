---
title: "Chiedere al router solo il nome della stampante"
description: "Per risolvere stampante.lan bisogna interrogare il router di casa. Ogni domanda in più è una fuga di informazioni: come recintarla."
slug: "opensase-nomi-locali"
date: 2026-12-23T20:08:00+01:00
lastmod: 2026-12-23T20:08:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - DNS
    - Privacy
    - Python
keywords:
    - "DNS leak"
    - "split DNS"
    - "systemd-resolved"
    - "NRPT"
image: "cover.png"
toc: true
links:
  - title: "ADR-0058 di OpenSASE"
    description: "I nomi locali durante la connessione."
    website: https://yuky2020.github.io/opensase/adr/0058-local-names-while-connected/
---

## Il problema: funziona solo il numero

Nel [capitolo precedente]({{< relref "post/opensase-stampante-tunnel" >}}) la stampante è tornata
raggiungibile. Però solo come `192.168.1.50`. Scrivendo `stampante.lan`, niente.

Il motivo è nel DNS. Con il tunnel attivo, ogni nome viene chiesto all'azienda, e l'azienda non ha idea di
come si chiami la vostra stampante. Lo sa solo il router di casa.

Il difetto è emerso provando su Windows, e per un po' la guida ha detto onestamente: "usate l'indirizzo".

## Chiedere al router è una fuga

La soluzione ovvia è chiedere anche al router. Ma ogni domanda DNS **racconta qualcosa**. Se il router
dell'albergo riceve `cartelle-cliniche.corp.example`, sa per chi lavorate e che cosa state aprendo.

Quella che in un altro contesto sarebbe una fuga di dati, qui è la funzione richiesta. Quindi il lavoro non è
permetterla, è **recintarla**: solo certi nomi, solo verso quel router, solo dal programma giusto.

## Primo recinto: quali nomi

Escono solo i nomi che finiscono con un suffisso in elenco. In partenza sono quattro, tutti tipici delle reti
domestiche: `lan`, `home`, `home.arpa`, `localdomain`.

L'amministratore ne può aggiungere, ma non a caso:

- un **suffisso pubblico** come `com` è rifiutato, altrimenti mezza Internet passerebbe dal router;
- un nome che **contiene o è contenuto** in un dominio aziendale è rifiutato, così i nomi interni restano nel
  tunnel anche in caso di errore.

## Secondo recinto: chi può chiedere

Aprire la porta 53 verso il router sembra bastare. Ma una porta aperta è aperta **per tutti i programmi**.
Un'app qualunque potrebbe chiedere al router qualunque nome, scavalcando i filtri dell'azienda.

```mermaid
flowchart LR
    A["ico:browser App"] --> R["ico:ingranaggi Servizio DNS<br/>del sistema"]
    R -- "stampante.lan" --> L["ico:router Router di casa"]
    R -- "tutto il resto" --> T["ico:lucchetto Tunnel"]
    X["ico:bug Altro programma"] -- "porta 53" --x L
    style R fill:#fde2e4,stroke:#e63946
```

Quindi il permesso non è per la porta, ma per **chi la usa**. Su Windows solo il servizio DNS del sistema,
riconosciuto dalla sua identità. Su Linux solo l'utente di `systemd-resolved`. Le app chiedono al sistema, e il
sistema decide a chi inoltrare.

## Ogni sistema a modo suo

- **Windows** ha una tabella che associa suffissi e server, e vince la voce più specifica.
- **Linux**, con `systemd-resolved`, permette di assegnare domini a ogni scheda di rete. Senza, la funzione non
  c'è e il Client lo scrive una volta nel registro.
- **Android** dà al tunnel una sola configurazione DNS per tutti i nomi. Lì i nomi locali **non sono
  supportati**, e la guida lo dice.

Mi sembra importante che il terzo punto sia scritto. Una funzione che "di solito va" senza dire dove no
costa ore a chi la prova.

## Che cosa non copre

- **Un router bugiardo.** Può rispondere a `nas.lan` con l'indirizzo che vuole. Il danno è limitato: se
  l'indirizzo non è nella rete locale, il traffico torna nel tunnel e sotto le regole.
- **La riservatezza dei nomi locali.** Chi gestisce la rete li vede. Per questo l'elenco è corto.
- **I nomi `.local`.** Usano un altro meccanismo, che annuncia i dispositivi a tutta la rete. È spento in
  partenza e si accende a parte.

## Lab

Le due decisioni: quali suffissi accettare e chi interrogare. Salvate come `nomi.py`:

```python
LOCALI = ["lan", "home", "home.arpa", "localdomain"]
AZIENDALI = ["corp.example", "ufficio.lan"]
PUBBLICI = {"com", "it", "org", "co.uk"}  # estratto della lista dei suffissi


def sotto(nome, suffisso):
    """Confronta etichette intere, non lettere."""
    return nome == suffisso or nome.endswith("." + suffisso)


def controlla(suffisso):
    if suffisso in PUBBLICI:
        return "rifiutato: è un suffisso pubblico"
    for a in AZIENDALI:
        if sotto(suffisso, a) or sotto(a, suffisso):
            return f"rifiutato: si sovrappone a {a}"
    return "accettato"


def risolutore(nome, locali):
    nome = nome.lower().rstrip(".")
    return "router" if any(sotto(nome, s) for s in locali) else "tunnel"


print("suffissi scelti dall'amministratore:")
for s in ("fritz.box", "com", "lan"):
    print(f"  {s:10} {controlla(s)}")

print("chi risponde:")
for n in ("NAS.lan.", "stampante.home", "www.example.com", "banca-lan", "atlan"):
    print(f"  {n:16} {risolutore(n, LOCALI)}")
```

Eseguitelo con `python3 nomi.py`:

```text
suffissi scelti dall'amministratore:
  fritz.box  accettato
  com        rifiutato: è un suffisso pubblico
  lan        rifiutato: si sovrappone a ufficio.lan
chi risponde:
  NAS.lan.         router
  stampante.home   router
  www.example.com  tunnel
  banca-lan        tunnel
  atlan            tunnel
```

Due nomi meritano attenzione. `banca-lan` e `atlan` finiscono con le lettere "lan", ma non con il suffisso
`.lan`. Confrontare le lettere invece delle etichette li manderebbe al router.

Nel nostro esempio anche `lan` è rifiutato, perché l'azienda usa `ufficio.lan`. È scomodo, ma l'alternativa
sarebbe chiedere al router di un bar dove si trova un server interno.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Non si può chiedere all'azienda e, se non conosce il nome, al router?</summary>
<p>È il comportamento che sembra più comodo, ed è il peggiore. Ogni errore di battitura e ogni nome interno
momentaneamente irraggiungibile finirebbe al router. E basterebbe disturbare il DNS aziendale per ricevere
tutte le domande. La scelta del destinatario deve dipendere dal nome, non dall'esito.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Quando una funzione è, per definizione, un'eccezione alla sicurezza, il progetto sta tutto nel bordo: chi, che
cosa, verso dove. E in ciò che resta esplicitamente fuori.

Ora il portatile parla con la stampante. E con un altro portatile? Se siete nella stessa stanza, passare da un
server lontano è uno spreco. Il [prossimo capitolo]({{< relref "post/opensase-collegamento-diretto" >}}) prova a collegarli direttamente.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
