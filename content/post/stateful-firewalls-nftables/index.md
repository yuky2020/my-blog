---
title: "Firewall stateful con nftables"
description: "Da iptables a nftables: come conntrack segue lo stato delle connessioni, e come scrivere un firewall che implementa i confini di fiducia del threat model senza regole di ritorno."
slug: "stateful-firewalls-nftables"
date: 2026-08-18T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Linux
    - Hardening
keywords:
    - nftables
    - conntrack
    - firewall stateful
    - iptables nftables
image: "cover.png"
toc: true
math: false
links:
  - title: "nftables wiki"
    description: La documentazione ufficiale del progetto nftables.
    website: https://wiki.nftables.org/
  - title: "netfilter conntrack"
    description: Il sistema di connection tracking del kernel Linux.
    website: https://conntrack-tools.netfilter.org/
---

## Perché conta

Il [threat model]({{< relref "post/threat-modeling-networks" >}}) ha prodotto regole come "dalla
DMZ nessuna connessione verso la LAN" (T5) e "la rete ospiti non raggiunge la LAN" (T1). Un
firewall è lo strumento che le mette in pratica. Ma un firewall scritto male è peggio di nessun
firewall: dà un falso senso di sicurezza. La differenza tra un firewall fragile e uno solido sta
in una parola: **stato**.

Su Linux lo strumento moderno è **nftables**, che dal 2014 sostituisce iptables. Qui vediamo
perché lo stato cambia tutto e come scrivere un ruleset leggibile.

## Stateless contro stateful

Un firewall **stateless** giudica ogni pacchetto da solo, senza memoria. Per permettere al PC
della LAN di navigare, deve consentire sia i pacchetti in uscita verso la porta 443, sia quelli
in ingresso dalla porta 443. Ma "permettere l'ingresso dalla 443" apre la porta a chiunque abbia
quella porta di origine: un attaccante la usa per entrare.

Un firewall **stateful** ricorda le connessioni aperte. Permette l'uscita, e lascia entrare
**solo** le risposte che appartengono a una connessione che l'host ha iniziato. Non serve nessuna
regola di ritorno. Su Linux questa memoria è **conntrack**, e ogni connessione attraversa stati
precisi:

```mermaid
stateDiagram-v2
    [*] --> NEW: primo pacchetto (SYN)
    NEW --> ESTABLISHED: risposta vista (SYN-ACK)
    ESTABLISHED --> ESTABLISHED: traffico nei due sensi
    ESTABLISHED --> [*]: chiusura / timeout
    NEW --> INVALID: pacchetto che non ha senso
    note right of ESTABLISHED
        RELATED: connessione nuova ma legata
        a una esistente (es. dati FTP, errori ICMP)
    end note
```

La regola d'oro di ogni firewall stateful sta in una riga: **accetta ciò che è `established` o
`related`, scarta ciò che è `invalid`, e giudica con attenzione solo i pacchetti `new`**.

## Un ruleset nftables commentato

Questo è il firewall di un host o di un gateway. nftables usa un unico file, con una sintassi più
leggibile di iptables.

```nftables {hl_lines=[6,8,9,14]}
#!/usr/sbin/nft -f
flush ruleset

table inet filter {
    chain input {
        type filter hook input priority 0; policy drop;   # default: scarta tutto

        ct state established,related accept                 # le risposte alle connessioni aperte
        ct state invalid drop                               # pacchetti incoerenti: via subito
        iif lo accept                                       # il traffico di loopback è sempre ok

        ip protocol icmp icmp type echo-request limit rate 5/second accept
        icmpv6 type { nd-neighbor-solicit, nd-neighbor-advert, nd-router-advert, packet-too-big } accept   # senza, IPv6 si ferma
        tcp dport 22 ct state new accept                    # SSH: solo pacchetti nuovi
    }

    chain forward {
        type filter hook forward priority 0; policy drop;
        ct state established,related accept
        ct state invalid drop
        # DMZ (10.0.1.0/24) non deve raggiungere la LAN (10.0.10.0/24) -> minaccia T5
        ip saddr 10.0.1.0/24 ip daddr 10.0.10.0/24 drop
        # la LAN può aprire connessioni verso l'esterno e verso la DMZ
        ip saddr 10.0.10.0/24 ct state new accept
    }

    chain output {
        type filter hook output priority 0; policy accept;
    }
}
```

Le righe che contano:

