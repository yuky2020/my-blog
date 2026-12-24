---
title: "A Deep Dive into NAT64 and 6to4 Transition Mechanisms"
description: "A technical exploration of NAT64 and 6to4, two mechanisms for the transition from IPv4 to IPv6: the first is in use today, the second is obsolete."
slug: "nat64-and-6to4"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - IPv6
    - NAT64
    - 6to4
    - IPv6 Transition
image: "cover-en.jpg"
---

## Introduction to IPv6 Transition Mechanisms

The transition from IPv4 to IPv6 is long, and several mechanisms exist to help with it. This article looks at two of them that solve different problems: NAT64, which translates between the two protocols, and 6to4, which carries IPv6 inside IPv4 and is now obsolete.

## NAT64

NAT64 translates between IPv6 and IPv4. It is a stateful NAT mechanism that allows IPv6-only clients to communicate with IPv4-only servers.

### How NAT64 Works

The NAT64 translator is a device located at the boundary between an IPv6 network and an IPv4 network.

When an IPv6-only client wants to reach an IPv4-only server, it sends a DNS query for the server's name. The DNS64 server answers with a synthetic IPv6 address that contains the server's IPv4 address, typically inside the prefix `64:ff9b::/96`. The address is created by the DNS64 server, not by the NAT64 translator.

The client sends its packet to the synthetic address. Routing takes it to the NAT64 translator, which translates it into an IPv4 packet and forwards it to the server.

The server's reply goes back to the NAT64 translator, which translates it into an IPv6 packet and forwards it to the client.

### DNS64

DNS64 synthesizes AAAA records from A records. It is commonly used together with NAT64.

When a client asks for an AAAA record, the DNS64 server first checks whether one exists. If it does, the server returns it unchanged. If it does not, the server looks for an A record, synthesizes an AAAA record from it and returns that to the client.

DNS64 has two limits:

*   It breaks DNSSEC validation on the client, because the synthetic record is not the one signed by the domain owner.
*   It does not help when an application uses a literal IPv4 address, because no DNS query is made. 464XLAT covers this case.

## 6to4

6to4 tunnels IPv6 traffic over an IPv4 network. It is a stateless mechanism that lets IPv6 sites communicate with each other over IPv4. It is obsolete and must not be used in new networks.

### How 6to4 Works

6to4 uses a special prefix, `2002::/16`. The IPv4 address of the site is embedded right after `2002`, so each site with a public IPv4 address gets its own IPv6 prefix.

When a 6to4 router receives a packet for a destination in `2002::/16`, it reads the IPv4 address of the destination site from the IPv6 address, encapsulates the packet in IPv4 and sends it directly to that site. The router there decapsulates it. No relay is needed between two 6to4 sites.

### 6to4 Relay Routers

A 6to4 relay router is connected both to the IPv4 network and to the native IPv6 network. It is needed only when a 6to4 site communicates with a native IPv6 host.

Public relays used to be reachable through the anycast address `192.88.99.1`. RFC 7526 deprecated them in 2015.

## NAT64 vs. 6to4

| Feature | NAT64 | 6to4 |
|---|---|---|
| Type | Stateful NAT | Stateless Tunneling |
| Use Case | IPv6-only clients to IPv4-only servers | IPv6 sites to IPv6 sites over an IPv4 network |
| DNS64 | Common, not strictly required | Not required |
| Relay Router | Not required | Only towards native IPv6 |
| Status | In use | Obsolete |

## Conclusion

NAT64, usually with DNS64, lets IPv6-only clients reach IPv4-only servers and is a valid choice today. 6to4 is useful to know when it turns up in an old network, but it should not be deployed in a new one.
