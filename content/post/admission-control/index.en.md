---
title: "Admission control: the cluster bouncer"
description: "Admission control is the last place to say 'no' before a pod starts. Validating and mutating requests at the API server lets you reject unsigned images, privileged containers, and out-of-policy configs. Kyverno and OPA Gatekeeper as the cluster PEP."
slug: "admission-control"
date: 2026-07-14T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Kubernetes
    - Admission Control
keywords:
    - admission control
    - Kyverno
    - OPA Gatekeeper
    - validating webhook
    - policy enforcement
image: "cover-en.jpg"
toc: true
links:
  - title: "Kubernetes — Admission Controllers"
    description: "How admission controllers and webhooks work."
    website: https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/
  - title: "Kyverno"
    description: "Kubernetes-native policy engine with no dedicated language to learn."
    website: https://kyverno.io/
---

## Why it matters

[Hardening]({{< relref "post/kubernetes-hardening" >}}) defines *how* a pod should run. But who stops someone from applying a manifest that breaks those rules anyway? **Admission control** is the answer: the point along the path of every API server request where an object can be *rejected* or *modified* **before** it gets persisted and scheduled. It is the last gate, and the most effective one, because it acts on *everything* entering the cluster, regardless of where it came from.

## Where it fits

```mermaid
flowchart LR
    U[kubectl / CI / operator] -->|create pod| API[API server]
    API --> AUTH[AuthN/AuthZ<br/>RBAC]
    AUTH --> MUT[Mutating<br/>webhook]
    MUT --> VAL[Validating<br/>webhook<br/>= PEP]
    VAL -->|compliant| ETCD[(etcd → scheduled)]
    VAL -.non-compliant.-> REJ[REJECTED<br/>with reason]
    style VAL fill:#fde2e4,stroke:#e63946
```

After authentication and RBAC, the request goes through two kinds of webhooks:

- **Mutating**: *modifies* the object. For example, automatically injects a safe security context, adds labels, or sets default resource limits.
- **Validating**: *accepts or rejects*. This is the cluster's [PEP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}): it evaluates the object against policy and, if it violates it, blocks it with a message.

## What gets enforced here

Admission control is where the promises of earlier chapters become real enforcement:

```text {hl_lines=[1,2,3]}
Rifiuta se:
  - immagine NON firmata da identità attesa   (verifica Sigstore/cosign)
  - immagine con CVE critici o senza SBOM
  - container privilegiato / runAsRoot / hostPath pericolosi
  - manca il limite di risorse, usa tag :latest, namespace sbagliato
Muta per imposizione:
  - aggiungi securityContext sicuro di default, label owner
```

Signature verification is the clearest example: [signing]({{< relref "post/firma-artefatti-sigstore" >}}) only becomes an *access control* when a validating webhook checks the signature and rejects anything that does not come from the expected identity. Without admission control, signing is just theatre.

## Kyverno and OPA Gatekeeper

Two approaches to the same PEP role:

- **Kyverno**: policies are Kubernetes resources in YAML, native for anyone already used to manifests. No new language to learn, and it also handles mutation and resource generation.
- **OPA Gatekeeper**: brings [OPA and Rego]({{< relref "post/policy-as-code-pipeline" >}}) into the cluster. More powerful and expressive, at the cost of learning Rego, with the upside of sharing the *same* policy language between pipeline and cluster.

For simple rules, you do not even need to install anything today: Kubernetes ships with **ValidatingAdmissionPolicy**, written in CEL and evaluated by the API server itself, with no webhooks.

## Pipeline and cluster: two nets, not one

Admission control and pipeline checks reinforce each other. The pipeline catches issues early and gives feedback to the developer (shift-left); admission control catches *everything* that reaches the API, including whatever bypasses the pipeline: a manual `kubectl apply`, an operator, an attacker with credentials. Doing both gives you early feedback **and** enforcement that is much harder to get around.

Not impossible, though. A webhook with `failurePolicy: Ignore` lets everything through when it is down, anyone who can edit webhooks can disable them, and static pods read from the node's disk start without asking the API server for permission.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I already check everything in the pipeline (image scanning, signing, Rego policies), why add admission control in the cluster? Isn't that checking the same thing twice?</summary>
<p>It is checking the same <em>rule</em> in two places with different guarantees, and the whole difference lies in what each place can guarantee. As a sole control, the pipeline has one fatal assumption: that everything reaching the cluster went <em>through</em> the pipeline. In reality, it does not. An operator during an incident runs a manual <code>kubectl apply</code> to "fix it on the fly"; an operator or controller creates pods dynamically without touching any CI; a third-party Helm chart installs resources your pipeline has never seen; an attacker with valid credentials talks straight to the API server. None of these paths touch the pipeline. Everything the pipeline checks becomes irrelevant for any object coming in through another door. Admission control closes that gap: it sits on the API server, so it sees <em>every</em> create or update request from any source and enforces policy right there, at the one bottleneck nobody can bypass without compromising the API itself. That does not make the pipeline pointless; the two have complementary jobs. The pipeline is fast, gives line-by-line feedback on the pull request, and fails the build while context is fresh: it is prevention and teaching (shift-left). Admission control is late and silent for the developer, yet <em>unbypassable</em>: it is enforcement. The right model is one rule ("signed images only") expressed once and enforced in two places: in the pipeline to stop bad changes early and cleanly, and at admission to stop them anyway. Drop the pipeline and you get enforcement with no early feedback; drop admission control and you get feedback with Swiss-cheese enforcement. You want both because they defend against different failures.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Admission control is the cluster bouncer: mutating webhooks that enforce safe defaults, validating webhooks that reject anything out of policy (unsigned images, privileged containers, non-compliant configs). It is where signing and policy turn into unbypassable enforcement alongside the pipeline. Still, every control covered so far is *preventive*: it acts before code runs. Something will slip through anyway, and when it does you need to see and react to what happens *while* it is happening. That is runtime security, the next chapter.
