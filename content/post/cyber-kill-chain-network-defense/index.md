---
title: "La Cyber Kill Chain applicata alla rete: dove intercettare un attacco"
description: "Le sette fasi della Lockheed Martin Cyber Kill Chain mappate su controlli di rete reali: cosa vede un firewall, un IDS o un DNS resolver in ciascuna fase, e perché rompere la catena una sola volta basta a fermare l'attacco."
slug: "cyber-kill-chain-network-defense"
date: 2026-12-07T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Threat Modeling
    - IDS/IPS
    - Hardening
keywords:
    - cyber kill chain
    - lockheed martin
    - mitre att&ck
    - network defense
    - threat modeling
image: "cover.png"
toc: true
math: true
links:
  - title: "Lockheed Martin — Cyber Kill Chain"
    description: Documento originale che definisce il modello a sette fasi dell'intrusion analysis.
    website: https://www.lockheedmartin.com/en-us/capabilities/cyber/cyber-kill-chain.html
  - title: "MITRE ATT&CK"
    description: Matrice di tattiche e tecniche osservate realmente, complementare alla kill chain e usata per il mapping dei controlli.
    website: https://attack.mitre.org/
  - title: "NIST SP 800-61 Rev. 2 — Computer Security Incident Handling Guide"
    description: Guida NIST al ciclo di incident response, riferimento per le fasi di detection e containment citate nell'articolo.
    website: https://csrc.nist.gov/pubs/sp/800/61/r2/final
  - title: "MITRE — Zeek e Suricata nel framework ATT&CK"
    description: Mapping ufficiale delle tecniche ATT&CK alle fonti di dato di rete, utile per collegare kill chain e telemetria.
    website: https://attack.mitre.org/resources/
---

## Perché conta

Un attacco di rete non è un singolo evento: è una **sequenza** di passi, ciascuno dei quali deve riuscire perché il successivo abbia senso. Se l'attaccante non riesce a far eseguire il payload, l'exploit non serve a niente. Se non riesce a mantenere l'accesso, il payload eseguito una volta non basta. Questa osservazione, formalizzata da Lockheed Martin nel 2011 come **Cyber Kill Chain**, cambia il problema della difesa: non serve bloccare *tutto* ciò che l'attaccante fa, basta rompere la catena in **un punto qualsiasi**.

Per chi progetta controlli di rete — firewall, [IDS/IPS]({{< relref "post/ids-ips-suricata" >}}), [DNS security]({{< relref "post/dns-security-dnssec-doh" >}}), [NSM]({{< relref "post/zeek-network-security-monitoring" >}}) — la kill chain è una lente pratica: per ogni fase, cosa vede effettivamente l'infrastruttura di rete, e cosa può fare per interromperla?

## Come funziona

Il modello originale distingue sette fasi, dalla ricognizione all'obiettivo finale:

```mermaid
flowchart LR
    R["1 Reconnaissance"] --> W["2 Weaponization"]
    W --> D["3 Delivery"]
    D --> E["4 Exploitation"]
    E --> I["5 Installation"]
    I --> C2["6 Command & Control"]
    C2 --> A["7 Actions on Objectives"]

    classDef net fill:#1f6feb,color:#fff,stroke:none
    class R,D,C2,A net
```

Le fasi evidenziate in blu — **Reconnaissance**, **Delivery**, **Command & Control**, **Actions on Objectives** — sono quelle in cui l'attività *attraversa la rete* e lascia traccia osservabile da un controllo di rete. Le altre (Weaponization, Exploitation, Installation) avvengono per lo più sull'host o nel preparare l'artefatto, e sono il campo dell'[hardening Linux]({{< relref "post/kernel-hardening-sysctl" >}}) e dell'EDR, non di questo articolo.

Un punto formale utile: se la probabilità che un singolo controllo manchi una fase è $p$, e le fasi fossero indipendenti, la probabilità che l'attacco attraversi indenne $n$ fasi monitorate è

$$P(\text{successo completo}) = \prod_{i=1}^{n} p_i$$

Anche con controlli mediocri ($p_i = 0{,}3$ su ciascuna delle quattro fasi di rete) la probabilità composta scende a $0{,}3^4 = 0{,}0081$: meno dell'1%. È l'argomento a favore della **difesa in profondità** lungo la catena, invece di un solo controllo perfetto in un solo punto, che in pratica non esiste.

## L'attacco: cosa osserva la rete in ogni fase

Senza eseguire nulla, ecco cosa un attaccante genera tipicamente sul filo, fase per fase:

**1. Reconnaissance.** Query DNS a tappeto, port scan ([Nmap]({{< relref "post/port-scanning-nmap-detection" >}})), richieste HTTP a endpoint che non esistono, lookup su certificate transparency log per enumerare sottodomini. Rumore prima del contatto.

**3. Delivery.** L'allegato malevolo o il link arriva via SMTP o HTTP. Qui contano [SPF/DKIM/DMARC]({{< relref "post/email-authentication-spf-dkim-dmarc" >}}) e il filtro sugli allegati al gateway di posta.

**6. Command & Control.** Una volta installato l'impianto, il traffico verso il server C2 ha pattern riconoscibili: intervalli regolari (*beaconing*), domini generati algoritmicamente (DGA), User-Agent anomali, o tunneling dentro DNS ([DNS tunneling]({{< relref "post/dns-tunneling-detection" >}})) o dentro TLS legittimo.

