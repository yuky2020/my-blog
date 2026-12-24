---
title: "BGP Attributes and Path Selection"
description: "A technical overview of BGP path attributes and how BGP selects the best path."
slug: "bgp-attributes-and-path-selection"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - BGP
    - BGP Attributes
    - BGP Path Selection
image: "cover-en.jpg"
---

## Introduction to BGP Attributes and Path Selection

The Border Gateway Protocol (BGP) exchanges routing information between autonomous systems (ASes) on the internet. As a path-vector protocol, BGP attaches attributes to each route to describe the path toward a destination and uses those attributes to pick the best path.

## BGP Attributes

BGP path attributes fall into two main categories, each further divided into two subcategories:

*   **Well-known attributes:** must be recognized by all BGP implementations. They split into **mandatory** and **discretionary** attributes.
*   **Optional attributes:** do not have to be recognized by all BGP implementations. They split into **transitive** and **non-transitive** attributes.

Key BGP attributes include:

*   **AS_PATH:** the list of ASes a route has traversed, used to prevent routing loops.
*   **NEXT_HOP:** the IP address of the next-hop router for reaching the destination.
*   **LOCAL_PREF:** a value used within an AS to prefer one exit path over another.
*   **MED (Multi-Exit Discriminator):** a hint sent to a neighboring AS to suggest a preferred entry point. Lower values win, and by default MED is compared only between routes learned from the same neighboring AS.
*   **COMMUNITY:** a tag used to group routes so policies can be applied to them together.

## The BGP Path Selection Process

When multiple routes exist for the same prefix, BGP compares their attributes in order until a single best path remains. The steps below follow Cisco's order, where WEIGHT is local to the router and Cisco-specific; other vendors order some steps slightly differently.

1.  **Highest WEIGHT:** local to a single router and Cisco-specific; prefers the route with the highest weight.
2.  **Highest LOCAL_PREF:** prefers the route with the highest local preference within the AS.
3.  **Locally originated path:** prefers routes originated by the local router.
4.  **Shortest AS_PATH:** prefers the path that traverses the fewest ASes.
5.  **Lowest ORIGIN type:** indicates how the route entered BGP (IGP, EGP, or INCOMPLETE).
6.  **Lowest MED:** prefers the lowest MED as a hint from the neighbor; by default, only compared between routes from the same neighboring AS.
7.  **eBGP over iBGP:** prefers routes learned via eBGP (between ASes) over iBGP (within an AS).
8.  **Lowest IGP metric to the BGP next hop:** prefers the path with the lowest Interior Gateway Protocol (IGP) cost to reach the next hop.
9.  **Oldest eBGP route:** prefers the oldest learned eBGP path to reduce route flapping.
10. **Lowest router ID:** uses the advertising router's unique identifier as a tie-breaker.
11. **Lowest cluster list length:** prefers the route that traversed fewer route reflectors.
12. **Lowest neighbor address:** breaks any remaining tie using the IP address of the advertising BGP neighbor.

## Conclusion

BGP relies on well-known and optional attributes to describe reachability and enforce routing policy. Knowing how those attributes feed into the path selection algorithm makes it much easier to predict and troubleshoot traffic flow across a BGP network.
