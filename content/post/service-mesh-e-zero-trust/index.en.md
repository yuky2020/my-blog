---
title: "Service mesh and Zero Trust"
description: "Asking every service to handle mTLS, policy and telemetry in its own code doesn't scale. The service mesh moves it all into a sidecar: identity, encryption and authorisation become transparent infrastructure. How it delivers Zero Trust between services."
slug: "service-mesh-e-zero-trust"
date: 2026-08-11T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Zero Trust
    - Network Security
    - Cloud
keywords:
    - service mesh
    - Istio
    - Linkerd
    - sidecar
    - mTLS
image: "cover-en.jpg"
toc: true
links:
  - title: "Istio — Security"
    description: "Istio's security model: identity, mTLS and authorisation policies."
    website: https://istio.io/latest/docs/concepts/security/
  - title: "Linkerd"
    description: "A lightweight service mesh with automatic mTLS."
    website: https://linkerd.io/
---

## Why it matters

Chapters 11 and 12 gave services an [identity]({{< relref "post/spiffe-e-spire" >}}) and a
way to authenticate with [mTLS]({{< relref "post/identita-dei-workload-mtls" >}}). But asking
**every** service to implement mTLS, certificate rotation, policy and telemetry in its own
code is unrealistic: every team would do it differently, and half would do it badly. The **service
mesh** solves this by moving all that logic out of the application, into a **sidecar**: Zero
Trust between services becomes infrastructure, transparent to the code.

## The idea: the sidecar

In a service mesh, next to every service runs a **sidecar proxy** (e.g. Envoy) that intercepts
all incoming and outgoing traffic. The service thinks it's talking in clear to `localhost`; it's
the sidecar that establishes mTLS, applies the policies and collects the metrics.

```mermaid
flowchart LR
    subgraph PodA[Pod A]
        A[Service A] <-->|localhost| PA[Sidecar]
    end
    subgraph PodB[Pod B]
        PB[Sidecar] <-->|localhost| B[Service B]
    end
    PA <==>|automatic mTLS| PB
    CP[Control plane<br/>PDP: policy + identity] -.configures.-> PA
    CP -.configures.-> PB
    style CP fill:#fde2e4,stroke:#e63946
```

The mesh **control plane** is the [PDP]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}):
it distributes identities and policies. The **sidecars** are the [PEPs]({{< relref "post/pdp-pep-il-motore-delle-policy" >}}):
they enforce on every connection. It's the Zero Trust pattern, built without touching the services' code.

## What it gives the Zero Trust model

- **Automatic, universal mTLS**: the mesh issues, distributes and rotates certificates (often based
  on SPIFFE) and encrypts all east-west traffic without developers doing anything. The "cost
  of certificates" from the mTLS chapter vanishes into the infrastructure.
- **Identity-based authorisation**: policies like "the *ordini* service may call *pagamenti* only
  on the `/charge` route" are written in the control plane and apply to all instances.
- **Uniform observability**: every sidecar produces consistent metrics, logs and traces, feeding the
  [telemetry]({{< relref "post/telemetria-e-analytics-zero-trust" >}}) needed for continuous
  verification.

```yaml {hl_lines=[7,8,9,10]}
# Istio AuthorizationPolicy: pagamenti accepts only from 'ordini', only POST /charge
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata: { name: pagamenti-allow-ordini }
spec:
  selector: { matchLabels: { app: pagamenti } }
  rules:
    - from: [{ source: { principals: ["cluster.local/ns/ordini/sa/ordini"] } }]
      to:   [{ operation: { methods: ["POST"], paths: ["/charge"] } }]
```

The highlighted lines are a complete Zero Trust policy between services: **who** (the SPIFFE identity of
*ordini*), **what** (POST on `/charge`), everything else denied.

Two traps. Istio wants the identity **without** the `spiffe://` prefix: if you write it, the rule matches
nobody and blocks *ordini* too. `cluster.local` is the default trust domain. Also, Istio's mTLS starts in
**permissive** mode, which accepts plaintext traffic as well: to make it mandatory you need a `PeerAuthentication` with
`mode: STRICT`.

## The price: complexity

A service mesh isn't free. It adds a proxy to every pod (resources, latency), a control plane to
run, and a steep learning curve. For a few handfuls of services it can be more burden than
benefit. The emerging alternatives based on [eBPF]({{< relref "post/ebpf-network-security" >}})
(e.g. Cilium) move part of the work into the kernel, and Istio's *ambient* mode replaces sidecars with a proxy
shared per node. The choice
depends on scale: a mesh pays off when there are many services and managing mTLS and
policy by hand is already a problem.

## Lab

In a test cluster with Linkerd (simpler) or Istio:

1. Install the mesh and inject the sidecars into two test services.
2. Check that traffic between them is **automatically** mTLS (inspect the certificates or
   the mesh metrics), without having touched the code.
3. Apply an authorisation policy that allows only one route from one source service.
4. Try an unauthorised call and watch the sidecar block it.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> a service mesh does the same things as microsegmentation and ZTNA; isn't it redundant?</summary>
<p>They overlap in part, but operate at different, complementary levels. Network
<a href="/p/microsegmentazione-nello-zero-trust/">microsegmentation</a> (NetworkPolicy, layer
3/4) decides <em>whether</em> two workloads can exchange packets: a coarse, robust control,
independent of the application. The service mesh works at layer 7 and decides <em>what</em> an
already permitted connection can do: which HTTP method, which path, with which identity proven by mTLS, plus
uniform encryption and telemetry. <a href="/p/ztna-oltre-la-vpn/">ZTNA</a>, different again, governs
north-south access by <em>users</em> to applications. Defence in depth: NetworkPolicy is the
rough wall, the mesh is the fine control over admitted traffic, ZTNA is the door for users. Using them
together isn't redundancy, it's applying the same principle (verify every access) at different granularities and
directions. Real redundancy would be relying on just one and hoping it covers everything.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The service mesh moves mTLS, identity-based authorisation and telemetry out of the services' code into a
sidecar governed by a control plane: the PDP/PEP of Zero Trust between services, transparent to
developers. The price is complexity, justified by scale. So far we've described policies
in words; the next chapter turns them into versioned, verifiable code with OPA.
