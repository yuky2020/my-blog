---
title: "Secrets in Kubernetes without tears"
description: "Kubernetes Secrets are just base64, not encrypted: handy but fragile if used badly. etcd encryption at rest, External Secrets Operator towards a vault, Sealed Secrets for GitOps and CSI drivers that mount secrets at runtime. How to manage secrets in the cluster without committing them."
slug: "secrets-in-kubernetes"
date: 2026-07-28T09:00:00+02:00
lastmod: 2026-07-28T09:00:00+02:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Kubernetes
    - Secrets
keywords:
    - Kubernetes secrets
    - External Secrets Operator
    - Sealed Secrets
    - etcd encryption
    - CSI secrets
image: "cover-en.jpg"
toc: true
links:
  - title: "Kubernetes — Secrets"
    description: "The official documentation on Secrets and their limits."
    website: https://kubernetes.io/docs/concepts/configuration/secret/
  - title: "External Secrets Operator"
    description: "Syncs secrets from an external vault into cluster Secrets."
    website: https://external-secrets.io/
---

## Why it matters

We've learned never to put [secrets in code]({{< relref "post/gestione-dei-segreti" >}}).
In the cluster the problem comes back with a specific trap: **Kubernetes Secrets are
base64 encoded, not encrypted**. Anyone who reads the Secret object, or gets into etcd, reads them in clear with one
command. They're handy for *delivering* a secret to a pod, but terrible as a *store*. This chapter
is how to use them well without fooling yourself.

## base64 is not encryption

```text {hl_lines=[3]}
kubectl get secret db-pass -o jsonpath='{.data.password}' | base64 -d
# → prints the password in clear.
# base64 is an ENCODING, not protection: reversible by anyone, no key needed.
```

Two immediate consequences: **encrypt etcd at rest** (encryption-at-rest, ideally with an external
KMS), because otherwise whoever copies etcd has all the secrets; and **restrict with RBAC** who can
read Secrets, because the `get secrets` permission amounts to having those secrets.

## The GitOps problem

GitOps wants *everything* in git, including the Secret configuration. But committing a Secret, even in
base64, means committing the secret in clear into the history. Two opposite solutions:

```mermaid
flowchart TD
    subgraph A[External Secrets Operator]
        G1[Git: only a<br/>REFERENCE to the secret] --> ESO[Operator]
        V[(Vault / cloud<br/>secret manager)] --> ESO
        ESO -->|creates/syncs| S1[Secret in the cluster]
    end
    subgraph B[Sealed Secrets]
        G2[Git: ENCRYPTED<br/>secret, safe to<br/>commit] --> CTRL[Controller]
        CTRL -->|decrypts with a key<br/>held only in the cluster| S2[Secret in the cluster]
    end
    style V fill:#fde2e4,stroke:#e63946
```

- **External Secrets Operator**: the source of truth stays an [external vault]({{< relref "post/gestione-dei-segreti" >}});
  git only holds a *reference*. The operator syncs. The secret never touches git.
- **Sealed Secrets**: the secret is *encrypted* with a public key; the ciphertext is safe to
  commit because only the controller in the cluster has the private key to decrypt it.

## Mounting without exposing

The way the secret reaches the container matters. Environment variables are convenient but leak
easily (they show up in dumps, in error logs, in process introspection). Mounting secrets
as **files** is safer, and the **CSI Secrets Store drivers** go one step further: they mount the secret
from the external vault straight into the pod filesystem at runtime, without even creating a persistent
Secret object. The secret only exists as long as the pod lives.

## Rotation and short lifetimes

What applied to application secrets applies here: **dynamic and short-lived** beats static and
rotated by hand. The External Secrets Operator can re-sync periodically; vaults can
issue ephemeral credentials. And the natural destination is not handing out a shared secret at all, but
giving each workload an *identity* from which credentials are derived: the topic of the next chapter.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I encrypt etcd at rest and tighten RBAC, aren't native Kubernetes Secrets safe enough already? Why add the complexity of external vaults and operators?</summary>
<p>Encrypting etcd and tightening RBAC are necessary and should be done anyway, but they solve only part of the
problem, and the part they leave open is often where secrets actually leak. What they cover:
someone who steals a copy of etcd can't read the secrets (encryption at rest), and someone without permissions can't run
<code>get secrets</code> (RBAC). What they <em>don't</em> cover: first, the life cycle. A native Secret is
static: you create it once and it stays there until someone rotates it by hand, which in practice never
happens; there's no automatic rotation, no expiry, a leaked secret is good until someone
notices. An external vault offers short-lived dynamic credentials, so the value of a theft collapses.
Second, the trust perimeter. With native Secrets, your source of truth for secrets is the
cluster itself: whoever compromises the cluster, or one of its admins, has all the secrets. With an
external vault the cluster is just a consumer, the vault applies its own access and audit policies, and
you can revoke the cluster's access without touching the secrets. Third, fragmentation. Without a vault,
every cluster has its own disconnected Secrets; with a vault you get central management, a single audit of
who read what, and the same credential not duplicated in ten places. Fourth, GitOps: native
Secrets force you to choose between not putting secrets in git (and losing reproducibility) or
committing them in base64 (and burning them); External Secrets and Sealed Secrets solve exactly this. I'm
not saying you always need the whole kit: for a small cluster, native Secrets + encrypted
etcd + tight RBAC are an honest starting point. But the complexity of a vault isn't paid for on
a whim: it buys rotation, short lifetimes, centralisation and audit, which are exactly the properties that
turn "the secret is protected if nobody makes a mistake" into "the secret is worth little even if something goes
wrong". The question to ask yourself is how much the things those secrets protect are worth.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Kubernetes Secrets are a delivery mechanism, not a safe: base64 is not encryption,
so you need encrypted etcd and tight RBAC, and for GitOps either an external vault (External Secrets) or
encryption (Sealed Secrets), mounting at runtime via CSI when possible. The next step is to stop
handing out shared secrets and give each workload its own verifiable identity, from which everything
else follows. That's workload identity in the pipeline and in the cluster, next chapter.
