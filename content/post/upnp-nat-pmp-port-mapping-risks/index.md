---
title: "UPnP e NAT-PMP: porte aperte dalla LAN senza chiedere a nessuno"
description: "Come UPnP IGD, NAT-PMP e PCP creano port mapping sul router in automatico, come un host compromesso li abusa per esporre servizi o fare pivoting, e come si disattivano o si limitano con miniupnpd e nftables, con lab e soluzione."
slug: "upnp-nat-pmp-port-mapping-risks"
date: 2026-12-21T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - Attacks
    - Hardening
    - Linux
keywords:
    - UPnP
    - NAT-PMP
    - PCP
    - port mapping
    - SSDP
    - miniupnpd
    - CallStranger
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 6886 — NAT Port Mapping Protocol (NAT-PMP)"
    description: Il protocollo di Apple per chiedere al gateway un port mapping, su UDP 5351.
    website: https://www.rfc-editor.org/rfc/rfc6886
  - title: "RFC 6887 — Port Control Protocol (PCP)"
    description: Il successore di NAT-PMP, con autenticazione opzionale e supporto a firewall e IPv6.
    website: https://www.rfc-editor.org/rfc/rfc6887
  - title: "RFC 6970 — UPnP IGD–PCP Interworking Function"
    description: Come UPnP Internet Gateway Device si mappa su PCP, utile per capirne il modello.
    website: https://www.rfc-editor.org/rfc/rfc6970
  - title: "NVD — CVE-2020-12695 (CallStranger)"
    description: Vulnerabilità di UPnP SUBSCRIBE che permette SSRF, bypass dei controlli ed esfiltrazione.
    website: https://nvd.nist.gov/vuln/detail/CVE-2020-12695
---

## Perché conta

Il NAT è spesso scambiato per un firewall: «dietro al NAT nessuno entra». È vero solo finché nessuno dentro chiede di aprire una porta. **UPnP IGD**, **NAT-PMP** (RFC 6886) e **PCP** (RFC 6887) esistono proprio per questo: permettono a un qualsiasi host della LAN di dire al router «inoltra la porta WAN 2222 verso di me». Nessuna autenticazione, nessuna conferma dell'utente. Un malware sul PC, una telecamera o una console di gioco possono quindi **bucare il perimetro dall'interno**, e il firewall di bordo non vede nulla di anomalo: la regola l'ha creata il router stesso.

È l'opposto del principio di [default-deny in uscita e in ingresso]({{< relref "post/firewall-nftables" >}}): la policy di rete viene delegata ai dispositivi meno affidabili. Serve anche a capire perché la [segmentazione]({{< relref "post/network-microsegmentation" >}}) non può dipendere da quello che il gateway concede «per comodità».

## Come funziona

UPnP IGD usa tre ingredienti: **SSDP** per la scoperta (multicast `239.255.255.250`, UDP 1900), una descrizione XML del dispositivo via HTTP e azioni **SOAP** come `AddPortMapping`. NAT-PMP e PCP sono più semplici: un pacchetto UDP a 5351 verso il default gateway.

```mermaid
sequenceDiagram
    participant H as Host LAN (compromesso)
    participant R as Router (miniupnpd)
    participant I as Internet
    H->>R: M-SEARCH (SSDP, UDP 1900)
    R->>H: 200 OK, LOCATION: descrizione XML
    H->>R: SOAP AddPortMapping (WAN 2222 -> 192.168.1.50:22)
    R->>R: DNAT + regola FORWARD
    R->>H: risposta OK
    I->>R: TCP verso WAN:2222
    R->>H: inoltro verso 192.168.1.50:22
```

Ogni mapping ha una **lease** (durata): se il client non rinnova, la regola scade. Molti dispositivi chiedono lease infinite (`0`), e le regole sopravvivono finché il router non riavvia. Il rischio complessivo cresce in fretta con il numero di dispositivi: se ognuno dei $n$ host ha probabilità $p$ di essere compromesso o mal configurato, la probabilità che *almeno uno* apra una porta è

$$P = 1 - (1-p)^n$$

Con $p = 2\%$ e $n = 40$ dispositivi (una casa con IoT) si ottiene $P \approx 55\%$: non è un evento raro, è la norma.

## L'attacco

Con `miniupnpc` si fa tutto da un host qualsiasi. Prima si scopre il gateway e si elenca lo stato, poi si crea il mapping:

```bash
# scoperta e mappature esistenti
upnpc -l

# espone SSH di un host interno su Internet, lease infinita
upnpc -a 192.168.1.50 22 2222 TCP 0

# verifica da fuori (altra macchina, IP WAN del router)
nmap -Pn -p 2222 203.0.113.7

# lo stesso via NAT-PMP: richiesta di mapping al gateway
natpmpc -a 2222 22 tcp 3600
```

