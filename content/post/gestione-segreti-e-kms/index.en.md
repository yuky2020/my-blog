---
title: "Secrets management and KMS"
description: "Database passwords, third-party tokens, certificates: some secrets are always unavoidable. Keeping them in plain text in code or environment variables is a classic mistake. Secrets managers store them encrypted, versioned and rotatable, while the KMS manages the encryption keys with envelope encryption. How they work and why."
slug: "gestione-segreti-e-kms"
date: 2026-07-21T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Cloud
tags:
    - Cloud
    - Secrets
    - KMS
keywords:
    - secrets manager
    - KMS
    - envelope encryption
    - rotazione segreti
image: "cover-en.jpg"
math: true
toc: true
links:
  - title: "AWS KMS — Developer Guide"
    description: "How the key management service and envelope encryption work."
    website: https://docs.aws.amazon.com/kms/latest/developerguide/
  - title: "HashiCorp Vault"
    description: "Open source secrets manager, multi-cloud and on-premise."
    website: https://developer.hashicorp.com/vault/docs
---

## Why it matters

[Workload identity]({{< relref "post/identita-dei-workload" >}}) gets rid of cloud keys, but you are
still left with the secrets the cloud doesn't manage for you: the database password, the payment API
token, a partner's key, a private certificate. Putting them in plain text in code, in a committed `.env`
file, or in an environment variable readable by anyone who inspects the process is a classic and
devastating mistake. You need two distinct but connected tools: a **secrets manager** to keep the
secrets, and a **KMS** to manage the keys that encrypt them.

## Secrets manager: the vault

A secrets manager (AWS Secrets Manager, Azure Key Vault, GCP Secret Manager, HashiCorp Vault) stores
secrets **encrypted at rest**, exposes them only to identities authorised through IAM, keeps their
**versions** and can **rotate** them automatically.

```mermaid
flowchart LR
    APP[Application] -->|"asks for the secret<br/>(authenticated via IAM)"| SM[Secrets Manager]
    SM -->|"decrypted secret<br/>in memory, on demand"| APP
    SM -.encrypts/decrypts with.-> KMS[(KMS)]
    style SM fill:#fde2e4,stroke:#e63946
```

The value no longer lives in the code: the application asks for it at runtime, authenticating with its
workload identity. So you can change the secret without redeploying the app, and every access is logged.

## KMS and envelope encryption

The KMS (Key Management Service) doesn't store your data: it manages the **keys**. The central mechanism
is **envelope encryption**: instead of encrypting gigabytes of data with the master key (which never
leaves the KMS), you generate a throwaway **data key**, encrypt the data with it, and store only the data
key, itself encrypted by the master key.

```text {hl_lines=[2,4]}
1. KMS generates a Data Key  → in plaintext (DK) + encrypted by the master (DK_enc)
2. You encrypt the data with DK  → then you WIPE DK from memory
3. You store next to the data:   DK_enc  (the encrypted data key)
4. To decrypt: send DK_enc to KMS → it returns DK → decrypt → discard DK
```

Formally, with data $D$, data key $K$ and master key $M$:

$$ C = \text{Enc}_K(D), \qquad K_{enc} = \text{Enc}_M(K) $$

you store the pair $(C, K_{enc})$ and the master $M$ always stays inside the KMS. The benefit: the master
key, the most precious one, never gets out and never touches the data; revoking it blocks new decryptions
within moments, while rotating it applies to new data and doesn't re-encrypt the old; and permissions to
use the keys go through IAM, so you can say *who* may decrypt *what* without ever handing anyone the key.

## Rotation: the secret that changes

A secret that never changes is a secret that, if it leaks, stays valid forever. Periodic **rotation**,
automatic where possible, limits the exposure window. Modern secrets managers rotate database credentials
by generating the new one and updating both the database and the secret in a coordinated way, with no
downtime.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the application has to read the secret in plain text to use it anyway, and an attacker who compromises the app can read it from memory, what is all the secrets manager and KMS infrastructure for?</summary>
<p>It is for a great deal, because it completely changes the <em>surface</em> and the <em>duration</em>
of the exposure, even though it's true that no system can hide a secret from the application that has to
use it. Without a secrets manager, the secret is exposed <em>everywhere and always</em>: in the source
code (therefore in Git, in the history, in every clone, in every fork), in configuration files, in
container images, in backups, in deployment logs. An attacker doesn't need to compromise the running
app: finding the repository, a backup or an image is enough. With a secrets manager, the secret exists in
plain text only <em>in memory, in the live process, for as long as it's used</em>: to steal it you have
to compromise that specific process at that moment, which is enormously harder than finding a string in a
file. You also get three things a plaintext secret doesn't give you: <em>auditing</em> (you know who read
the secret and when, so anomalous access shows up), <em>rotation</em> (if you suspect a leak, you change
the secret in one place and every app picks up the new one, with no redeployment), and <em>access
control</em> (only identities authorised through IAM can read it, not "anyone with access to the
filesystem"). For KMS the point is even sharper: the master key <em>never</em> enters the application's
memory. The app sends the encrypted data key to the KMS and gets the plaintext one back, but the master
stays in the provider's hardware module, out of reach even if the app is completely compromised. Perfect
security doesn't exist; shrinking exposure from "always, in a thousand places" to "only in memory, at the
moment of use, logged and revocable" is exactly the work that counts.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Unavoidable secrets go into a secrets manager, encrypted, versioned, rotatable and served at runtime to
the authorised identity, and the KMS manages the keys with envelope encryption, keeping the master safe at
all times. This encryption mechanism isn't only about secrets: it's the basis for protecting *all* data at
rest and in transit. That's the topic of [data encryption in the
cloud]({{< relref "post/crittografia-dati-cloud" >}}), the next chapter.