**7. Actions on Objectives.** Exfiltration di dati verso uno storage esterno, movimento laterale via SMB/RDP, o un secondo stadio scaricato. È qui che l'[egress filtering]({{< relref "post/egress-filtering-data-exfiltration" >}}) ha l'ultima parola.

Una regola Suricata di esempio per il beaconing C2 (intervalli troppo regolari sono il tratto distintivo, si veda anche [NetFlow/IPFIX]({{< relref "post/netflow-ipfix-flow-analysis" >}}) per l'analisi dei flussi):

```
alert tls any any -> $EXTERNAL_NET any (msg:"Possible C2 beacon - low jitter interval";
    flow:established,to_server;
    flowbits:set,conn.tls_established;
    threshold: type both, track by_src, count 20, seconds 600;
    classtype:trojan-activity; sid:9000011; rev:1;)
```

Non è un detector definitivo — il beaconing reale si identifica meglio misurando il coefficiente di variazione degli intervalli, come nel capitolo su [Zeek e NSM]({{< relref "post/zeek-network-security-monitoring" >}}) — ma mostra l'idea: ogni fase ha una firma di rete, anche grezza, su cui costruire una regola.

## La difesa: un controllo per fase

La tabella che segue mappa ogni fase di rete a un controllo già discusso nella serie, con la direttiva che lo attiva:

| Fase | Controllo di rete | Riferimento |
|---|---|---|
| Reconnaissance | Rate limit su query DNS/scan, [RPZ sinkholing]({{< relref "post/dns-rpz-sinkholing" >}}) | `nftables` meter + `dnsdist` |
| Delivery | SPF/DKIM/DMARC enforcement, [WAF]({{< relref "post/web-application-firewall-owasp-crs" >}}) | `p=reject` in DMARC |
| Command & Control | Egress default-deny, [DNS tunneling detection]({{< relref "post/dns-tunneling-detection" >}}), [TLS inspection]({{< relref "post/tls-inspection-forward-proxy" >}}) | proxy esplicito + SNI allowlist |
| Actions on Objectives | [Egress filtering]({{< relref "post/egress-filtering-data-exfiltration" >}}), DLP, segmentazione | `nftables` + IPFIX |

La configurazione che muove di più l'ago è spesso la più semplice: **default-deny in uscita**. Un impianto C2 che non riesce a raggiungere il suo server esterno è inerte, qualunque exploit abbia usato per arrivare fin lì.

```nftables {hl_lines=[7,8]}
table inet filter {
    set allowlist_egress { type ipv4_addr; elements = { 198.51.100.20 } }
    set dns_resolver_aziendale { type ipv4_addr; elements = { 10.0.0.53 } }

    chain egress {
        type filter hook output priority filter; policy drop;
        tcp dport { 80, 443 } ip daddr @allowlist_egress accept
        udp dport 53 ip daddr @dns_resolver_aziendale accept
        ct state established,related accept
        oif "lo" accept
        log prefix "EGRESS-DENY: " drop
    }
}
```

Le righe evidenziate sono il punto: il traffico in uscita passa solo per destinazioni (o resolver) in whitelist, non per "qualunque host su 443" — che è esattamente il canale che un C2 moderno usa per mimetizzarsi nel traffico HTTPS legittimo.

## Lab

Dato questo estratto di log Zeek (`conn.log`, campi semplificati), identifica la fase della kill chain più probabile per ciascuna riga e il controllo che l'avrebbe intercettata.

```
1  10.0.5.21 -> 198.51.100.7:443   duration=0.4s  bytes=1200    ogni 60s esatti, 40 connessioni
2  10.0.5.21 -> 8.8.8.8:53         query_type=TXT  payload=180B  (dominio: a9f3e1.data.evil.example)
3  10.0.5.21 -> 203.0.113.50:445   bytes=15MB      destinazione: file server interno diverso dal solito
```

{{< rawhtml >}}
<details><summary>Soluzione</summary>

<p><strong>Riga 1.</strong> Intervallo fisso di 60s su 40 connessioni è il tratto classico del <strong>beaconing C2</strong> (fase 6). Un coefficiente di variazione vicino a zero sugli intervalli lo conferma statisticamente. Controllo: regola di soglia su jitter basso, o blocco della destinazione se non in allowlist egress.</p>
<p><strong>Riga 2.</strong> Query DNS TXT con un dominio ad alta entropia e payload anomalo per un semplice lookup è <strong>DNS tunneling</strong>, tipicamente usato per C2 (fase 6) o per exfiltration (fase 7) quando il canale HTTPS è bloccato. Controllo: resolver che blocca query TXT/NULL anomale e RPZ sul dominio.</p>
<p><strong>Riga 3.</strong> 15 MB verso un file server interno non abituale, via SMB, è coerente con <strong>movimento laterale</strong> dentro la fase <strong>Actions on Objectives</strong> (o la preparazione per l'exfiltration). Controllo: segmentazione (il client non dovrebbe avere accesso SMB diretto a quel server) e alert su volume anomalo per host.</p>

</details>
{{< /rawhtml >}}

## Conclusione

La Cyber Kill Chain non predice quale exploit userà un attaccante, e non deve: dice dove guardare. Ogni fase che tocca la rete — ricognizione, delivery, C2, exfiltration — lascia un segnale osservabile da un controllo che probabilmente hai già (DNS, firewall, IDS, NetFlow). Rompere la catena in un solo punto basta a fermare l'attacco: il compito della difesa in profondità è assicurarsi che ci sia più di un punto dove questo può succedere.

[Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