Con un malware lo scenario tipico è l'apertura di un canale di **C2 o reverse shell inbound** senza che il perimetro la veda come tale; si abbina bene al [pivoting via SSH]({{< relref "post/ssh-tunneling-pivoting" >}}). C'è anche un secondo problema: i **bug dell'implementazione**. *CallStranger* (CVE-2020-12695) sfrutta l'header `CALLBACK` di `SUBSCRIBE` in UPnP: il dispositivo fa richieste HTTP verso un URL scelto dall'attaccante, quindi SSRF, scansione della LAN ed esfiltrazione. Con `nmap` si vede cosa risponde un dispositivo:

```bash
nmap -sU -p 1900 --script upnp-info 192.168.1.0/24
```

## La difesa

La regola di fondo: **UPnP/NAT-PMP spenti** sul gateway, e mapping statici e documentati dove servono. Se un caso d'uso li richiede (gaming, videoconferenza), si limita con `miniupnpd` in modo che solo gli host autorizzati possano chiedere solo certe porte:

```ini {hl_lines=[2,8,9]}
# /etc/miniupnpd/miniupnpd.conf
secure_mode=yes          # un host puo' mappare solo verso se stesso
enable_natpmp=no
enable_upnp=yes
ext_ifname=eth0
listening_ip=192.168.1.1/24
port=5000                # porta HTTP fissa, cosi' il firewall puo' filtrarla
allow 40000-40100 192.168.1.20/32 40000-40100
deny  0-65535 0.0.0.0/0 0-65535
```

Poi il firewall: sulle VLAN che non devono mai mappare nulla (IoT, ospiti, server) si scartano SSDP e NAT-PMP/PCP verso il router, e si evita il forwarding di default dal LAN verso l'esterno senza regola esplicita.

```bash {hl_lines=[4,5]}
table inet filter {
  chain input {
    type filter hook input priority 0; policy drop;
    iifname { "vlan-iot", "vlan-guest" } udp dport { 1900, 5351 } counter drop
    iifname { "vlan-iot", "vlan-guest" } ip daddr 239.255.255.250 counter drop
    ct state established,related accept
    iifname "vlan-lan" udp dport 1900 accept
    iifname "vlan-lan" tcp dport 5000 accept   # SOAP di miniupnpd
  }
}
```

Altre contromisure: monitorare l'elenco dei mapping (`upnpc -l` o la tabella `nft list ruleset`) con un controllo periodico che segnali differenze rispetto a una baseline, un [IDS]({{< relref "post/ids-ips-suricata" >}}) che allerti su SSDP e SOAP `AddPortMapping`, e dal lato WAN una scansione periodica delle porte per verificare che il perimetro corrisponda all'inventario. Su dispositivi non patchabili la scelta più pulita è isolarli in una VLAN senza accesso al gateway per questi protocolli.

## Lab

In un lab isolato metti un router Linux con `miniupnpd` (con e senza `secure_mode` e `deny`), una VM «client» e una VM «Internet».

1. Dal client esegui `upnpc -a <IP-client> 22 2222 TCP 0` e verifica da «Internet» che la porta risponda. Quale regola ha creato il router?
2. Con la configurazione `deny 0-65535 ...` ripeti la richiesta: cosa cambia?
3. Un host compromesso con IP `192.168.1.77` prova a mappare la porta verso `192.168.1.50`. Con `secure_mode=yes` funziona?
4. Quante probabilità ha di essere compromesso almeno un host su 60 se $p = 1\%$?

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<p><strong>1.</strong> Il router ha aggiunto una regola DNAT in PREROUTING (WAN:2222 → 192.168.1.50:22) e una regola di accept nella catena di forward gestita da <code>miniupnpd</code>. Si vedono con <code>nft list ruleset</code> o <code>iptables -t nat -S</code>.</p>
<p><strong>2.</strong> La richiesta viene rifiutata (errore SOAP 718/«ConflictInMappingEntry» o 606 «Action not authorized», a seconda della versione) e nessuna regola viene creata: le <code>deny</code> chiudono tutto ciò che non è esplicitamente consentito.</p>
<p><strong>3.</strong> No. Con <code>secure_mode=yes</code> il demone accetta solo mapping verso l'IP sorgente della richiesta: l'host 192.168.1.77 non può esporre un altro host. Restano però possibili mapping verso se stesso.</p>
<p><strong>4.</strong> $P = 1-(0.99)^{60} \approx 45\%$.</p>
</details>
{{< /rawhtml >}}

## Conclusione

UPnP e NAT-PMP sono nati per far funzionare le applicazioni senza configurazione, ma spostano il controllo del perimetro dall'amministratore al dispositivo meno fidato della rete. Le difese sono semplici e vanno applicate in ordine: spegnerli di default, limitarli per host e porta dove servono, filtrare SSDP e 5351 tra i segmenti, e verificare periodicamente dall'esterno cosa è davvero raggiungibile. Il NAT non è un firewall; lo diventa solo con regole scritte da chi risponde della rete.

**Prossimo nella serie:** [SIP e VoIP security]({{< relref "post/sip-voip-security-srtp" >}}) · [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
