---
title: "SPIFFE and SPIRE: giving every workload an identity"
description: "If services must authenticate with certificates, someone has to issue them securely and automatically. SPIFFE standardises workload identity, SPIRE issues it without pre-shared secrets, solving the bootstrap problem."
slug: "spiffe-e-spire"
date: 2026-08-04T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Identity
    - Network Security
keywords:
    - SPIFFE
    - SPIRE
    - SVID
    - workload identity
    - attestazione
image: "cover-en.jpg"
toc: true
links:
  - title: "SPIFFE"
    description: "The open standard for workload identity."
    website: https://spiffe.io/
  - title: "SPIRE"
    description: "The reference implementation of SPIFFE: it issues and rotates identities."
    website: https://spiffe.io/docs/latest/spire-about/
---

## Why it matters

In the previous chapter we established that every workload needs a cryptographic identity
for [mTLS]({{< relref "post/identita-dei-workload-mtls" >}}). But right away comes the hardest
problem of all machine-to-machine identity: the **bootstrap of trust**. How does a
freshly started service get its first certificate securely, without a pre-shared
secret that would in turn need protecting? SPIFFE and SPIRE solve exactly this: one
standardises *what* a workload's identity is, the other *issues* it without the chicken-and-egg
problem.

## SPIFFE: the identity standard

**SPIFFE (Secure Production Identity Framework For Everyone)** defines a universal format for
a workload's identity: the **SPIFFE ID**, a URI that describes *who* the service is,
regardless of where it runs.

```text
spiffe://azienda.it/ns/pagamenti/sa/servizio-ordini
         └─ trust domain ─┘ └──────── workload path ──────┘
```

This identity is wrapped in a verifiable document, the **SVID (SPIFFE Verifiable
Identity Document)**, typically an **X.509 certificate** (usable directly in mTLS) or a JWT.
The advantage of the standard: different services, meshes and tools speak the same identity language.

## SPIRE: issuing without pre-shared secrets

**SPIRE** is the implementation that issues SVIDs. Its heart is **attestation**: instead of giving
every service an initial secret (which would have to be kept safe, becoming the new target), SPIRE
**checks observable properties** of the workload and the platform to decide who gets which
identity.

```mermaid
flowchart TD
    W[Workload] -->|"I ask for my identity"| A[SPIRE Agent<br/>on the node]
    A -->|attests: which process,<br/>which pod, which node| S[SPIRE Server]
    N[Node attestation:<br/>cloud, k8s, TPM] --> S
    S -->|checks against the<br/>registration entries| S
    S -->|issues SVID<br/>short-lived certificate| A
    A --> W
    style S fill:#fde2e4,stroke:#e63946
```

- **Node attestation**: SPIRE proves *which node* the agent runs on (cloud node identity, Kubernetes
  token, TPM).
- **Workload attestation**: the agent proves *which process/pod* is asking for the identity (selectors
  such as the process UID, the pod labels).

The workload presents no secret: the platform itself testifies to who it is. Trust is
anchored to verifiable properties, not to a key that someone has to deliver first.

## The bootstrap problem, solved

```text {hl_lines=[3,4]}
# turtles all the way down: how do you authenticate the first secret?
API key / static cert →  you need a secret to get the secret (recursion)
SPIFFE/SPIRE          →  attestation of platform properties
                         (no initial secret to protect)
```

This is the conceptual contribution: eliminating "secret zero". Initial trust doesn't rest on
a delivered credential, but on what the platform can **attest** about the workload, the same
principle as [device attestation]({{< relref "post/device-trust-e-posture" >}}) via TPM,
applied to services.

## Automatic rotation

SVIDs are short-lived and SPIRE **rotates** them continuously, transparently to the workload. This makes
practical what the mTLS chapter asked for: short-lived certificates without manual management. A
stolen SVID is good at most for its lifetime, one hour with the default settings, not forever.

## Lab

With SPIRE in a test cluster:

1. Start SPIRE Server and a SPIRE Agent on a node.
2. Create a *registration entry* that binds a SPIFFE ID to workload selectors (e.g. a certain
   pod label or UID).
3. Start a matching workload and check that it receives an SVID (X.509) via the Workload API.
4. Use two SVIDs to establish an mTLS connection between two services and watch the automatic
   rotation of the certificates.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> attestation relies on selectors like "this pod has this label"; what stops an attacker from starting a pod with the right label and stealing the identity?</summary>
<p>That's the right question, and the robustness of attestation lies in <em>combining</em> multiple selectors and
rooting them as low as possible. A single pod label would be weak, exactly: anyone who can
create pods in that namespace could imitate it. That's why SPIRE composes the attestation of the
<em>node</em> (proven by something the attacker can't forge: the cloud instance identity, a
kubelet token, a TPM) with that of the <em>workload</em> (multiple selectors: service account,
namespace, image, process UID). The identity is issued only if <em>all</em> of them match, and
many selectors depend on privileges the attacker doesn't have in the right namespace on the right node. The
security is never better than the underlying platform (if someone controls the orchestrator,
they control the identities), but this brings the problem back to the platform's access control, where
it belongs, instead of hiding it behind an equally stealable pre-shared secret. Attestation
moves the target from "a secret string" to "the integrity of the platform", which is much harder
to forge and much easier to monitor.</p>
</details>
{{< /rawhtml >}}

## Conclusion

SPIFFE gives a universal format to workload identity (the SPIFFE ID, wrapped in an SVID);
SPIRE issues it through attestation, eliminating "secret zero" and rotating certificates
automatically. It's the infrastructure that makes mTLS practical at scale. But asking every service to
manage SVIDs and mTLS in its own code is too much: you need a layer that does it for everyone. That's the
service mesh, the next chapter.
