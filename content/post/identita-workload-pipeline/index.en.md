---
title: "Workload identity: from code to cloud"
description: "The safest way to manage a secret is not to have one. Workload identity replaces static keys with credentials derived from who the service is, attested by the platform: ServiceAccount, workload identity federation, SPIFFE. No secrets to steal, from pipeline to runtime."
slug: "identita-workload-pipeline"
date: 2026-08-04T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Identity
    - Zero Trust
keywords:
    - workload identity
    - SPIFFE
    - OIDC federation
    - ServiceAccount
    - keyless
image: "cover-en.jpg"
toc: true
links:
  - title: "SPIFFE"
    description: "The open standard for workload identity."
    website: https://spiffe.io/
  - title: "Workload Identity Federation"
    description: "Federating workload identities to cloud providers without keys."
    website: https://cloud.google.com/iam/docs/workload-identity-federation
---

## Why it matters

The chapter on [secrets in Kubernetes]({{< relref "post/secrets-in-kubernetes" >}}) ended with a radical
idea: the safest way to manage a secret is **not to have one**. Instead of handing a service a static key,
which has to be guarded, rotated, and which if leaked stays good until you revoke it, you give it an
**identity**, and credentials are *derived* from that identity, attested by the platform and short-lived.
It's the same principle as keyless signing with [Sigstore]({{< relref "post/firma-artefatti-sigstore" >}})
and the Zero Trust identity of [SPIFFE/SPIRE]({{< relref "post/spiffe-e-spire" >}}), carried across the
whole DevSecOps cycle.

## The "secret zero" problem

Every static key scheme has the same recursion: to protect the secret you need another secret. Workload
identity breaks the chain by anchoring to something the *platform testifies to*.

```mermaid
flowchart LR
    W[Workload<br/>pod / CI job] -->|"I am SA X<br/>in namespace Y"| P[Platform<br/>attests the identity]
    P -->|signed<br/>OIDC token| ID[Proven identity]
    ID -->|exchanges with| C[Cloud / Vault<br/>IAM]
    C -->|TEMPORARY<br/>short-lived credentials| W
    style C fill:#fde2e4,stroke:#e63946
```

The workload presents no key: it proves *who it is* (the ServiceAccount, proven by the cluster) and gets
temporary credentials in return. There's no long-lived secret to steal, because it doesn't exist.

## In the pipeline: OIDC federation

We've already met it talking about the [CI/CD pipeline]({{< relref "post/sicurezza-pipeline-ci-cd" >}}):
**workload identity federation** lets CI authenticate to the cloud *without* static keys in its secrets.
The pipeline presents an OIDC token proving "I am the build of repo X on branch main"; the cloud,
configured to trust that issuer and that precise identity, issues temporary credentials valid for the job.

```text {hl_lines=[2,3]}
Before:  static AWS_SECRET_KEY in the CI secrets  → if it leaks, access forever
After:   OIDC, sub = "repo:org/app:ref:refs/heads/main"          → credentials valid ~1h, tied to the job
```

## At runtime: from ServiceAccount to cloud

Same logic inside the cluster: a pod has a **ServiceAccount**, whose token (projected, short-lived) the
cluster signs. That token is federated to the cloud (IAM Roles for Service Accounts, Workload Identity,
Managed Identity) to obtain temporary cloud credentials, or to a vault for application secrets. For
**service-to-service** identity, SPIFFE/SPIRE issues short-lived SVIDs for mTLS, as seen in the Zero Trust
series.

## Why it is the natural destination

Workload identity closes the loop of [least privilege and JIT]({{< relref "post/least-privilege-e-jit" >}}):
each component has exactly the access its identity allows, for as long as it's needed, with no permanent
credentials. It's the end of the hunt for static secrets: it's no longer about *protecting* a thousand keys
but about *eliminating* them, replacing them with verifiable identities and ephemeral credentials. It's also
the most direct link between DevSecOps and Zero Trust.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if credentials are derived from the identity "attested by the platform", haven't we just made the platform (the cluster, the OIDC provider) the one secret that, if compromised, gives access to everything?</summary>
<p>You've found where the trust is concentrated, and it's right to look at it, but the fair comparison is
not "identity versus no risk", it's "identity versus a thousand scattered static keys", and on that
comparison identity wins clearly, for concrete reasons. First, the surface. With static keys you have N
long-lived secrets in N places: config files, environment variables, CI secrets, backups, laptops,
forgotten wikis. Each one is an independent leak point, and statistically some will leak: most cloud
breaches start exactly from a key that ended up where it shouldn't. With workload identity those secrets
<em>don't exist</em>: there's nothing to leak in N places, there's one attestation mechanism in one place.
You've reduced N fragile points to one, designed from the start to be protected. Second, the nature of that
point. Compromising "the platform" is not like stealing a string: it requires compromising the cluster's
control plane or the provider's OIDC signing system, components that are isolated, monitored and hardened,
and it's a security problem <em>you have anyway</em>, keys or no keys: if an attacker controls your cluster,
you've already lost, however you manage secrets. Identity doesn't create that risk, it just makes it the
only one that counts, instead of adding it to the thousand risks of the keys. Third, time and
verifiability. Derived credentials are ephemeral: even in the worst case a captured credential is good for
minutes, not months, and the attestation window is bound to a precise identity ("that repo, that branch",
"that SA, that namespace"), not to "whoever holds the key". And every token exchange is traceable and
centrally revocable: you can strip an identity of access instantly, which is impossible with a static key
already copied elsewhere. So yes, trust is concentrated, but on something small, defensible, monitored and
ephemeral, taken away from something widespread, fragile and permanent. Concentrating trust where you can
defend it is a security strategy, not a flaw: it's the same reason you put valuables in a safe instead of
under a thousand doormats.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Workload identity replaces static keys with ephemeral credentials derived from who the service is, attested
by the platform: OIDC federation in the pipeline, ServiceAccount and SPIFFE at runtime. The safest secret is
the one that doesn't exist. With this we close the build and runtime controls; what's left is the *operate*
part, where software lives over time and vulnerabilities surface after release. We start with keeping what
runs up to date: patches and dependencies, the next chapter.
