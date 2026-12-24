---
title: "Managing secrets: never in the code"
description: "API keys, passwords and tokens in the repository are the most banal and most common data leak. Secret scanning, secret managers, short-lived dynamic secrets: how to get secrets out of the code and limit the damage when one leaks anyway."
slug: "gestione-dei-segreti"
date: 2026-04-07T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Secrets
    - Vault
keywords:
    - secret management
    - secret scanning
    - HashiCorp Vault
    - segreti dinamici
    - gitleaks
image: "cover-en.jpg"
toc: true
links:
  - title: "HashiCorp Vault"
    description: "Centralised management of static and dynamic secrets."
    website: https://www.vaultproject.io/
  - title: "gitleaks"
    description: "Open source scanner to find secrets in code and history."
    website: https://github.com/gitleaks/gitleaks
---

## Why it matters

[Threat modeling]({{< relref "post/threat-modeling-nel-ciclo" >}}) identifies where data
crosses trust boundaries; **secrets** (keys, tokens, passwords) are exactly what
protects those boundaries. Leaving them in the code is the most banal and widespread mistake: an AWS key in
a commit, a token in a versioned `.env` file, and even a private repository becomes a time
bomb. It is the first concrete defect to remove from the development flow.

## The problem of Git history

The worst trap: removing a secret with a later commit **does not delete it**. It stays
in the whole history, recoverable by anyone with access to the repository.

```text {hl_lines=[3]}
git add config.py        # contains AWS_SECRET=...
git commit -m "config"   # the secret is now IN the history, for ever
git rm config.py         # removes it from HEAD, NOT from the history
# → the secret must be considered COMPROMISED: rotate it now
```

Golden rule: **a committed secret is a burnt secret**. Removing it is not enough, it must be *rotated*
(invalidated and regenerated). Cleaning up the history (with tools like `git filter-repo`) is for
not repeating the incident, not for "undoing" it.

## The three levels of defence

```mermaid
flowchart TD
    A[1. Prevention<br/>secret scanning<br/>pre-commit] --> B[2. Centralisation<br/>secret manager<br/>no secrets in the code]
    B --> C[3. Damage limitation<br/>short-lived<br/>dynamic secrets]
    style C fill:#fde2e4,stroke:#e63946
```

1. **Prevention**: a scanner (gitleaks, trufflehog) as a pre-commit hook and in the pipeline
   blocks the secret *before* it enters the history.
2. **Centralisation**: a **secret manager** (Vault, AWS Secrets Manager, Google Secret Manager) holds the
   secrets; the application fetches them at runtime with its own identity, it does not carry them in the code.
3. **Damage limitation**: **dynamic secrets**, credentials generated on demand and valid
   for a few minutes, make a leaked secret worth almost nothing, because it expires at once.

## Dynamic secrets: the step change

A static secret lives for months: if it leaks, the attacker has months. Vault can instead generate on the
fly a database credential valid for one hour, bound to the service that asked for it. The theft
becomes a window of minutes, not permanent access. It is the same principle as the short-lived
certificates we will see for [workload identity]({{< relref "post/identita-dei-workload-mtls" >}}):
reduce the value over time of every credential.

## In the workflow

- **Pre-commit**: a local hook that rejects a commit containing a secret.
- **CI**: scanning of the diff and, periodically, of the whole history.
- **Runtime**: the app asks the manager for the secret with its own identity; no secrets in the container
  image or in hand-written environment variables.
- **Rotation**: automatic and regular, not "when we remember".

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if the app fetches secrets from Vault, it still needs a credential to authenticate to Vault. Haven't we just moved the problem?</summary>
<p>That's the right question, and it is the classic "secret zero problem", the same one SPIFFE/SPIRE solves
for workloads. Yes, you need an initial credential to talk to Vault, but you have moved it from "a thousand
secrets scattered across a thousand repositories and config files" to "a single bootstrap point, designed
to be protected". And that bootstrap need not itself be a static secret written somewhere:
Vault's auth methods exploit an identity that the platform <em>attests</em>, not a string
handed over. In Kubernetes the app authenticates with its ServiceAccount token, which the cluster issues and
verifies; in the cloud with the instance identity (IAM role, managed identity), proven by the provider; with
SPIFFE, with the SVID issued by attestation. In all cases initial trust rests on something that
the environment testifies ("you are pod X in namespace Y on node Z"), not on a key that someone has to
guard first. The problem is not "moved" around in a circle: it is reduced from N fragile secrets to a single
point rooted in the platform's identity, far more defensible and monitorable.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Secrets never go in the code: you prevent with scanning, centralise with a secret
manager, limit the damage with short-lived dynamic secrets. And a committed secret is a secret
to rotate, not to hide. With secrets out of the code, we can look at the code itself:
the first automated check that inspects it as it is written is static analysis, next
chapter.
