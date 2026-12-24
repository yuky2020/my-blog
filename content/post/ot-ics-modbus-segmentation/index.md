---
title: "Reti OT e ICS: Modbus/TCP, modello Purdue e segmentazione"
description: "Perché Modbus/TCP non ha autenticazione, come un host nella rete di fabbrica può scrivere sui PLC, e come difendersi con zone e conduit (IEC 62443), DMZ industriale, nftables e regole Suricata, con lab e soluzione."
slug: "ot-ics-modbus-segmentation"
date: 2026-12-16T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - IDS/IPS
    - Attacks
    - Hardening
keywords:
    - OT security
    - ICS
    - SCADA
    - Modbus
    - modello Purdue
    - IEC 62443
    - zone e conduit
image: "cover.png"
toc: true
math: true
links:
  - title: "NIST SP 800-82 Rev. 3 — Guide to Operational Technology (OT) Security"
    description: Linee guida NIST per proteggere sistemi di controllo industriale e reti OT.
    website: https://doi.org/10.6028/NIST.SP.800-82r3
  - title: "Modbus Application Protocol Specification V1.1b3"
    description: La specifica ufficiale del protocollo, function code inclusi.
    website: https://www.modbus.org/file/secure/modbusprotocolspecification.pdf
  - title: "Modbus/TCP Security"
    description: La specifica che aggiunge TLS e autorizzazione a Modbus/TCP (porta 802).
    website: https://www.modbus.org/modbus-specifications
  - title: "Suricata — Modbus keywords"
    description: Le keyword di rilevazione per Modbus nelle regole Suricata.
    website: https://docs.suricata.io/en/latest/rules/modbus-keyword.html
---

## Perché conta

Nelle reti OT (*Operational Technology*) un pacchetto non sposta dati ma metallo: apre una valvola, ferma un motore, cambia un setpoint. Priorità e vincoli sono capovolti rispetto all'IT: contano **disponibilità e sicurezza fisica** prima della riservatezza, i dispositivi vivono 20 anni, le patch richiedono fermi impianto e i protocolli sono nati quando la rete era un cavo seriale dentro un armadio.

Modbus, del 1979, è il caso di scuola: nessuna autenticazione, nessuna cifratura, nessun concetto di utente. Chi raggiunge la porta TCP 502 di un PLC può leggere e **scrivere** registri e coil. La sicurezza di un impianto dipende quindi quasi interamente da *chi riesce a parlare con chi*: è un problema di segmentazione, lo stesso tema di [microsegmentazione]({{< relref "post/network-microsegmentation" >}}) e [zero trust]({{< relref "post/zero-trust-architecture" >}}), con vincoli più duri.

## Come funziona

Il **modello Purdue** (ISA-95) organizza l'impianto in livelli. IEC 62443 lo traduce in **zone** (gruppi di asset con lo stesso requisito di sicurezza) e **conduit** (i canali controllati tra zone). Tra IT e OT va una DMZ industriale: nessuna sessione deve attraversare direttamente il confine.

```mermaid
flowchart TB
    subgraph IT["Livelli 4-5: Enterprise IT"]
        ERP[ERP / Office]
    end
    subgraph DMZ["Livello 3.5: DMZ industriale"]
        JH[Jump host + MFA]
        HIST[Historian replica]
    end
    subgraph OPS["Livello 3: Operations"]
        SCADA[Server SCADA]
    end
    subgraph CTRL["Livelli 1-2: Controllo"]
        HMI[HMI]
        PLC[PLC Modbus/TCP :502]
    end
    ERP -->|conduit 1: HTTPS| HIST
    ERP -->|conduit 2: RDP/SSH| JH
    JH --> SCADA
    SCADA -->|conduit 3: solo Modbus read/write| PLC
    HMI --> PLC
```

Modbus/TCP incapsula una PDU in un'intestazione **MBAP** di 7 byte: *transaction id*, *protocol id*, *length*, *unit id*; poi il **function code** (`0x03` read holding registers, `0x05` write single coil, `0x10` write multiple registers…). Una lettura di $n$ registri costa una richiesta di 12 byte e una risposta di $9 + 2n$ byte. Con $N$ PLC interrogati ogni $T$ secondi, il traffico legittimo è quasi costante:

$$B = \frac{8\,N\,\big(12 + 9 + 2n\big)}{T}\ \text{bit/s}$$

Con $N=40$, $n=100$, $T=1$ s si ottengono circa $70$ kbit/s: pochissimo, ma **regolare**. È un vantaggio per la difesa: un traffico così prevedibile si presta a un allowlist stretto e a un rilevamento di anomalie (periodicità, function code, sorgenti).

## L'attacco

Chi ha un piede nella rete di controllo (un laptop di manutenzione infetto, un VPN fornitore, un host IT con route verso il livello 2) non deve neppure sfruttare una vulnerabilità. Prima la ricognizione con `nmap` e lo script Modbus, poi la scrittura con poche righe di Python:

```bash
nmap -Pn -p 502 --script modbus-discover 10.20.1.0/24
```

```python
import socket, struct

PLC = ("10.20.1.11", 502)
# MBAP: transaction=1, protocol=0, length=6, unit=1
# PDU : function 0x05 (write single coil), coil 0x0003, valore ON (0xFF00)
adu = struct.pack(">HHHBBHH", 1, 0, 6, 1, 0x05, 3, 0xFF00)

with socket.create_connection(PLC, timeout=3) as s:
    s.sendall(adu)
    print(s.recv(32).hex())   # eco della richiesta = scrittura accettata
```

