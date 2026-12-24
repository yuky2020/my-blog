---
title: "PKI interna con ACME e step-ca: certificati a vita breve per i servizi privati"
description: "Come costruire una CA privata con step-ca e il protocollo ACME (RFC 8555): root offline, intermedia online, Name Constraints, rinnovo automatico e hardening della CA, con lab e soluzione."
slug: "internal-pki-acme-step-ca"
date: 2026-12-15T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - TLS
    - Hardening
    - Linux
    - Zero Trust
keywords:
    - PKI
    - ACME
    - step-ca
    - RFC 8555
    - Name Constraints
    - certificati a vita breve
image: "cover.png"
toc: true
math: true
links:
  - title: "RFC 8555 — Automatic Certificate Management Environment (ACME)"
    description: Il protocollo che automatizza emissione e rinnovo dei certificati.
    website: https://www.rfc-editor.org/rfc/rfc8555
  - title: "RFC 5280 — Name Constraints (sezione 4.2.1.10)"
    description: Come una CA intermedia può essere limitata a certi nomi di dominio.
    website: https://www.rfc-editor.org/rfc/rfc5280#section-4.2.1.10
  - title: "step-ca — documentazione ufficiale (Smallstep)"
    description: Installazione e configurazione di una CA privata con provisioner ACME.
    website: https://smallstep.com/docs/step-ca/
---

## Perché conta

Dentro la rete aziendale quasi ogni servizio parla TLS: dashboard, API interne, [mTLS tra microservizi]({{< relref "post/mtls-service-to-service" >}}), broker, database. Le CA pubbliche non emettono certificati per `db01.corp.internal`, quindi si ricorre a una CA privata. Il problema classico non è crittografico ma operativo: certificati da 5 anni emessi a mano, chiavi private copiate su dieci server, nessuno che ricorda dove sono. Quando uno scade, parte un incidente; quando una chiave trapela, non c'è un modo praticabile per revocarla (vedi [revoca e OCSP stapling]({{< relref "post/certificate-revocation-ocsp-stapling" >}})).

La risposta moderna è la stessa del web pubblico: **ACME** (RFC 8555) con certificati a vita breve. Se un certificato dura 24 ore, la revoca diventa quasi superflua: la finestra di esposizione di una chiave rubata coincide con la durata residua.

## Come funziona

Una PKI interna sana ha due livelli: una **root offline** (la chiave non tocca mai la rete) e una **intermedia online** che firma i certificati foglia. Il client ACME dimostra di controllare il nome richiesto tramite una *challenge*.

```mermaid
sequenceDiagram
    participant C as Client ACME (certbot / step)
    participant CA as step-ca (intermedia)
    participant S as Server del nome (app.corp.internal)
    C->>CA: newOrder(app.corp.internal)
    CA-->>C: challenge http-01 + token
    C->>S: pubblica /.well-known/acme-challenge/token
    CA->>S: GET /.well-known/acme-challenge/token
    S-->>CA: token.thumbprint(accountKey)
    C->>CA: finalize(CSR)
    CA-->>C: certificato (24 h)
    Note over C,CA: rinnovo automatico a 2/3 della vita
```

Se il certificato dura $T$ ore e il client rinnova quando ne è trascorsa la frazione $f = 2/3$, il numero di emissioni annue per servizio e la massima esposizione di una chiave compromessa sono:

$$N = \frac{8760}{f \cdot T} \qquad E_{\max} = T$$

Con $T = 24$ h: $N = 8760 / 16 = 547$ emissioni l'anno per servizio, $E_{\max} = 24$ h. Con un certificato da 5 anni l'esposizione sale a $43\,800$ h. Il costo è un carico di firma trascurabile per la CA, purché il rinnovo sia automatico.

## L'attacco

La CA è il bersaglio più prezioso della rete: chi ottiene una chiave di firma può impersonare **qualunque** servizio. I vettori tipici:

- **Intermedia senza vincoli**: una CA privata può firmare un certificato valido per `www.google.com`. Se la sua chiave trapela, i client che si fidano della root sono intercettabili ovunque, non solo dentro `corp.internal`.
- **Provisioner ACME troppo permissivo**: se qualunque host può chiedere qualunque nome, un servizio compromesso ottiene il certificato di un altro (confusione di identità).
- **Challenge http-01 dirottabile**: chi controlla il traffico verso il server (ad esempio con [ARP spoofing]({{< relref "post/layer2-attacks-arp-spoofing" >}}) o un DNS manipolato) risponde alla challenge al posto del legittimo proprietario.

Verificare cosa può firmare una CA è semplice:

```bash
# Cosa dice l'intermedia sui nomi ammessi?
openssl x509 -in intermediate_ca.crt -noout -text | \
  grep -A6 "Name Constraints"

# Il certificato emesso quanto dura?
step certificate inspect app.crt --short | grep -E "Validity|Not After"
```

