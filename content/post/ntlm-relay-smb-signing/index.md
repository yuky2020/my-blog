---
title: "NTLM relay e SMB signing: quando l'autenticazione viene inoltrata a un altro server"
description: "Come funziona un attacco NTLM relay, perché l'hash catturato non serve da crackare, e come SMB signing, LDAP signing, channel binding e la riduzione di NTLM lo rendono inutile."
slug: "ntlm-relay-smb-signing"
date: 2026-12-03T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Attacks
    - Hardening
    - Packet Analysis
keywords:
    - NTLM relay
    - SMB signing
    - LDAP signing
    - channel binding
    - impacket
    - ntlmrelayx
image: "cover.png"
toc: true
math: true
links:
  - title: "MS-NLMP — NT LAN Manager (NTLM) Authentication Protocol"
    description: La specifica ufficiale Microsoft del protocollo NTLM, con messaggi NEGOTIATE, CHALLENGE e AUTHENTICATE.
    website: https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-nlmp/
  - title: "RFC 4513 — LDAP: Authentication Methods and Security Mechanisms"
    description: Autenticazione e meccanismi di sicurezza di LDAP, incluso il binding SASL con integrità.
    website: https://www.rfc-editor.org/rfc/rfc4513
  - title: "Impacket"
    description: Libreria Python con ntlmrelayx e smbclient, usata in laboratorio per riprodurre il relay.
    website: https://github.com/fortra/impacket
---

## Perché conta

Nell'articolo su [LLMNR, mDNS e NBT-NS]({{< relref "post/llmnr-mdns-poisoning" >}}) abbiamo visto come un attaccante sul link locale riceva un'autenticazione NetNTLMv2. Lì l'esito era un hash da attaccare offline. Ma c'è un'opzione molto peggiore: l'attaccante **non deve craccare nulla**. Può inoltrare (*relay*) l'autenticazione, in tempo reale, a un altro server che accetta quell'utente, e diventare quell'utente.

Il motivo è strutturale: in NTLM il client dimostra di conoscere la password rispondendo a una *challenge*, ma la risposta non è legata a **quale server** sta parlando. Chi sta in mezzo può fare da ponte tra una vittima e un bersaglio. Per questo sono bastate per anni una workstation, un nome mal digitato e un file server senza signing per prendere il controllo di un dominio.

## Come funziona

NTLM scambia tre messaggi. Il server genera una challenge casuale di 8 byte $C$, il client risponde con un valore derivato dall'hash NT della password $K$:

$$R = \mathrm{HMAC\text{-}MD5}\big(K,\; C \,\Vert\, \text{blob}\big)$$

Il server (o il domain controller, via Netlogon) ricalcola $R$ e confronta. Il *blob* di NTLMv2 può contenere il nome del server a cui il client crede di parlare, ma senza EPA o channel binding il bersaglio non lo controlla. Un relay sfrutta proprio questo.

```mermaid
sequenceDiagram
    participant V as Vittima
    participant A as Attaccante (relay)
    participant T as Server bersaglio
    V->>A: NEGOTIATE (connessione SMB/HTTP)
    A->>T: NEGOTIATE
    T-->>A: CHALLENGE (C)
    A-->>V: CHALLENGE (C)
    V->>A: AUTHENTICATE (R = f(K, C))
    A->>T: AUTHENTICATE (R)
    T-->>A: sessione autenticata come Vittima
    Note over A,T: l'attaccante opera con i privilegi della vittima
```

Il relay riesce solo se il bersaglio **non protegge la sessione**: con SMB signing obbligatorio, ogni pacchetto successivo deve essere firmato con una chiave derivata dalla password, che l'attaccante non conosce, e la sessione inoltrata diventa inutilizzabile.

| Protocollo bersaglio | Protezione contro il relay |
|---|---|
| SMB | SMB signing obbligatorio |
| LDAP / LDAPS | LDAP signing + channel binding (CBT) |
| HTTP (AD CS, Exchange, IIS) | Extended Protection for Authentication (EPA) + TLS |
| MSSQL | Encrypt obbligatorio + EPA |

## L'attacco

In laboratorio (**solo su reti che controlli**), si combinano un avvelenatore dei nomi e un relay. Prima si trovano i server SMB senza signing obbligatorio:

```bash
# elenco dei bersagli con signing non richiesto
nxc smb 10.0.0.0/24 --gen-relay-list targets.txt
# oppure con nmap
nmap -p445 --script smb2-security-mode 10.0.0.0/24
```

Poi si disattivano i server SMB/HTTP di Responder (`SMB = Off`, `HTTP = Off` in `Responder.conf`) per lasciare spazio al relay, e si avvia `ntlmrelayx` di Impacket:

```bash
sudo ./Responder.py -I eth0 -v
ntlmrelayx.py -tf targets.txt -smb2support -c "whoami"
```

