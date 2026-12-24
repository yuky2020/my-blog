---
title: "A Deep Dive into Route Reflectors in BGP"
description: "How BGP route reflectors work, how they prevent loops, and what to watch out for when scaling iBGP networks."
slug: "route-reflectors-in-bgp"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - BGP
    - Route Reflectors
    - iBGP
image: "cover-en.jpg"
---

## Introduction to Route Reflectors

The Border Gateway Protocol (BGP) exchanges routing information between autonomous systems (ASes) on the internet. It is called eBGP when used between ASes and iBGP when used within an AS.

The iBGP split-horizon rule states that a router does not advertise a route learned from an iBGP peer to another iBGP peer. This prevents routing loops within the AS, but it also means that all iBGP routers must be fully meshed. In a large AS the number of iBGP sessions becomes very large.

Route reflectors solve this problem. A route reflector is a BGP router that is allowed to advertise routes learned from one iBGP peer to another, so the full mesh is no longer needed.

## How Route Reflectors Work

Route reflectors divide an AS into clusters. Each cluster has at least one route reflector, and the other iBGP routers in the cluster are its clients. Clients only need to peer with the route reflector, not with each other.

The reflection rules depend on where the route comes from:

*   A route received from a client is reflected to the other clients and to the non-client iBGP peers.
*   A route received from a non-client iBGP peer is reflected only to the clients.

The non-client peers, including the other route reflectors, must still be fully meshed with each other.

## Route Reflector Attributes

Route reflectors use two BGP attributes to prevent routing loops:

*   **ORIGINATOR_ID:** The router ID of the router that originated the route in the local AS. A router ignores a route that carries its own ORIGINATOR_ID.
*   **CLUSTER_LIST:** The list of the cluster IDs that the route has passed through. A route reflector drops a route that contains its own cluster ID in the CLUSTER_LIST.

## Configuring Route Reflectors

On Cisco IOS, a route reflector is configured with the `neighbor route-reflector-client` command:

```
router bgp 65000
 neighbor 10.0.0.1 remote-as 65000
 neighbor 10.0.0.1 route-reflector-client
```

This makes the local router a route reflector for the neighbor 10.0.0.1. Nothing special is needed on the client.

## Benefits of Route Reflectors

Route reflectors offer several benefits:

*   **Scalability:** The number of iBGP sessions no longer grows as a full mesh.
*   **Simplicity:** Adding a router means configuring sessions to the route reflectors only.
*   **Flexibility:** Clusters can follow the physical or logical structure of the network.

There is also a cost. A reflector advertises only its best path, so clients may end up with a worse exit than the one they would have chosen with a full mesh. The ADD-PATH extension helps, because it allows more than one path to be advertised. A single reflector is also a single point of failure: redundancy needs at least two.

## Conclusion

Route reflectors remove the iBGP full mesh and make large iBGP networks manageable. Plan at least two of them, and check that clients still see the exits they need.