- `policy drop` (riga 6 e la gemella nella catena forward): il default è **negare**. Tutto ciò che
  non è esplicitamente permesso viene scartato. È l'opposto di "apri e poi chiudi i buchi".
- `ct state established,related accept` (riga 8): è la riga che rende il firewall stateful.
  Le risposte passano senza regole di ritorno.
- `ct state invalid drop` (riga 9): scarta pacchetti che non appartengono a nessuna connessione
  valida, come certi scan.
- `tcp dport 22 ct state new accept` (riga 14): SSH è permesso solo come **nuova** connessione.
  Nota che non serve nessuna regola per far tornare le risposte: le gestisce già la riga 8.

Si carica e si ispeziona così:

```bash
nft -f firewall.nft        # carica il ruleset
nft list ruleset           # lo mostra
conntrack -L               # elenca le connessioni tracciate in tempo reale
```

## L'attacco che lo stato ferma

Un classico scan `nmap -sA` (ACK scan) invia pacchetti ACK senza una connessione sottostante, per
capire quali porte sono filtrate. Su un firewall stateless mal scritto, che accetta gli ACK
"perché sembrano risposte", lo scan mappa la rete. Su quello sopra, un ACK isolato non
trova una connessione `established` e la policy `drop` lo scarta. C'è un'eccezione: di default Linux
(`net.netfilter.nf_conntrack_tcp_loose=1`) considera quell'ACK `new`, non `invalid`, per poter
riprendere connessioni già in corso. Sulla porta 22, dove `new` è ammesso, il pacchetto quindi passa e
lo scan riceve un RST. Con `sysctl -w net.netfilter.nf_conntrack_tcp_loose=0` diventa `invalid` e
viene scartato anche lì.

```bash
# dal nodo attacker, contro il gateway: lo scan non deve rivelare nulla
nmap -sA 10.0.0.1
```

## nftables contro iptables

| | iptables | nftables |
|---|---|---|
| Tabelle | separate per IPv4/IPv6 (`iptables`/`ip6tables`) | una sola (`inet`) per entrambi |
| Sintassi | una regola per riga, verbosa | insiemi, mappe, sintassi compatta |
| Più condizioni | più regole | un'unica regola con `set` e `map` |
| Stato del progetto | in manutenzione | successore ufficiale |

Non c'è motivo di scrivere nuovi firewall in iptables nel 2026. Chi ha ruleset iptables esistenti
può convertirli con `iptables-translate`.

## Lab

Nel lab containerlab, sul nodo `gateway`:

1. Caricate il ruleset con `nft -f firewall.nft` e verificate `nft list ruleset`.
2. Da `victim`, aprite una connessione in uscita (`curl` verso un servizio sul gateway) e guardate
   `conntrack -L` sul gateway: la connessione appare come `ESTABLISHED`.
3. Da `attacker`, provate `nmap -sA 10.0.0.1` e poi `nmap -sS 10.0.0.1`.
4. Ripetete `-sA` con `nf_conntrack_tcp_loose=0` e osservate quali pacchetti incrementano il contatore `invalid` (`nft list ruleset` mostra i
   contatori se aggiungete `counter` alle regole).

{{< rawhtml >}}
<details>
<summary><strong>Domanda:</strong> perché la catena output ha policy accept e non drop?</summary>
<p>È una scelta, non un obbligo. Per un host singolo, filtrare anche l'output è più sicuro (limita
cosa un processo compromesso può contattare), ma rende il ruleset molto più lungo e rischia di
rompere servizi legittimi. Per un firewall didattico si parte con output in accept e si filtra solo
input e forward. In un ambiente ad alta sicurezza si mette anche output in <code>policy drop</code>
e si elencano le destinazioni permesse: è lo stesso principio Zero Trust del
<a href="/p/zero-trust-architecture/">post dedicato</a>, applicato al traffico in uscita.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Un firewall solido si regge su tre scelte: default `drop`, stato con conntrack, e regole che
dicono _solo_ cosa è nuovo e permesso. Lo stato elimina intere categorie di errori — le regole di
ritorno — e con esse intere categorie di attacchi.

Il firewall blocca ciò che riconosce come vietato. Ma cosa succede quando il traffico è permesso e
contiene comunque un attacco? Serve qualcosa che guardi _dentro_ i pacchetti. È il compito di un
IDS/IPS.

**Prossimo nella serie:** [05 · IDS/IPS con Suricata]({{< relref "post/ids-ips-suricata" >}}) ·
[Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