Se la vittima è un amministratore locale del bersaglio, il comando viene eseguito con i suoi privilegi. Un obiettivo ancora più pesante è relare verso **LDAP** del domain controller se il signing non è richiesto, per creare account o concedere diritti di delega. Sul wire si riconosce un client che si autentica verso un IP inatteso:

```bash
sudo tcpdump -ni eth0 'tcp port 445' -c 20
```

## La difesa

**1. SMB signing obbligatorio** su tutti i server e i client. Su Linux/Samba:

```ini {hl_lines=[3,4]}
# /etc/samba/smb.conf
[global]
   server signing = mandatory
   client signing = mandatory
   server min protocol = SMB2_10
```

Su Windows: *Microsoft network server: Digitally sign communications (always)* via GPO, oppure `Set-SmbServerConfiguration -RequireSecuritySignature $true`.

**2. LDAP signing e channel binding sui domain controller**, perché un relay verso LDAP è tra i più dannosi. I due controlli sono *Domain controller: LDAP server signing requirements = Require signing* e *LDAP server channel binding token requirements = Always*, in linea con i meccanismi di integrità del [RFC 4513](https://www.rfc-editor.org/rfc/rfc4513).

**3. Ridurre e poi eliminare NTLM.** Si parte dall'**audit** (*Network security: Restrict NTLM: Audit NTLM authentication in this domain*), si identificano le applicazioni che dipendono da NTLM e le si porta a [Kerberos]({{< relref "post/kerberos-network-authentication" >}}), che lega il ticket al servizio e non è inoltrabile allo stesso modo. Poi si passa a *deny* per fasi.

**4. Togliere il vettore di cattura.** Se non c'è un avvelenatore di nomi, il relay non riceve vittime: disattivare LLMNR/NBT-NS come nell'[articolo precedente]({{< relref "post/llmnr-mdns-poisoning" >}}) e limitare i protocolli di coercizione.

**5. Segmentare e filtrare.** I client non devono poter aprire connessioni SMB verso altri client: la [microsegmentazione]({{< relref "post/network-microsegmentation" >}}) trasforma un relay laterale in un traffico bloccato. Attenzione: due host della stessa subnet si parlano senza passare dal router, quindi questa regola serve solo se il firewall fa da bridge tra loro. Altrimenti va messa sul firewall di ogni host, o si usa l'isolamento delle porte sullo switch.

```nft {hl_lines=[4]}
table inet filter {
  chain forward {
    type filter hook forward priority 0; policy drop;
    ip saddr 10.0.10.0/24 ip daddr 10.0.10.0/24 tcp dport { 445, 139, 389 } drop
    ct state established,related accept
  }
}
```

**6. Rilevare.** L'evento Windows 4624 con *logon type 3* proveniente da un IP che non coincide con il nome della workstation indicato nell'autenticazione è un indicatore classico di relay: va portato al [SIEM]({{< relref "post/siem-log-correlation" >}}) per la correlazione.

## Lab

In un lab containerlab con quattro nodi (vittima, attaccante, server SMB senza signing, server SMB con signing obbligatorio):

1. Con `nmap --script smb2-security-mode` classifica i due server SMB.
2. Fai partire Responder (SMB e HTTP spenti) e `ntlmrelayx` verso il server **senza** signing; dalla vittima cerca un nome inesistente. Cosa ottiene l'attaccante?
3. Ripeti il relay verso il server con signing obbligatorio. Che cosa cambia?
4. Perché craccare l'hash NetNTLMv2 non serve, in questo scenario?

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<p>Al punto 1 il primo server riporta <code>Message signing enabled but not required</code>, il secondo <code>Message signing enabled and required</code>. Al punto 2 <code>ntlmrelayx</code> completa l'autenticazione verso il server senza signing e, se l'utente vittima è amministratore locale, esegue il comando (output di <code>whoami</code>) o scarica gli hash SAM. Al punto 3 l'autenticazione può anche riuscire, ma la sessione fallisce alla prima richiesta firmata: senza la chiave di sessione derivata dalla password l'attaccante non produce firme valide e il server chiude la connessione. Al punto 4 il relay non ha bisogno della password: inoltra la risposta mentre la challenge è ancora valida, quindi la robustezza della password non è un fattore.</p>
</details>
{{< /rawhtml >}}

## Conclusione

L'NTLM relay è un problema di *binding*: l'autenticazione dice chi sei, non a chi la stai dando. La cura sta nel legare la sessione al canale (signing, channel binding, EPA) e nel togliere NTLM a favore di Kerberos. Sono impostazioni che si verificano con uno scanner in pochi minuti: conviene farlo prima che lo faccia qualcun altro.

**Prossimo nella serie:** un nuovo approfondimento sul perimetro di rete · [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
