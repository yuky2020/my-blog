---
title: "MPLS L2VPN: VPWS and VPLS"
description: "How Layer 2 VPN services work over an MPLS network: VPWS, VPLS, pseudowires and the move to EVPN."
slug: "mpls-l2vpn"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - MPLS L2VPN
    - MPLS
    - VPN
    - VPLS
    - VPWS
image: "cover-en.jpg"
---

## Introduction to MPLS L2VPN

Multiprotocol Label Switching (MPLS) Layer 2 Virtual Private Network (L2VPN) is a technology that service providers use to offer Layer 2 VPN services to their customers over an MPLS network.

## Types of MPLS L2VPNs

There are two main types of MPLS L2VPNs:

*   **Virtual Private Wire Service (VPWS):** a point-to-point service. It connects two customer sites as if they were joined by a dedicated Layer 2 circuit.
*   **Virtual Private LAN Service (VPLS):** a multipoint-to-multipoint service. It connects several customer sites as if they were all on the same Ethernet LAN.

EVPN (RFC 7432) is replacing VPLS, because it learns MAC addresses through BGP.

## VPWS Architecture and Operation

The VPWS architecture has three components:

*   **Customer Edge (CE):** the device at the customer's site, a router or a switch, connected to the provider edge (PE) router.
*   **Provider Edge (PE) Router:** the router at the edge of the provider's network, connected to the CE and to the provider (P) routers.
*   **Provider (P) Router:** a router in the core of the provider's network, which forwards traffic between the PE routers.

VPWS creates a pseudowire between two PE routers. A pseudowire is a virtual connection that emulates a physical wire and carries the customer's Layer 2 traffic between the two sites.

## VPLS Architecture and Operation

VPLS uses the same components as VPWS, but the PE routers are fully meshed: each PE has a pseudowire to every other PE in the VPLS instance.

Each PE router has a virtual switching instance (VSI), a virtual switch that forwards the customer's Layer 2 traffic between the sites.

When a PE receives a Layer 2 frame from a CE, it looks up the destination MAC address in the VSI. If the address is known, the PE forwards the frame over the corresponding pseudowire. If it is not, the PE floods the frame to all the other PEs in the VPLS instance.

To avoid loops, VPLS uses split horizon between pseudowires: a frame received from one pseudowire is not forwarded to another pseudowire. The full mesh makes this possible, because every PE already receives the frame directly from the first one.

## Benefits of MPLS L2VPN

MPLS L2VPN provides:

*   **Scalability:** the same MPLS network can serve many customers and sites.
*   **Flexibility:** it supports both point-to-point and multipoint Layer 2 services.
*   **Isolation:** the traffic of each customer is kept separate from that of the others. Isolation is not encryption: MPLS VPNs do not encrypt, so confidential data must be encrypted separately.
*   **Quality of Service (QoS):** the provider can apply QoS to the traffic of the different customers.

## Conclusion

VPWS connects two sites with a pseudowire, while VPLS extends an Ethernet LAN across several sites. For multipoint services, EVPN is taking the place of VPLS. In all cases customers are isolated from each other, but their traffic is not encrypted.
