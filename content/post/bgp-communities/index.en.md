---
title: "BGP Communities"
description: "A technical overview of BGP community types, well-known values, use cases, and Cisco IOS configuration."
slug: "bgp-communities"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - BGP
    - BGP Communities
image: "cover-en.jpg"
---

## Introduction to BGP Communities

The BGP community attribute is an optional transitive attribute used to tag and group BGP routes so they can be handled with shared routing policies. Because it is transitive, communities can be carried across autonomous systems.

## Types of BGP Communities

There are three main types of BGP communities:

*   **Standard Communities:** 32-bit values split into two 16-bit parts, typically the originating AS number followed by a value defined by that AS.
*   **Extended Communities:** 64-bit values that encode additional information such as route origin, route type, and VPN membership via route targets.
*   **Large Communities (RFC 8092):** 96-bit values made of three 32-bit fields, required to support 32-bit AS numbers.

## Well-Known BGP Communities

Several well-known BGP communities have standardized meanings:

*   **NO_EXPORT:** instructs a BGP router not to advertise the route outside the AS (or confederation).
*   **NO_ADVERTISE:** instructs a BGP router not to advertise the route to any BGP peer.
*   **NO_EXPORT_SUBCONFED:** (called `local-AS` on Cisco devices) instructs a BGP router not to advertise the route outside the local confederation sub-AS.

## How BGP Communities Are Used

BGP communities are commonly used for:

*   **Route Filtering:** accepting or rejecting routes based on matching community values.
*   **Route Policy:** applying actions such as adjusting `LOCAL_PREF` for all routes carrying a given community.
*   **VPNs:** identifying VPN membership in MPLS L3VPNs through route targets, which are extended communities.

## Configuring BGP Communities

BGP communities are typically attached using a route map, which matches routes and modifies their attributes.

The following example sets the community value `100:10` on matching routes:

```
route-map SET_COMMUNITY permit 10
 set community 100:10
```

On Cisco IOS, `set community` replaces any existing communities on the route unless the `additive` keyword is used. In addition, Cisco IOS does not send communities to a peer unless `neighbor X send-community` is configured.

## Conclusion

BGP communities provide a flexible way to group routes for filtering, traffic policy, and VPN membership. Standard, extended, and large communities cover both 16-bit and 32-bit AS environments, provided peers are configured to exchange them properly.
