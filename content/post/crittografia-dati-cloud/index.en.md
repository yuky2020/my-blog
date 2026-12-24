---
title: "Data encryption in the cloud"
description: "Encrypting data at rest and in transit is the safety net when everything else fails: if an attacker copies a disk or intercepts traffic, they only find noise. In the cloud, encryption is almost always available and often on by default, but who controls the keys changes everything. Encryption at rest, in transit and the key management problem."
slug: "crittografia-dati-cloud"
date: 2026-07-28T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Cloud
tags:
    - Cloud
    - Cryptography
    - KMS
keywords:
    - encryption at rest
    - encryption in transit
    - BYOK
    - crittografia cloud
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS — Data protection"
    description: "Overview of encryption services and options on AWS."
    website: https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/data-protection.html
  - title: "Google Cloud — Encryption at rest"
    description: "How GCP encrypts data at rest by default and how its key hierarchy works."
    website: https://cloud.google.com/docs/security/encryption/default-encryption
---

## Why it matters

Encryption is the last safety net: when identity, networking and configuration have all
failed and an attacker gets their hands on your data, encryption decides whether they walk away with information or
noise. In the cloud it is almost always available, often enabled by default, and costs little to nothing in
performance thanks to hardware acceleration. The question is no longer "should we encrypt?", but **where, how,
and above all who holds the keys**.

## Two fronts: at rest and in transit

```mermaid
flowchart LR
    subgraph REST["At rest"]
        DB[("Disk / DB / storage")]
        DB -.encrypted with.-> K1["Key from KMS"]
    end
    subgraph TRANSIT["In transit"]
        C["Client"] -->|TLS| S["Service"]
    end
    style K1 fill:#fde2e4,stroke:#e63946
```

- **At rest**: disks, databases, object storage, backups, snapshots. This builds on
  [KMS envelope encryption]({{< relref "post/gestione-segreti-e-kms" >}}) covered earlier: data is
  encrypted with data keys, and data keys are encrypted with the master key.
- **In transit**: every byte moving across a network, protected by **TLS**. That applies not only to the public internet,
  but also *inside* your cloud network: between services, to the database, between microservices. "Private network"
  does not mean "trusted network".

## Who holds the keys: where real control lives

Whoever controls the key controls the data. The options, from most convenient to most tightly controlled:

```text {hl_lines=[3]}
Chiavi gestite dal provider   → comode, zero gestione, il provider può tecnicamente accedervi
Chiavi gestite da te nel KMS  → tu decidi rotazione, revoca e policy d'uso (raccomandato)
BYOK (bring your own key)     → importi la tua chiave nel KMS del provider
HYOK / external key           → la chiave resta fuori dal cloud, sotto il tuo controllo totale
```

For most workloads, **customer-managed keys inside the provider's KMS** are the right balance:
you control policies, rotation and revocation (disabling the key blocks any new decryption, a
powerful kill switch; anything that already holds a data key in memory, such as a mounted disk, keeps working until it
drops it), without the operational burden of running your own hardware. BYOK and external
keys are for stricter compliance or data-sovereignty requirements.

## Encryption does not replace access control

A common misconception: "the data is encrypted, so it is safe." Encryption at rest protects
against someone stealing the *physical medium* or a backup, not against someone who has IAM permissions to read the data
*through the service*, because for them decryption happens transparently. An encrypted bucket that is public
is still a data breach. Encryption *complements* access control; it does not replace it.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the provider enables encryption at rest by default and manages the keys for me, why should I complicate my life with my own KMS keys? The data is already encrypted.</summary>
<p>Because "encrypted with provider-managed keys" and "encrypted with your own keys" protect against different threats, and
the difference matters in the exact scenarios that keep you up at night. With provider-managed keys
you get baseline protection (if someone steals a physical drive from the data center, they get noise), which is already
better than nothing. What you do not get are three things. First, <em>revocation control</em>: with your own key,
in the event of an incident or suspicion, you can revoke it and block any new decryption by anyone,
including compromised applications that had permissions. That is an emergency kill switch that provider-managed keys
do not give you. Second, <em>separation of duties</em>: with your own keys, accessing data
requires both permission on the service and permission on the KMS key, two distinct IAM checks that
you can assign to different roles, so no single identity can decrypt everything on its own. Third,
<em>third-party assurance and compliance</em>: many regulatory and contractual requirements state that the
customer, not the provider, must control the keys; with your own keys you get key-usage logs, explicit
policies and the ability to prove who can decrypt what. As for "complicating my life": managing a
key in the provider's KMS takes a few clicks or a few lines of IaC. You are not babysitting hardware,
you are just shifting logical ownership of the key from the provider to yourself. The cost is minimal, and the control
you gain is substantial. Provider-managed keys are fine for low-risk data; for anything that
matters, your own keys are the sensible standard.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Encrypting at rest and in transit is the final safety net, but real control lives in the keys:
managing them yourself in KMS gives you revocation, separation of duties and compliance, while encryption remains
a complement to, never a replacement for, access control. The service where these principles most often
collide with real-world incidents is object storage, the infamous buckets. That is the
next chapter, [object storage security]({{< relref "post/sicurezza-storage-oggetti" >}}).
