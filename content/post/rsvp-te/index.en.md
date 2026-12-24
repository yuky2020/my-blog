---
title: "A Deep Dive into RSVP-TE"
description: "How Resource Reservation Protocol - Traffic Engineering (RSVP-TE) signals Label Switched Paths in an MPLS network."
slug: "rsvp-te"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - RSVP-TE
    - MPLS
    - Traffic Engineering
image: "cover-en.jpg"
---

## Introduction to RSVP-TE

Resource Reservation Protocol - Traffic Engineering (RSVP-TE) is a signaling protocol for MPLS traffic engineering. It extends the original RSVP protocol to establish and maintain Label Switched Paths (LSPs) in an MPLS network.

## RSVP-TE Architecture

Three router roles are involved:

*   **Ingress Label Edge Router (LER):** The router at the beginning of an LSP. It computes the path and starts the LSP setup.
*   **Egress Label Edge Router (LER):** The router at the end of an LSP, where the LSP terminates.
*   **Label Switching Router (LSR):** A router in the middle of an LSP. It forwards traffic based on the MPLS labels.

## Key Components of RSVP-TE

The key components of RSVP-TE are:

*   **Path Message:** Sent from the ingress LER towards the egress LER to request the setup of an LSP. It carries objects such as the destination address, the bandwidth requirements, and the path to follow.
*   **Resv Message:** Sent back from the egress LER towards the ingress LER, hop by hop, to reserve the resources. It carries the label assigned by each hop and the reserved bandwidth.
*   **Label Switched Path (LSP):** A unidirectional path through the MPLS network. Traffic in the opposite direction needs a second LSP. Labels are assigned hop by hop, so they change along the path and an LSP is not identified by a single label.

RSVP keeps soft state: Path and Resv messages are refreshed periodically, and a reservation that is no longer refreshed expires.

## How RSVP-TE Works

Before any signaling, the ingress LER computes the path with CSPF (Constrained Shortest Path First), using the traffic engineering data distributed by IS-IS or OSPF. Then the LSP is set up as follows:

1.  The ingress LER sends a Path message towards the egress LER.
2.  The Path message is forwarded by the LSRs along the path to the egress LER.
3.  Each LSR along the path examines the Path message. Many routers already check here whether the bandwidth is available.
4.  If the check passes, the LSR forwards the Path message to the next hop.
5.  If it fails, the LSR sends a PathErr message back to the ingress LER.
6.  When the egress LER receives the Path message, it answers with a Resv message.
7.  The Resv message travels hop by hop along the same path, back to the ingress LER.
8.  Each LSR performs the actual admission control, reserves the resources for the LSP and puts in the Resv message the label that its upstream neighbor must use.
9.  When the ingress LER receives the Resv message, the LSP is established.

## Benefits of RSVP-TE

RSVP-TE offers several benefits:

*   **Traffic Engineering:** Traffic can be steered around congested links, and bandwidth can be reserved for different types of traffic.
*   **Fast Reroute (FRR):** An LSP can be quickly rerouted around a failed link or node.
*   **Constraint-Based Routing:** An LSP can follow a path that satisfies constraints such as bandwidth or latency, instead of the plain shortest path. The ingress computes the path, and RSVP-TE signals it.

## Conclusion

RSVP-TE sets up LSPs along computed paths, with bandwidth reservation and fast reroute. The price is per-LSP state, refreshed periodically, on every router along the path. Many operators now prefer Segment Routing for new networks, but RSVP-TE is still worth knowing for anyone who manages an MPLS network.
