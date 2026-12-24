---
title: "NTLM relay and SMB signing: when authentication is forwarded to another server"
description: "How an NTLM relay attack works, why the captured hash doesn't need cracking, and how SMB signing, LDAP signing, channel binding and reducing NTLM make it useless."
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
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "MS-NLMP — NT LAN Manager (NTLM) Authentication Protocol"
    description: "Microsoft's official specification of the NTLM protocol, with the NEGOTIATE, CHALLENGE and AUTHENTICATE messages."
    website: https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-nlmp/
  - title: "RFC 4513 — LDAP: Authentication Methods and Security Mechanisms"
    description: "LDAP authentication and security mechanisms, including SASL binding with integrity."
    website: https://www.rfc-editor.org/rfc/rfc4513
  - title: "Impacket"
    description: "Python library with ntlmrelayx and smbclient, used in the lab to reproduce the relay."
    website: https://github.com/fortra/impacket
---

## Why it matters

In the article on [LLMNR, mDNS and NBT-NS]({{< relref "post/llmnr-mdns-poisoning" >}}) we saw how an attacker on the local link receives a NetNTLMv2 authentication. There the outcome was a hash to attack offline. But there is a much worse option: the attacker **doesn't need to crack anything**. They can forward (*relay*) the authentication, in real time, to another server that accepts that user, and become that user.

The reason is structural: in NTLM the client proves it knows the password by answering a *challenge*, but the answer isn't tied to **which server** it is talking to. Whoever sits in the middle can bridge a victim and a target. That's why, for years, a workstation, a mistyped name and a file server without signing were enough to take over a domain.

## How it works

NTLM exchanges three messages. The server generates a random 8-byte challenge $C$, the client replies with a value derived from the NT hash of the password $K$:

$$R = \mathrm{HMAC\text{-}MD5}\big(K,\; C \,\Vert\, \text{blob}\big)$$

The server (or the domain controller, via Netlogon) recomputes $R$ and compares. The NTLMv2 *blob* can contain the name of the server the client thinks it is talking to, but without EPA or channel binding the target doesn't check it. A relay exploits exactly this.

```mermaid
sequenceDiagram
    participant V as Victim
    participant A as Attacker (relay)
    participant T as Target server
    V->>A: NEGOTIATE (SMB/HTTP connection)
    A->>T: NEGOTIATE
    T-->>A: CHALLENGE (C)
    A-->>V: CHALLENGE (C)
    V->>A: AUTHENTICATE (R = f(K, C))
    A->>T: AUTHENTICATE (R)
    T-->>A: session authenticated as Victim
    Note over A,T: the attacker operates with the victim's privileges
```

The relay only succeeds if the target **doesn't protect the session**: with mandatory SMB signing, every subsequent packet has to be signed with a key derived from the password, which the attacker doesn't know, and the relayed session becomes unusable.

| Target protocol | Protection against relay |
|---|---|
| SMB | Mandatory SMB signing |
| LDAP / LDAPS | LDAP signing + channel binding (CBT) |
| HTTP (AD CS, Exchange, IIS) | Extended Protection for Authentication (EPA) + TLS |
| MSSQL | Mandatory Encrypt + EPA |

## The attack

In a lab (**only on networks you control**), you combine a name poisoner and a relay. First you find the SMB servers without mandatory signing:

```bash
# list of targets where signing is not required
nxc smb 10.0.0.0/24 --gen-relay-list targets.txt
# or with nmap
nmap -p445 --script smb2-security-mode 10.0.0.0/24
```

Then you turn off Responder's SMB/HTTP servers (`SMB = Off`, `HTTP = Off` in `Responder.conf`) to make room for the relay, and start Impacket's `ntlmrelayx`:

```bash
sudo ./Responder.py -I eth0 -v
ntlmrelayx.py -tf targets.txt -smb2support -c "whoami"
```

If the victim is a local administrator on the target, the command runs with their privileges. An even heavier goal is relaying to **LDAP** on the domain controller if signing isn't required, to create accounts or grant delegation rights. On the wire you recognise a client authenticating to an unexpected IP:

