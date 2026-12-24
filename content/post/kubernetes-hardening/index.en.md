---
title: "Hardening Kubernetes"
description: "A default Kubernetes cluster is convenient, not secure. Least-privilege RBAC, pod security contexts, default-deny network policies, Pod Security Standards: the controls that turn a permissive cluster into a defensible one without breaking it."
slug: "kubernetes-hardening"
date: 2026-07-07T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - DevOps
tags:
    - DevSecOps
    - Kubernetes
    - Hardening
keywords:
    - Kubernetes hardening
    - RBAC
    - Pod Security Standards
    - security context
    - network policy
image: "cover-en.jpg"
toc: true
links:
  - title: "Kubernetes — Security"
    description: "The official documentation on cluster security."
    website: https://kubernetes.io/docs/concepts/security/
  - title: "CIS Kubernetes Benchmark"
    description: "Secure reference configurations for Kubernetes."
    website: https://www.cisecurity.org/benchmark/kubernetes
---

## Why it matters

We have [minimal images]({{< relref "post/container-image-security" >}}); now they run in a
cluster. And a default Kubernetes cluster is designed to *work easily*, not to be
secure: broad permissions, no network restrictions, pods that can run as root. Hardening is the
work of tightening these defaults without breaking the workloads. It builds on the
[Kubernetes networking model]({{< relref "post/kubernetes-networking-model" >}}) we already saw, and closes
its gaps.

## The four main levers

```mermaid
flowchart TD
    RBAC[RBAC<br/>who can do what<br/>on the API] 
    SC[Security Context<br/>how the pod runs]
    NP[Network Policy<br/>who talks to whom]
    PSS[Pod Security<br/>Standards<br/>what is allowed]
    RBAC --- SC --- NP --- PSS --- RBAC
    style RBAC fill:#fde2e4,stroke:#e63946
```

### 1. Least-privilege RBAC

Access control on the API is the first line. The classic mistake is granting `cluster-admin` "so we
don't have problems". Every ServiceAccount and every user must be able to do *only* what is needed. Pay
special attention to permissions that allow escalation: creating pods, reading secrets, modifying
RoleBindings are powers that almost amount to control of the cluster.

### 2. Pod security context

Just as we hardened the image, we harden execution. The block goes on **every container**, not on the pod:
`readOnlyRootFilesystem`, `allowPrivilegeEscalation` and `capabilities` don't exist at pod level.

```yaml {hl_lines=[3,4,5,6]}
securityContext:
  runAsNonRoot: true            # never root in the container
  readOnlyRootFilesystem: true  # no writes to the container filesystem
  allowPrivilegeEscalation: false
  capabilities: { drop: ["ALL"] }  # drop all Linux capabilities, add back only the minimum
  seccompProfile: { type: RuntimeDefault }   # filters syscalls; required by the Restricted profile
```

These lines close many of the most common escape and movement paths. A container that cannot
become root, cannot write to disk and has no capabilities is far less useful to an attacker.

### 3. Default-deny network policy

By default, in Kubernetes *every pod talks to every pod*. That is the opposite of Zero Trust. A
[microsegmentation]({{< relref "post/microsegmentazione-nello-zero-trust" >}}) with a
**default-deny** network policy closes all east-west traffic and reopens only the necessary flows. Two warnings: if you also block
egress, reopen **DNS** right away or nothing works any more; and check that the network plugin really enforces the
policies, because some accept them and ignore them. This way a compromised
pod cannot freely reach the rest of the cluster.

### 4. Pod Security Standards

The **Pod Security Standards** (Restricted, Baseline, Privileged) define what a pod may ask for.
Applied at namespace level through Pod Security Admission, they prevent a
privileged pod or one with dangerous host mounts from being scheduled: a check *at admission*, which is the bridge to
the next chapter.

## Node isolation and the rest

Beyond pods: protect access to **etcd** (it holds all the cluster secrets, in cleartext if
not encrypted at rest), restrict access to the API server, isolate the nodes, and handle
multi-tenant workloads with separate namespaces and, for the most sensitive cases, runtime sandboxes (gVisor,
Kata). Hardening is not a one-off checklist: it is a periodic comparison with the CIS Benchmark.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I apply strict RBAC, readOnlyRootFilesystem, drop all capabilities and a default-deny network, won't I break half of the workloads that work today?</summary>
<p>The risk of breakage is real, but it reveals an uncomfortable truth: if a workload stops working when
you take away root, filesystem writes, capabilities and free networking, it means that today it is
<em>using</em> privileges it should not have, and that is precisely the security problem you are
trying to close. Hardening is not done by hammering the whole cluster in one day, it is done
as a guided migration. First you <em>observe</em>: many of these controls have a non-blocking
mode. Pod Security Standards are applied per namespace with <code>warn</code> and
<code>audit</code> levels before <code>enforce</code>, so you see which pods would violate the policy without
stopping them; for network policies you use tools that record real traffic before moving to
default-deny, so you know which flows to reopen. Then you fix at the source: an app that wants to write does so on
an emptyDir volume mounted for the purpose, not on the root filesystem; one that believes it needs root almost
always does not once file permissions are sorted out; capabilities are added back
one by one, only those really needed (often zero). Then you proceed in stages: a non-critical namespace
first, strict defaults on new workloads right away (it is much easier to be born compliant than
to become it), and legacy workloads migrated one at a time with a tracked exception where you need time.
Finally, you set secure defaults at platform level, so the next team starts already hardened without
having to think about it. The point is that breakage is not a side effect of hardening: it is the diagnosis. It
tells you exactly where your workloads are over-privileged, which is the information you needed to
make them defensible.</p>
</details>
{{< /rawhtml >}}

## Conclusion

A secure cluster is a restricted cluster: least-privilege RBAC, security contexts that prevent
root and writes, default-deny network policies, Pod Security Standards per namespace, plus encrypted etcd
and a protected API. Many of these controls are enforced *at the moment a pod is
admitted*: the mechanism that lets you say "no" before anything even starts. It is admission
control, the next chapter.
