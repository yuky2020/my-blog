---
title: "A Deep Dive into MPLS L3VPN"
description: "A technical exploration of MPLS L3VPN, a technology for providing Layer 3 VPN services over an MPLS network."
slug: "mpls-l3vpn"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - MPLS L3VPN
    - MPLS
    - VPN
    - BGP
image: "cover-en.jpg"
---

## Introduction to MPLS L3VPN

A Multiprotocol Label Switching (MPLS) Layer 3 Virtual Private Network (L3VPN) lets a service provider connect the sites of many customers over one shared MPLS network, keeping the routing of each customer separate.

## MPLS L3VPN Architecture

The architecture has three types of router:

*   **Customer Edge (CE) Router:** located at the customer's site and connected to the provider edge (PE) router.
*   **Provider Edge (PE) Router:** located at the edge of the service provider's network and connected to the CE routers and to the provider (P) routers.
*   **Provider (P) Router:** located in the core of the service provider's network. It forwards traffic between the PE routers.

## Key Components of MPLS L3VPN

*   **VRF (Virtual Routing and Forwarding):** a virtual routing table on the PE router that keeps routing information isolated. A VRF is defined per site or per group of connections, not strictly one per customer.
*   **Route Distinguisher (RD):** a value prepended to the customer's routes to create unique VPNv4 routes, so that two customers can use the same prefixes.
*   **Route Target (RT):** a BGP extended community that controls the import and export of routes between VRFs.
*   **MP-BGP (Multiprotocol BGP):** an extension to BGP that carries routing information for several address families, such as IPv4, IPv6 and VPNv4.

## How MPLS L3VPN Works

Routes are distributed in this order:

1.  The CE router advertises its routes to the PE router.
2.  The PE router installs the routes in the VRF associated with that connection.
3.  The PE router adds a route distinguisher to the routes to create unique VPNv4 routes.
4.  The PE router advertises the VPNv4 routes, with their route targets and a VPN label, to the other PE routers using MP-BGP.
5.  The other PE routers import the VPNv4 routes into the VRFs whose import route targets match.
6.  The other PE routers advertise the routes to their CE routers.

When a customer sends traffic to another site, the packet is forwarded as follows:

1.  The CE router forwards the packet to the PE router.
2.  The ingress PE router looks up the destination in the VRF to find the next hop.
3.  The ingress PE router adds two MPLS labels and forwards the packet to the next P router. The outer (transport) label takes the packet to the egress PE; the inner (VPN) label selects the VRF or the exit on that PE.
4.  The P routers forward the packet by looking only at the outer label. Often the penultimate P router removes it (Penultimate Hop Popping, PHP).
5.  The egress PE router reads and removes the VPN label, then forwards the packet to the CE router.

## Benefits of MPLS L3VPN

*   **Scalability:** the P routers do not need to know the customers' routes, so the same core can serve many customers and sites.
*   **Flexibility:** by combining route targets, different VPN topologies can be built.
*   **Isolation:** each customer's routes and traffic are kept separate from the others. Isolation is not encryption, though: MPLS VPNs do not encrypt traffic. If confidentiality is needed, encryption must be added on top.
*   **Quality of Service (QoS):** traffic can be treated differently according to its class.

## Conclusion

MPLS L3VPN separates customers with VRFs, distributes their routes with MP-BGP and carries their packets with two labels. It gives isolation on a shared network, but not encryption.