```bash
sudo tcpdump -ni eth0 'tcp port 445' -c 20
```

## The defence

**1. Mandatory SMB signing** on all servers and clients. On Linux/Samba:

```ini {hl_lines=[3,4]}
# /etc/samba/smb.conf
[global]
   server signing = mandatory
   client signing = mandatory
   server min protocol = SMB2_10
```

On Windows: *Microsoft network server: Digitally sign communications (always)* via GPO, or `Set-SmbServerConfiguration -RequireSecuritySignature $true`.

**2. LDAP signing and channel binding on domain controllers**, because a relay to LDAP is among the most damaging. The two settings are *Domain controller: LDAP server signing requirements = Require signing* and *LDAP server channel binding token requirements = Always*, in line with the integrity mechanisms of [RFC 4513](https://www.rfc-editor.org/rfc/rfc4513).

**3. Reduce and then eliminate NTLM.** Start with **auditing** (*Network security: Restrict NTLM: Audit NTLM authentication in this domain*), identify the applications that depend on NTLM and move them to [Kerberos]({{< relref "post/kerberos-network-authentication" >}}), which ties the ticket to the service and can't be relayed in the same way. Then move to *deny* in stages.

**4. Remove the capture vector.** Without a name poisoner, the relay gets no victims: disable LLMNR/NBT-NS as in the [previous article]({{< relref "post/llmnr-mdns-poisoning" >}}) and restrict coercion protocols.

**5. Segment and filter.** Clients shouldn't be able to open SMB connections to other clients: [microsegmentation]({{< relref "post/network-microsegmentation" >}}) turns a lateral relay into blocked traffic. Careful: two hosts on the same subnet talk without going through the router, so this rule only helps if the firewall bridges between them. Otherwise it has to go on each host's firewall, or you use port isolation on the switch.

```nft {hl_lines=[4]}
table inet filter {
  chain forward {
    type filter hook forward priority 0; policy drop;
    ip saddr 10.0.10.0/24 ip daddr 10.0.10.0/24 tcp dport { 445, 139, 389 } drop
    ct state established,related accept
  }
}
```

**6. Detect.** Windows event 4624 with *logon type 3* coming from an IP that doesn't match the workstation name given in the authentication is a classic relay indicator: send it to the [SIEM]({{< relref "post/siem-log-correlation" >}}) for correlation.

## Lab

In a containerlab lab with four nodes (victim, attacker, SMB server without signing, SMB server with mandatory signing):

1. Use `nmap --script smb2-security-mode` to classify the two SMB servers.
2. Start Responder (SMB and HTTP off) and `ntlmrelayx` towards the server **without** signing; from the victim, look up a name that doesn't exist. What does the attacker get?
3. Repeat the relay towards the server with mandatory signing. What changes?
4. Why is cracking the NetNTLMv2 hash unnecessary in this scenario?

{{< rawhtml >}}
<details><summary>Solution</summary>
<p>In step 1 the first server reports <code>Message signing enabled but not required</code>, the second <code>Message signing enabled and required</code>. In step 2 <code>ntlmrelayx</code> completes authentication to the server without signing and, if the victim user is a local administrator, runs the command (the output of <code>whoami</code>) or dumps the SAM hashes. In step 3 authentication may even succeed, but the session fails at the first signed request: without the session key derived from the password the attacker can't produce valid signatures and the server closes the connection. In step 4, the relay doesn't need the password: it forwards the response while the challenge is still valid, so password strength isn't a factor.</p>
</details>
{{< /rawhtml >}}

## Conclusion

NTLM relay is a *binding* problem: the authentication says who you are, not who you're giving it to. The cure is to tie the session to the channel (signing, channel binding, EPA) and to drop NTLM in favour of Kerberos. These are settings you can check with a scanner in a few minutes: better do it before someone else does.

**Next in the series:** another deep dive on the network perimeter · [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
