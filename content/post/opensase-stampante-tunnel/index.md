---
title: "La stampante a due metri che la VPN non vede"
description: "Il kill switch blocca anche la rete di casa. Lasciarla fuori dal tunnel richiede di sottrarre una rete da un'altra, senza scollegare l'ufficio."
slug: "opensase-stampante-tunnel"
date: 2026-12-23T20:07:00+01:00
lastmod: 2026-12-23T20:07:00+01:00
categories:
    - Networking
tags:
    - OpenSASE
    - VPN
    - Routing
    - Python
keywords:
    - "split tunneling"
    - "rete locale VPN"
    - "CIDR"
    - "kill switch"
image: "cover.png"
toc: true
links:
  - title: "ADR-0054 di OpenSASE"
    description: "Le reti locali fuori dal tunnel."
    website: https://yuky2020.github.io/opensase/adr/0054-local-networks-outside-the-tunnel/
---

## Il problema: la stampante è sparita

Vi collegate alla rete aziendale da casa. Il traffico è protetto, le app interne funzionano. Mandate un
documento in stampa e non succede niente. La stampante è a due metri.

È una conseguenza diretta del [kill switch]({{< relref "post/opensase-kill-switch" >}}). Se il tunnel è
attivo, niente deve uscire da un'altra parte. E la stampante, per il computer, è "un'altra parte".

L'unica soluzione era spegnere il kill switch, cioè rinunciare a tutta la protezione per un foglio di carta.

## La soluzione facile, e perché rompe altro

Viene naturale dire: lasciamo fuori dal tunnel gli indirizzi privati. Quelli che iniziano per `10.`, per
`192.168.` e i loro parenti sono riservati alle reti locali.

Ma "privato" non vuol dire "vicino". Anche le reti aziendali usano gli stessi indirizzi. Se una sede vive in
`10.30.0.0/24`, la regola la porterebbe fuori dal tunnel, dove non risponde nessuno. Avremmo riparato la
stampante e rotto il server.

## Sottrarre una rete da un'altra

Serve una differenza: **le reti private, meno quelle dell'azienda**. L'insieme risultante sta fuori, tutto il
resto dentro.

```mermaid
flowchart LR
    P["ico:portatile Portatile"] --> D{"Privata e<br/>non aziendale?"}
    D -- "sì" --> S["ico:documento Stampante<br/>192.168.1.50"]
    D -- "no" --> T["ico:lucchetto Tunnel"]
    T --> A["ico:server Sede<br/>10.30.0.7"]
    T --> I(("Internet"))
    style T fill:#fde2e4,stroke:#e63946
```

Con gli intervalli sarebbe un attimo. Le tabelle di instradamento però non parlano di intervalli, ma di
**prefissi**: blocchi grandi una potenza di due. Togliere un blocco piccolo da uno grande vuol dire coprire
ciò che resta con altri blocchi.

L'algoritmo è come tagliare una torta per isolare una fetta. Si divide a metà. La metà senza la fetta si
tiene intera, l'altra si divide di nuovo. Togliere un `/24` da un `/8` richiede 16 tagli, quindi 16 prefissi.

Tutti i Client usano lo stesso codice per questo calcolo. Due implementazioni che sbagliano in modo diverso su
un confine sarebbero un incubo da diagnosticare.

## I casi che fanno male

- **La vostra rete è uguale a quella dell'azienda.** Casa vostra usa `10.30.0.0/24`, proprio come la sede. Vince
  la rete a cui siete collegati fisicamente: raggiungete casa vostra, non la sede.
- **Android vuole il contrario.** Fino ad Android 12 non si può dire "tutto tranne". Bisogna elencare ciò che
  *entra* nel tunnel, quindi si calcola il complemento.
- **Le regole cambiano mentre siete collegati.** Togliere le vecchie e mettere le nuove lascerebbe un istante
  scoperto. Durante il cambio, una seconda copia del blocco resta attiva.
- **La porta 53 resta chiusa.** Anche verso la rete locale. Altrimenti il router di casa vedrebbe i nomi di
  tutti i siti che visitate.

## Che cosa non copre

- **Il traffico locale non è controllato.** Non passa dall'Edge, quindi niente filtri e niente registro. Una
  rete d'albergo è una "rete locale" anche lei. Chi non lo accetta può imporre il tunnel completo con
  `enforceFullTunnel`.
- **I nomi.** `stampante.lan` non funziona ancora, solo l'indirizzo. È un problema a parte.

## Lab

La differenza tra reti con la libreria standard di Python. Salvate come `reti.py`:

```python
from ipaddress import collapse_addresses, ip_address, ip_network


def sottrai(base, togli):
    """Le reti di base, senza gli indirizzi di togli."""
    reti = [ip_network(b) for b in base]
    for t in map(ip_network, togli):
        nuove = []
        for r in reti:
            if t.supernet_of(r):
                continue  # tutta dentro: sparisce
            if r.supernet_of(t):
                nuove += r.address_exclude(t)  # si spezza attorno al buco
            else:
                nuove.append(r)
        reti = nuove
    return sorted(collapse_addresses(reti))


LOCALI = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]
AZIENDA = ["10.30.0.0/24"]  # una sede, raggiungibile solo dal tunnel

fuori = sottrai(LOCALI, AZIENDA)
print(len(fuori), "reti fuori dal tunnel. Quelle attorno al buco:")
for r in fuori:
    if r.prefixlen > 21:
        print("  ", r)


def strada(ip):
    dentro = any(ip_address(ip) in r for r in fuori)
    return "rete locale" if dentro else "tunnel"


for ip, cosa in [("192.168.1.50", "stampante"), ("10.30.0.7", "server in sede"),
                 ("10.30.1.7", "NAS di casa"), ("192.0.2.10", "Internet")]:
    print(f"{ip:14} {cosa:15} -> {strada(ip)}")

android = sottrai(["0.0.0.0/0"], [str(r) for r in fuori])
print("rotte da dare ad Android:", len(android))
```

Eseguitelo con `python3 reti.py`:

```text
18 reti fuori dal tunnel. Quelle attorno al buco:
   10.30.1.0/24
   10.30.2.0/23
   10.30.4.0/22
192.168.1.50   stampante       -> rete locale
10.30.0.7      server in sede  -> tunnel
10.30.1.7      NAS di casa     -> rete locale
192.0.2.10     Internet        -> tunnel
rotte da dare ad Android: 32
```

Guardate i due indirizzi che iniziano per `10.30`. Il primo è della sede e va nel tunnel, il secondo è di casa
e resta fuori. Cambia un solo numero.

Le ultime 32 rotte dicono la stessa cosa dal punto di vista di Android: tutto Internet, meno la vostra
cucina, più l'ufficio.

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> Perché non lasciare che sia l'utente a scegliere?</summary>
<p>Perché l'utente è anche la persona che un malintenzionato proverebbe a convincere: "per vedere il video
disattiva la protezione". Qui la lista la decide l'amministratore, arriva firmata, e il portale avvisa se
qualcuno ci mette una rete pubblica.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Una protezione che impedisce di lavorare viene spenta. Permettere la stampante, con un confine calcolato bene,
protegge più di un divieto assoluto che tutti aggirano.

La stampante ora risponde al suo indirizzo. Ma nessuno ricorda `192.168.1.50`. Nel [prossimo capitolo]({{< relref "post/opensase-nomi-locali" >}}) proviamo a farla
rispondere al suo nome, senza raccontare al router tutto il resto.

La mappa completa è nella
[pagina della serie]({{< relref "post/opensase-la-serie" >}}).
