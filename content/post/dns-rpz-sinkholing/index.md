---
title: "DNS RPZ e sinkholing: bloccare le minacce al momento della risoluzione"
description: "Il DNS è il primo passo di quasi ogni attacco: bloccarlo lì costa poco. Come funzionano le Response Policy Zone, come scrivere regole RPZ in BIND e Unbound, cosa si può fare con un sinkhole e quali sono i limiti (DoH, IP letterali, DNSSEC)."
slug: "dns-rpz-sinkholing"
date: 2026-12-02T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - DNS Security
    - Hardening
    - Linux
keywords:
    - RPZ
    - Response Policy Zone
    - DNS sinkhole
    - BIND
    - Unbound
    - threat intelligence
image: "cover.png"
toc: true
math: true
links:
  - title: "BIND 9 ARM — Response Policy Zone (RPZ) Rewriting"
    description: Documentazione ufficiale di BIND su formato e azioni delle RPZ.
    website: https://bind9.readthedocs.io/en/latest/reference.html#response-policy-zone-rpz-rewriting
  - title: "Unbound — RPZ"
    description: Documentazione NLnet Labs sul supporto RPZ nel resolver Unbound.
    website: https://unbound.docs.nlnetlabs.nl/en/latest/topics/filtering/rpz.html
  - title: "RFC 8914 — Extended DNS Errors"
    description: Come un resolver può spiegare al client perché una risposta è stata bloccata o filtrata.
    website: https://www.rfc-editor.org/rfc/rfc8914
  - title: "RFC 2308 — Negative Caching of DNS Queries"
    description: Il comportamento di cache delle risposte NXDOMAIN/NODATA, rilevante per la propagazione dei blocchi.
    website: https://www.rfc-editor.org/rfc/rfc2308
---

## Perché conta

Quasi ogni attacco passa da una risoluzione DNS: il malware deve trovare il suo C2, il phishing vive su un dominio, l'esfiltrazione via HTTPS ha bisogno di un nome. Se il resolver si rifiuta di rispondere, la connessione **non parte nemmeno**. È il punto di controllo più economico della rete: niente appliance inline, niente ispezione TLS, un solo servizio da gestire.

Le **Response Policy Zone (RPZ)** sono il meccanismo standard de facto per farlo: una zona DNS speciale, distribuibile via AXFR/IXFR come una zona normale, che dice al resolver *quali risposte riscrivere*. Questo articolo completa [DNS tunneling]({{< relref "post/dns-tunneling-detection" >}}) (rilevare abusi) e [DNSSEC e DoH]({{< relref "post/dns-security-dnssec-doh" >}}) (autenticare le risposte): qui vediamo come **imporre una policy**.

## Come funziona

Il resolver ricorsivo, prima di restituire una risposta al client, la confronta con le regole delle RPZ configurate. Se una regola corrisponde, la risposta viene sostituita.

```mermaid
sequenceDiagram
    participant C as Client
    participant R as Resolver (RPZ)
    participant Z as Zona RPZ
    participant A as DNS autoritativo
    C->>R: A? evil.example
    R->>Z: match su evil.example?
    Z-->>R: sì → azione "NXDOMAIN"
    R-->>C: NXDOMAIN (la query non esce)
    C->>R: A? www.example.org
    R->>Z: match?
    Z-->>R: nessuna regola
    R->>A: risoluzione normale
    A-->>R: 203.0.113.10
    R-->>C: 203.0.113.10
```

Le regole sono normali record, dove il **nome del record** è il trigger e il **RDATA** è l'azione:

| Trigger (owner name) | Cosa intercetta |
|---|---|
| `evil.example` | il nome richiesto (QNAME) |
| `*.evil.example` | tutti i sottodomini |
| `32.2.0.0.192.rpz-ip` | l'IP *presente nella risposta* (`192.0.0.2/32`) |
| `ns.evil.example.rpz-nsdname` | i nameserver autoritativi del dominio |

