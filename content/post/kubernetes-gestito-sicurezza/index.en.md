---
title: "Securing managed Kubernetes"
description: "EKS, AKS and GKE take the burden of running the control plane off you, but cluster security is mostly still yours: RBAC, pod identity towards the cloud, network policies, image checks and admission control. Where the provider's responsibility ends in managed Kubernetes and which controls really matter."
slug: "kubernetes-gestito-sicurezza"
date: 2026-09-29T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Cloud
tags:
    - Cloud
    - Kubernetes
    - Container
keywords:
    - kubernetes security
    - EKS AKS GKE
    - RBAC kubernetes
    - network policy
image: "cover-en.jpg"
toc: true
links:
  - title: "Kubernetes — Security concepts"
    description: "The official documentation on Kubernetes security."
    website: https://kubernetes.io/docs/concepts/security/
  - title: "CIS Kubernetes Benchmark"
    description: "Secure configuration benchmark for Kubernetes clusters."
    website: https://www.cisecurity.org/benchmark/kubernetes
---

## Why it matters

Managed Kubernetes (EKS, AKS, GKE) applies the [shared responsibility
model]({{< relref "post/modello-responsabilita-condivisa" >}}) at a new level: the provider
runs and protects the **control plane** (the API server, etcd, upgrades), taking a huge weight
off you. The **nodes** are a middle ground: often the provider prepares the image, but kicking off the update is up to
you, except in fully automatic modes. But everything that runs *inside* the cluster (workloads, permissions, networking between pods, the
images you run) remains your responsibility. And Kubernetes has a vast configuration surface,
where defaults are often permissive.

## The controls that matter

```mermaid
flowchart TD
    subgraph CLUSTER["Inside the cluster (yours)"]
        RBAC[RBAC: who can do what<br/>on the Kubernetes API]
        WI[Pod identity<br/>towards the cloud]
        NP[Network policies:<br/>who talks to whom]
        ADM[Admission control:<br/>what can be scheduled]
    end
    PROVIDER[Provider: control plane and its patches] -.manages.-> CLUSTER
    style RBAC fill:#fde2e4,stroke:#e63946
```

- **RBAC**: Kubernetes has *its own* permission system, separate from the cloud IAM. Apply
  [least privilege]({{< relref "post/principio-minimo-privilegio" >}}) here too: no `cluster-admin`
  handed out to everyone, dedicated service accounts per namespace, no default access.
- **Pod identity towards the cloud**: a pod that needs to read a storage bucket does not use a static key,
  it federates its Kubernetes service account with an IAM role (IRSA or Pod Identity on EKS, Workload Identity on GKE and AKS):
  [workload identities]({{< relref "post/identita-dei-workload" >}}) applied to containers.
- **Network policies**: by default, in Kubernetes **every pod talks to every pod**. Network policies
  introduce [microsegmentation]({{< relref "post/segmentazione-zero-trust-cloud" >}}): an
  isolated namespace, a pod that accepts traffic only from those that should reach it.
  Check that the network plugin actually enforces them: if it does not support them, the cluster accepts the rules **without errors and
  ignores them**.

## Images and admission control

Containers run images: if the image is vulnerable or tampered with, so is the workload. Two defences:

```text {hl_lines=[2,4]}
1. Image SCANNING  → looks for known vulnerabilities BEFORE deployment (in the registry and in the pipeline)
2. ADMISSION CONTROL → the API server rejects pods that break the rules:
      - images only from trusted registries
      - no privileged containers, no root, no hostPath
      - mandatory resources and security context
```

To get started you don't need to install anything: Kubernetes includes **Pod Security Admission**, which with a label on the
namespace blocks privileged pods, root and hostPath. The other tools are for your own rules.

**Admission control** (with OPA/Gatekeeper or Kyverno) is [policy as
code]({{< relref "post/iac-sicuro-policy-as-code" >}}) applied to Kubernetes: it evaluates every object
*before* it is created and blocks whatever breaks the rules. It is the point where you prevent, for example,
a privileged pod or an unsigned image from entering the cluster.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I use managed Kubernetes precisely so I don't have to think about infrastructure, doesn't all this (RBAC, network policies, admission control) undo the advantage, bringing back the complexity I wanted to avoid?</summary>
<p>No, because managed takes one complexity off you, the <em>operational</em> one of the control plane, which is
different from the one these controls address, the <em>security</em> complexity of your
workloads; and the latter you cannot delegate, because it is about what <em>your</em> applications do, which
only you know. Managed frees you from running etcd, upgrading the API server, replacing nodes,
patching the control plane: heavy, continuous work that the provider does better. But RBAC,
network policies and admission control are not about infrastructure: they are about <em>who can do what in
your cluster</em> and <em>what your containers can do</em>, questions no provider can
answer for you, because they depend on your applications. Ignoring them does not save you
complexity, it makes you inherit Kubernetes' permissive defaults: every pod talking to every pod, service
accounts with more permissions than needed, containers running as root. These are exactly the conditions that
turn the compromise of a single container into the compromise of the whole cluster. And the
cost of these controls has dropped a lot: network policies are written once per namespace, pod
identity towards the cloud is now a standard setup, and admission control with Kyverno or Gatekeeper
uses reusable policies you can find ready made. You are not rebuilding the infrastructure: you are applying to the
cluster the same principles (least privilege, microsegmentation, policy as code) that apply in the
rest of the cloud. Managed gives you a solid foundation; these controls stop you from building on top of it
a house with every door open.</p>
</details>
{{< /rawhtml >}}

## Conclusion

In managed Kubernetes the provider protects the control plane, but RBAC, pod identity, network policies
and admission control remain yours, and they are the same principles as the series (least privilege,
microsegmentation, policy as code) applied to the cluster. There is an even more
abstract compute model, where you don't even manage containers: serverless. It is the next chapter, [serverless
security]({{< relref "post/serverless-security" >}}).
