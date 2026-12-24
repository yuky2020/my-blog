---
title: "The virtual network: VPCs and subnets"
description: "In the cloud you design the network yourself, from scratch: a virtual private network (VPC) with public and private subnets, routing, gateways and distributed firewalls. Understanding how to separate what must be on the Internet from what must stay hidden, and how security groups filter traffic, is the foundation of cloud network defence."
slug: "rete-virtuale-vpc"
date: 2026-08-11T09:00:00+02:00
lastmod: 2026-08-11T09:00:00+02:00
categories:
    - Cloud
tags:
    - Cloud
    - VPC
    - Networking
keywords:
    - VPC
    - subnet
    - security group
    - cloud networking
image: "cover-en.jpg"
toc: true
links:
  - title: "AWS — VPC User Guide"
    description: "Reference on VPCs, subnets, route tables and gateways."
    website: https://docs.aws.amazon.com/vpc/latest/userguide/
  - title: "Google Cloud — VPC overview"
    description: "GCP's virtual network model and its firewall rules."
    website: https://cloud.google.com/vpc/docs/vpc
---

## Why it matters

With identity and data protected, the network is left, and in the cloud the network isn't something that
already exists: **you design it**, on a blank sheet. A **virtual private network (VPC)** is your isolated
address space, where you decide which portions (subnets) are reachable from the Internet and which
aren't, how traffic flows and what is allowed. A badly designed network exposes to the Internet things
that should have stayed hidden; a well designed one puts several layers between the attacker and the data.

## Public and private subnets

```mermaid
flowchart TD
    IGW[Internet Gateway] --> PUB["PUBLIC subnet<br/>(load balancer, bastion)"]
    PUB --> PRIV["PRIVATE subnet<br/>(app server)"]
    PRIV --> DATA["DATA subnet<br/>(database) — no direct route to the Internet"]
    PRIV -.outbound to the Internet.-> NAT[NAT Gateway] --> IGW
    style DATA fill:#fde2e4,stroke:#e63946
```

The key distinction: a **public subnet** has a direct route to the Internet gateway. You put there only
what *must* be reachable from outside (a load balancer, at a push a bastion). A **private subnet** has no
such route: its resources aren't reachable from the Internet. If they need to *get out* (for updates,
external APIs) they do it through a **NAT gateway**, which allows outbound connections but not inbound
ones. Databases sit in the innermost layer, with no route to the Internet at all.

## The distributed firewall: security groups

In the cloud the firewall isn't a box at the edge of the network: it's **distributed**, attached to each
resource. **Security groups** (NSGs on Azure, firewall rules on GCP) are sets of rules that say which
traffic can enter and leave a resource:

```text {hl_lines=[2,3]}
Database security group:
  INBOUND: allow 5432 (PostgreSQL) ONLY from the app server security group
  INBOUND: nothing else
  → the database accepts connections only from the apps, never from the Internet or anything else
```

The powerful practice is to **reference other security groups instead of IP addresses**: "accept from the
app server security group" stays correct even if the IPs change, and it scales automatically. By default
security groups **deny all inbound**: open only what's needed, towards the right sources.

## NACLs: the second layer

On top of security groups (which are *stateful* and sit on the resource), **network ACLs** work at the
subnet level, are *stateless* and evaluate traffic entering and leaving the whole subnet. They're coarser
but useful as a second layer: for instance to block entire address ranges at subnet level, underneath the
finer security groups.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> with strong identity and encrypted data, isn't network segmentation a leftover from the old perimeter world? If IAM decides who gets in, do we still need private subnets?</summary>
<p>We do, because identity and network defend against different failures and reinforce each other. That's
exactly defence in depth. IAM protects <em>authenticated and authorised</em> access to the cloud APIs; the
network protects the very <em>reachability</em> of services, which is a different plane. Think of a
database: IAM (or its credentials) controls who can authenticate; but if the database is in a private
subnet with no route to the Internet, an attacker who has stolen the credentials <em>can't even reach
it</em> from outside. They first have to get into the network, one more obstacle. Conversely, if the
database were exposed to the Internet, a flaw in authentication, a weak password or a protocol exploit
would be enough to compromise it, and IAM would have nothing to do with it. The network reduces the
<em>attack surface</em>: what can't be reached can't be attacked, full stop, whatever the state of
authentication. Also, many threats don't go through cloud IAM: vulnerabilities in listening services,
lateral movement after an initial compromise, mass scanning. Segmentation limits lateral movement: with a
server compromised, the attacker finds walls instead of a flat network. The "new world" doesn't abolish
the network: it merges it with identity in the Zero Trust model, where <em>both</em> have to grant access.
The mistake of the old world was trusting the network alone; the opposite mistake, trusting identity
alone, is just as fragile. The right answer is: both.</p>
</details>
{{< /rawhtml >}}

## Wrapping up

In the cloud you design the network yourself: public subnets for what has to be on the Internet, private
ones for the rest, databases in the innermost layer, and a distributed firewall (security groups) that
denies everything by default and opens only what's needed, referencing other groups instead of IPs. With
the internal network designed, the most delicate point is left: what to expose to the outside and how.
That's the next chapter,
[exposure and perimeter]({{< relref "post/esposizione-perimetro-cloud" >}}).
