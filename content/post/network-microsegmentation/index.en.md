---
title: "Microsegmentation: splitting the network down to the single workload"
description: "VLANs separate departments; microsegmentation separates individual workloads. Instead of a handful of zones, thousands of identity-based policies that contain the lateral movement of an attacker who is already inside."
slug: "network-microsegmentation"
date: 2026-09-05T09:00:00+02:00
lastmod: 2026-09-05T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Zero Trust
    - Firewall
keywords:
    - microsegmentazione
    - movimento laterale
    - Zero Trust
    - network policy
    - segmentazione
image: "cover-en.jpg"
toc: true
links:
  - title: "NIST SP 800-207 — Zero Trust Architecture"
    description: "The reference document for Zero Trust architecture, of which microsegmentation is a pillar."
    website: https://csrc.nist.gov/pubs/sp/800/207/final
  - title: "Kubernetes — Network Policies"
    description: "The NetworkPolicy model: microsegmentation applied to containerised workloads."
    website: https://kubernetes.io/docs/concepts/services-networking/network-policies/
---

## Why it matters

Traditional segmentation splits the network into a few zones (offices, servers, guests), typically
with [VLANs]({{< relref "post/vlan-hopping-and-switch-hardening" >}}) and firewalls between them. The
problem: *inside* a zone, everything talks to everything. An attacker who compromises a single
server in the "server" zone can move freely to the others. This **lateral movement**
is how one breached machine becomes a breach of the whole infrastructure.
Microsegmentation answers by pushing the boundary down to the single workload: every workload
has its own policy, and whatever isn't explicitly allowed is denied.

## Macro versus micro

```mermaid
flowchart TD
    subgraph MACRO["Classic segmentation (3 zones)"]
        direction LR
        A1[Web] <--> A2[App]
        A2 <--> A3[DB]
        A1 <-->|everything open<br/>inside the zone| A3
    end
    subgraph MICRO["Microsegmentation"]
        direction LR
        B1[Web] -->|only :8080| B2[App]
        B2 -->|only :5432| B3[DB]
        B1 -.DB denied.-> B3
    end
```

In the classic model, if the web server is compromised it reaches the DB directly. In the
microsegmented model the web server can talk *only* to the app on the application port, and only the app reaches
the DB: the web→DB route simply doesn't exist. The attacker on the web server finds every other
door closed.

## Identity, not the IP address

The breakthrough of microsegmentation is that rules are no longer based on IP addresses (which change, get
reused, get spoofed) but on the workload's **identity**: a label, a role, a certificate.
This is also the link with the [Zero Trust model]({{< relref "post/zero-trust-architecture" >}}):
your position on the network grants no trust, your identity does.

```yaml {hl_lines=[8,9,10,11]}
# Kubernetes NetworkPolicy: the DB only accepts from the app, only on 5432
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: db-allow-app-only
spec:
  podSelector:
    matchLabels: { role: database }
  ingress:
    - from:
        - podSelector: { matchLabels: { role: app } }
      ports:
        - { protocol: TCP, port: 5432 }
```

The highlighted lines are the rule: *only* pods labelled `role: app` can reach the
database, *only* on 5432. Pod IPs change at every restart; the label doesn't. The policy
survives the volatility of the infrastructure.

## Default deny: the principle holding it all up

Microsegmentation only works if the starting position is **deny everything**. In Kubernetes,
once a pod is selected by an ingress policy, everything not explicitly
allowed is blocked. You start closed, then open only the routes you need: the opposite of the
"open everything, then block the known threats" model of [perimeter firewalls]({{< relref "post/stateful-firewalls-nftables" >}}).

```yaml
# default deny: no ingress unless another policy allows it
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: { name: default-deny-ingress }
spec:
  podSelector: {}        # all pods in the namespace
  policyTypes: [Ingress]
```

## The real cost: knowing your flows

Writing the policies is the easy part. The hard part is **knowing** which flows are
legitimate: which service talks to which, on which port, under normal conditions. Without that
map, default deny switches the application off. That's why microsegmentation almost always starts
with an **observation** phase (see [network observability]({{< relref "post/network-observability" >}})):
you collect the real flows, build the map, then translate it into policies. Tools based
on [eBPF]({{< relref "post/ebpf-network-security" >}}) such as Cilium do exactly this: they observe
and then enforce.

## Lab

In a test cluster (kind, minikube) with a CNI that supports NetworkPolicies (Calico, Cilium,
see [CNI plugins]({{< relref "post/cni-plugins-calico-vs-flannel" >}})):

1. Deploy three pods: web, app, db with their labels.
2. Check that, without policies, web reaches db directly (the problem).
3. Apply `default-deny-ingress`: everything stops.
4. Add the policies that open web→app and app→db: the application works again, but web→db
   stays denied.
5. Demonstrate the containment: from a shell in the web pod, try to connect to db and watch the
   refusal.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if I already have firewalls and VLANs between zones, isn't microsegmentation just extra complexity?</summary>
<p>It depends on what you want to stop. Firewalls and VLANs stop the attacker <em>between</em> zones, but do
nothing against movement <em>inside</em> a zone, and that is where most of the damage happens after an
initial compromise. A ransomware that gets in through a workstation in an office VLAN, in a classic
model, reaches every other machine in that VLAN without meeting a single
control. Microsegmentation is the only model that contains this: even the machine next door is
"outside" by default. The cost is real (you need to know your flows and manage their policies), and that's why
you don't apply it everywhere at the same level: you concentrate where the data is worth most. It doesn't replace the
perimeter, it completes it by assuming the perimeter will be pierced.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Microsegmentation moves the security boundary from a few network zones to the single workload,
and it does so by tying policies to identity instead of address. Its precise purpose is to
contain lateral movement: turning a single compromised machine into a dead end
instead of a springboard. It rests on one principle (default deny) and one prerequisite (knowing
your real flows). It is the concrete translation, at network level, of the Zero Trust principle.