Il PLC risponde con l'eco della richiesta e accende la coil. Non c'è login da forzare né token da rubare: la rete **è** il controllo di accesso. Variante più subdola: lettura continua dei registri per mappare il processo, poi scritture mirate di pochi valori (*stealth manipulation*) che non fanno scattare allarmi di soglia. A livello 2 valgono anche gli attacchi di [layer 2]({{< relref "post/layer2-attacks-arp-spoofing" >}}) per intercettare e modificare le risposte che l'HMI mostra all'operatore.

## La difesa

**1. Zone e conduit con default-deny.** Il firewall di zona ammette solo i flussi della matrice di comunicazione: lo SCADA e gli HMI parlano con i PLC su 502, nient'altro. (A questo livello il firewall non distingue letture e scritture: per quello serve il punto 2.) I PLC non devono avere alcuna uscita verso Internet o verso l'IT ([egress filtering]({{< relref "post/egress-filtering-data-exfiltration" >}})).

```text {hl_lines=[8,9,10,11]}
table inet ot_zone {
  set scada  { type ipv4_addr; elements = { 10.20.0.10 } }
  set hmi    { type ipv4_addr; elements = { 10.20.0.21, 10.20.0.22 } }
  set plc    { type ipv4_addr; elements = { 10.20.1.11, 10.20.1.12 } }
  chain forward {
    type filter hook forward priority 0; policy drop;
    ct state established,related accept
    ip saddr @scada ip daddr @plc tcp dport 502 accept
    ip saddr @hmi   ip daddr @plc tcp dport 502 accept
    ip saddr @plc ct state new log prefix "OT-PLC-NEW-OUT " drop
    ip daddr @plc tcp dport 502 log prefix "OT-502-DENY " counter drop
  }
}
```

**2. Deep packet inspection sui conduit.** Un firewall L3/L4 non vede il function code. Suricata decodifica Modbus e permette di separare letture e scritture, segnalando quelle che non partono dal server SCADA. Le regole `alert` avvisano soltanto; per bloccare serve Suricata in linea con `drop`:

```bash {hl_lines=[2,3]}
# /etc/suricata/rules/ot.rules
alert modbus !$SCADA_SERVERS any -> $PLC_NETS 502 (msg:"OT Modbus write da host non SCADA"; modbus: access write; sid:3000001; rev:1;)
alert modbus any any -> $PLC_NETS 502 (msg:"OT Modbus function code diagnostico"; modbus: function 8; sid:3000002; rev:1;)
```

**3. DMZ e accesso remoto.** I fornitori entrano solo da un jump host con MFA e registrazione di sessione; i dati verso l'IT escono tramite una replica dell'historian, mai con connessioni IT→PLC. Dove il dispositivo lo supporta, Modbus/TCP Security incapsula il protocollo in TLS (porta 802, mutual authentication con certificati: vedi [mTLS]({{< relref "post/mtls-service-to-service" >}}) e [PKI interna]({{< relref "post/internal-pki-acme-step-ca" >}})). Per i PLC legacy si usa un gateway che termina il TLS davanti a loro.

**4. Visibilità passiva.** In OT si preferisce l'ascolto a scansioni attive (che possono mandare in crash firmware fragili): un TAP o una porta SPAN ([TAP e SPAN]({{< relref "post/network-tap-span-mirroring" >}})) verso Zeek/Suricata, con log inviati al [SIEM]({{< relref "post/siem-log-correlation" >}}). Il baseline di periodicità del traffico individua un master anomalo; per i flussi aggregati vedi [NetFlow e IPFIX]({{< relref "post/netflow-ipfix-flow-analysis" >}}).

## Lab

Obiettivo: simulare un PLC Modbus e dimostrare che la segmentazione blocca la scrittura da un host non autorizzato. In [containerlab]({{< relref "post/network-security-roadmap" >}}) crea tre nodi (`scada`, `intruder`, `plc`) collegati a un router Linux con le regole nftables sopra.

1. Sul `plc` avvia un server: `pip install pymodbus` e `pymodbus.server run --modbus-server tcp --port 502`.
2. Dal `scada` leggi con `mbpoll -t 4 -r 1 -c 10 10.20.1.11`; dall'`intruder` esegui lo script Python di scrittura.
3. Domande: (a) cosa vede l'`intruder`? (b) quale riga del firewall genera il log? (c) quanto traffico genera lo SCADA se interroga 40 PLC con $n=100$ ogni 2 s?

{{< rawhtml >}}
<details>
<summary>Soluzione</summary>

<p>(a) La connessione TCP resta senza risposta (timeout) perché la policy <code>drop</code> scarta il SYN; l'<em>intruder</em> non sa nemmeno se la porta è aperta, e la scansione <code>modbus-discover</code> fallisce.</p>
<p>(b) L'ultima regola <code>ip daddr @plc tcp dport 502 log prefix "OT-502-DENY " counter drop</code>: il prefisso compare in <code>journalctl -k</code> ed è un'ottima fonte di alert verso il SIEM.</p>
<p>(c) $B = 8 \cdot 40 \cdot (12 + 9 + 200) / 2 = 8 \cdot 40 \cdot 221 / 2 = 35\,360$ bit/s, circa 35 kbit/s: il dimezzamento del periodo dimezza il traffico, che resta costante e quindi facile da profilare.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Non si può "mettere una password" a Modbus: la sicurezza di una rete OT è architettura. Zone e conduit con default-deny, una DMZ tra IT e OT, scritture ammesse da un solo master, ispezione passiva del function code e un accesso remoto tracciato coprono la maggior parte dei rischi realistici, senza toccare il firmware dei PLC. Il traffico industriale è noioso e periodico: sfruttalo, perché ogni deviazione è un segnale.

**Prossimo nella serie:** [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
