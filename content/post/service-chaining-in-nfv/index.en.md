---
title: "Service Chaining in NFV"
description: "Overview of service chaining in Network Function Virtualization (NFV), its ETSI components, forwarding mechanisms, and operational challenges."
slug: "service-chaining-in-nfv"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - Service Chaining
    - NFV
    - ETSI NFV
image: "cover-en.jpg"
---

## Introduction to Service Chaining

Service chaining is a core mechanism in Network Function Virtualization (NFV). It steers traffic through an ordered sequence of Virtualized Network Functions (VNFs) to compose a network service, such as passing packets through a firewall, an IDS, and a load balancer.

## Types of Service Chains

Service chains fall into two main categories:

*   **Static Service Chains:** predefined paths that remain fixed, suited to services with stable requirements.
*   **Dynamic Service Chains:** paths created on demand and modified as needed to handle changing service requirements.

## Key Components of Service Chaining

In the ETSI NFV architecture, service chaining relies on three main elements:

*   **Network Service Descriptor (NSD):** a template describing a network service, including the participating VNFs, their order in the chain, and the policies applied to the service.
*   **VNF Forwarding Graph (VNFFG):** a graph modeling traffic flow across the chain, where nodes represent VNFs and links represent connections between them.
*   **NFV Orchestrator (NFVO):** the component responsible for orchestrating the service chain, instantiating VNFs, building the VNFFG, and coordinating traffic steering.

## Service Chaining Mechanisms

Several forwarding mechanisms can steer traffic along a service chain:

*   **Policy-Based Routing (PBR):** routes traffic according to rules matching fields such as source and destination IP addresses, TCP/UDP ports, or application protocols.
*   **Software-Defined Networking (SDN):** programs the forwarding plane of network devices directly to enforce the chain path.
*   **Network Service Header (NSH):** defined in RFC 8300 (2018), NSH is an encapsulation header added to packets traversing a service chain. It carries metadata including a service path identifier and a service index.

## Challenges of Service Chaining

Operating service chains introduces several practical challenges:

*   **Interoperability:** components across the NFV stack must work together cleanly, especially on the interfaces between the NFVO, VNFM, and VIM.
*   **Complexity:** managing multi-VNF chains requires dedicated automation and orchestration tooling.
*   **Performance:** chains must satisfy application targets for latency, jitter, and packet loss.
*   **Security:** both the communication between NFV components and the VNFs themselves must be secured.

## Conclusion

Service chaining lets operators compose network services by steering packets through sequences of VNFs using ETSI NFV descriptors and forwarding mechanisms such as PBR, SDN, or NSH. Running chains reliably in production depends on solving interoperability, automation, performance, and security across every layer of the stack.