Senza l'estensione `X509v3 Name Constraints` l'intermedia è, di fatto, una CA universale per tutti i client che si fidano della root.

## La difesa

**1. Root offline, intermedia vincolata.** La root firma una sola volta l'intermedia, poi resta su un supporto scollegato (idealmente un HSM o YubiKey). L'intermedia riceve Name Constraints (RFC 5280, §4.2.1.10) che la limitano al dominio interno:

```bash
step certificate create "Corp Intermediate CA" intermediate_ca.crt intermediate_ca.key \
  --ca root_ca.crt --ca-key root_ca.key \
  --not-after 43800h \
  --template nameconstraints.tpl
```

Il template `nameconstraints.tpl` contiene:

```json
{
  "subject": {{ toJson .Subject }},
  "keyUsage": ["certSign", "crlSign"],
  "basicConstraints": { "isCA": true, "maxPathLen": 0 },
  "nameConstraints": {
    "critical": true,
    "permittedDNSDomains": ["corp.internal"]
  }
}
```

**2. Provisioner ACME con durate corte e nomi vincolati.** In `ca.json` si definisce la durata massima e si abilita solo ciò che serve:

```json {hl_lines=[8,9,10,11,12]}
{
  "root": "/etc/step-ca/certs/root_ca.crt",
  "crt": "/etc/step-ca/certs/intermediate_ca.crt",
  "key": "/etc/step-ca/secrets/intermediate_ca.key",
  "address": ":9000",
  "dnsNames": ["ca.corp.internal"],
  "authority": {
    "provisioners": [{
      "type": "ACME",
      "name": "internal-acme",
      "challenges": ["http-01", "tls-alpn-01"],
      "claims": { "maxTLSCertDuration": "24h", "defaultTLSCertDuration": "24h" }
    }]
  }
}
```

**3. Rinnovo automatico.** Un timer systemd rinnova a 2/3 della vita:

```bash
step ca renew --daemon --expires-in 8h app.crt app.key   # 24h × 1/3 ≈ 8h residue
```

**4. Hardening della CA.** Chiave dell'intermedia in un KMS/HSM, `nftables` che ammette la porta 9000 solo dalle subnet dei server, log di ogni emissione inviati al [SIEM]({{< relref "post/siem-log-correlation" >}}) e un confronto periodico con l'inventario per intercettare emissioni anomale. I log pubblici di [Certificate Transparency]({{< relref "post/certificate-transparency" >}}) non vedono i certificati di una CA privata: servono però ad accorgersi se qualcuno ne ottiene uno pubblico per i vostri domini. Per SSH vale lo stesso principio: [SSH Certificates]({{< relref "post/ssh-certificates-ca" >}}). Per distribuire l'identità ai workload si veda anche [SPIFFE e SPIRE]({{< relref "post/spiffe-e-spire" >}}).

## Lab

Obiettivo: avviare `step-ca` in un container, ottenere un certificato per `app.corp.internal` e verificare che sia vincolato.

1. Inizializza la CA: `step ca init --name "Corp CA" --dns ca.corp.internal --address :9000 --provisioner admin`.
2. Aggiungi il provisioner: `step ca provisioner add internal-acme --type ACME`.
3. Richiedi un certificato con `certbot` puntando alla directory ACME (`https://ca.corp.internal:9000/acme/internal-acme/directory`).
4. Domande: (a) quanto dura il certificato emesso? (b) cosa succede se chiedi `www.example.com`? (c) quante emissioni all'anno per un servizio con $T=12$ h e $f=2/3$?

{{< rawhtml >}}
<details>
<summary>Soluzione</summary>

<p>(a) La durata è quella del claim <code>defaultTLSCertDuration</code> (24 h con la configurazione sopra); <code>step certificate inspect app.crt</code> mostra <em>Not After</em> a 24 h da <em>Not Before</em>.</p>
<p>(b) Con le Name Constraints sull'intermedia la CA può anche firmare il certificato, ma i client lo rifiutano: la catena fallisce la validazione perché <code>www.example.com</code> non rientra in <code>corp.internal</code>. Meglio ancora, restringere i nomi ammessi anche nel provisioner (policy <code>allow</code> di step-ca) così la richiesta viene rifiutata già in emissione.</p>
<p>(c) $N = 8760 / (\tfrac{2}{3} \cdot 12) = 8760 / 8 = 1095$ emissioni l'anno.</p>
</details>
{{< /rawhtml >}}

## Conclusione

Una PKI interna ben fatta è poco glamour: una root che dorme in un cassetto, un'intermedia vincolata ai nomi interni, certificati da 24 ore e rinnovo automatico. In cambio si elimina la categoria di incidenti "certificato scaduto" e si riduce la revoca a un caso raro. L'errore da evitare è emettere certificati lunghi a mano "tanto è interno": è proprio la CA privata, se compromessa, a dare accesso a tutto.

**Prossimo nella serie:** [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