| Azione (RDATA) | Effetto |
|---|---|
| `CNAME .` | risponde `NXDOMAIN` |
| `CNAME *.` | risponde `NODATA` (nome esiste, nessun record) |
| `CNAME rpz-passthru.` | eccezione: lascia passare (whitelist) |
| `A 192.0.2.53` | **sinkhole**: risponde con un IP controllato da te |

Il **sinkhole** è l'azione più interessante per il difensore: invece di bloccare in silenzio, reindirizzi il client verso un server tuo, che registra *chi* ha tentato di contattare il dominio malevolo. Un host che chiede `evil.example` è un host da analizzare.

La propagazione di un nuovo blocco non è istantanea. Con la zona trasferita a intervalli e la cache del resolver, nel caso peggiore:

$$T_{\max} = T_{\text{refresh}} + \text{TTL}_{\text{cache}}$$

Con `NOTIFY`+IXFR il primo termine scende a pochi secondi; il secondo si accorcia con un `max-cache-ttl` basso (o ricordando che le risposte già in cache *prima* della regola restano valide fino a scadenza, v. [RFC 2308](https://www.rfc-editor.org/rfc/rfc2308)).

## L'attacco

Un host compromesso contatta il C2 con un nome generato (DGA) o fisso. Senza policy, il resolver risolve tutto:

```bash
$ dig +short c2.evil.example @10.0.0.53
198.51.100.77
$ curl -sk https://c2.evil.example/beacon
```

Anche l'attaccante conosce i limiti delle RPZ e prova a eluderle:

```bash
# 1. IP letterale: nessuna query DNS
curl -sk https://198.51.100.77/beacon

# 2. DoH verso un resolver pubblico: il tuo resolver non vede nulla
curl -s -H 'accept: application/dns-json' \
  'https://dns.example-doh.net/dns-query?name=c2.evil.example&type=A'

# 3. Nome nuovo (DGA): non è ancora in nessuna blocklist
dig +short x7k2q9.evil-new.example
```

Questo definisce cosa può e non può fare una RPZ: blocca **nomi noti** passando dal tuo resolver. Gli altri casi richiedono controlli complementari (sotto).

## La difesa

### BIND 9

```bash
# /etc/bind/named.conf.options
options {
    recursion yes;
    allow-recursion { 10.0.0.0/8; };
    response-policy { zone "rpz.local"; } break-dnssec no qname-wait-recurse no;
};

# /etc/bind/named.conf.local
zone "rpz.local" {
    type primary;
    file "/etc/bind/db.rpz.local";
    allow-query { none; };
    allow-transfer { none; };
};
```

```dns {hl_lines=[5,6,7,8]}
; /etc/bind/db.rpz.local
$TTL 60
@   IN SOA localhost. root.localhost. ( 2026120201 3600 600 86400 60 )
    IN NS  localhost.
c2.evil.example        CNAME .                 ; NXDOMAIN
*.evil-new.example     CNAME *.                ; NODATA su tutto il dominio
phish.example          A     192.0.2.53        ; sinkhole
safe.evil.example      CNAME rpz-passthru.     ; eccezione
```

Le linee 5–8 sono le regole vere. `break-dnssec no` significa che per i client che validano DNSSEC la riscrittura **non** viene applicata (la risposta riscritta fallirebbe la validazione): è una scelta consapevole, discussa sotto.

### Unbound

```yaml {hl_lines=[2,5,6,7]}
server:
    module-config: "respip validator iterator"

rpz:
    name: "rpz.local"
    zonefile: "/etc/unbound/rpz.local.zone"
    rpz-log: yes
    rpz-log-name: "rpz-local"
```

`rpz-action-override: nxdomain` esiste, ma qui non va messo: forzerebbe `NXDOMAIN` su tutte le regole, annullando sinkhole ed eccezioni. `respip` va **prima** di `validator` nella `module-config`, altrimenti le regole non vengono valutate. `rpz-log: yes` produce una riga per ogni blocco: è il segnale da inviare al [SIEM]({{< relref "post/siem-log-correlation" >}}).

### Chiudere le vie di fuga

```bash
# nftables: i client possono usare SOLO il resolver aziendale (anti-DoH/DoT esterno)
table inet dnsonly {
  chain forward {
    type filter hook forward priority 0; policy accept;
    ip saddr 10.0.0.0/8 ip daddr != 10.0.0.53 udp dport 53 reject
    ip saddr 10.0.0.0/8 ip daddr != 10.0.0.53 tcp dport { 53, 853 } reject
  }
}
```

Per il DoH su 443 serve in più il blocco dei resolver DoH noti (a livello IP/SNI) o un proxy esplicito, come in [Egress filtering]({{< relref "post/egress-filtering-data-exfiltration" >}}). Per i nomi non ancora in lista, la risposta è la **detection** (rate di NXDOMAIN, entropia dei nomi) ricordata nel post su DNS tunneling.

### Quale feed?

Le RPZ si alimentano da feed di threat intelligence (pubblici o commerciali) via zone transfer. Regole pratiche:

- inizia in **modalità log-only** e misura i falsi positivi prima di bloccare;
- tieni una zona di **whitelist** (`rpz-passthru`) con priorità più alta delle blocklist;
- TTL basso sulla zona RPZ (60 s) per poter rimuovere in fretta un falso positivo.

## Lab

1. Con Unbound o BIND in un namespace, aggiungi la regola `c2.evil.example CNAME .` e verifica con `dig` il passaggio da risposta normale a `NXDOMAIN`.
2. Cambia l'azione in sinkhole (`A 192.0.2.53`) e avvia `python3 -m http.server 80` su quell'IP: quali informazioni ottieni su chi si connette?
3. Da un client, esegui `curl --resolve c2.evil.example:443:198.51.100.77 https://c2.evil.example/`: la RPZ blocca? Perché?
4. Calcola $T_{\max}$ se `refresh` è 3600 s, `NOTIFY` è disabilitato e il TTL in cache è 300 s.

{{< rawhtml >}}
<details><summary>Soluzione</summary>

<p><b>1.</b> Prima: <code>NOERROR</code> con A record. Dopo (e dopo <code>rndc reload</code> / <code>unbound-control reload</code>): <code>status: NXDOMAIN</code>. Controlla anche il log <code>rpz-log</code>.</p>

<p><b>2.</b> Vedi IP sorgente del client, header <code>Host</code>, path e User-Agent: abbastanza per identificare l'host infetto e il tipo di malware. Con HTTPS vedi solo SNI e IP, a meno di non terminare TLS con un certificato che il client non si fida di accettare.</p>

<p><b>3.</b> No: <code>--resolve</code> salta completamente il DNS, quindi il resolver non vede la query. È lo stesso caso dell'IP letterale: la RPZ controlla solo ciò che passa per il resolver. Serve un firewall in uscita o l'<code>rpz-ip</code> trigger (che però scatta solo se l'IP compare in una <i>risposta</i>).</p>

<p><b>4.</b> $T_{\max}=3600+300=3900$ s ≈ 65 minuti. Con <code>NOTIFY</code>+IXFR scende a pochi secondi + 300 s.</p>

</details>
{{< /rawhtml >}}

## Conclusione

Le RPZ trasformano il resolver in un punto di enforcement: poche righe di zona bloccano o reindirizzano i nomi noti prima che parta una singola connessione, e i log mostrano quali host stanno provando a contattarli. Non sono una soluzione completa: non vedono IP letterali, DoH verso l'esterno o nomi appena generati. Funzionano bene come **primo strato economico**, combinate con egress filtering, un solo resolver ammesso e detection sul traffico DNS.

**Prossimo nella serie:** nuovi approfondimenti in arrivo · [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
