---
title: "IPv6 Stateless Address Autoconfiguration (SLAAC)"
description: "How IPv6 hosts configure their own addresses with SLAAC: Router Advertisements, interface identifiers, DAD and rogue RA protection."
slug: "ipv6-slaac"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - IPv6
    - SLAAC
    - Autoconfiguration
image: "cover-en.jpg"
---

## Introduction to IPv6 Stateless Address Autoconfiguration (SLAAC)

IPv6 Stateless Address Autoconfiguration (SLAAC) is the mechanism that lets IPv6 hosts configure their own IP addresses without a DHCP server.

## How SLAAC Works

SLAAC combines two elements:

*   **Neighbor Discovery Protocol (NDP):** the protocol that IPv6 hosts use to discover their neighbors and the routers on the link.
*   **Interface identifier:** the 64-bit part of the address that the host generates itself. The historical method is Modified EUI-64, a format (not a protocol) that derives the identifier from the 48-bit MAC address. It is no longer typical, because it exposes the MAC address. Modern systems use stable opaque identifiers (RFC 7217) and temporary addresses (RFC 8981).

Step by step:

1.  The host sends a Router Solicitation (RS) message to the all-routers multicast address.
2.  The routers on the link respond with a Router Advertisement (RA) message. The RA contains the prefix to use for autoconfiguration, the lifetime of the prefix, and information about the default router.
3.  The host combines the prefix with a 64-bit interface identifier to create an address. For this reason SLAAC needs a /64 prefix.
4.  The host performs Duplicate Address Detection (DAD) to make sure that the address is not already in use on the link. It sends a Neighbor Solicitation (NS) message to the solicited-node multicast address. If no Neighbor Advertisement (NA) arrives in response, it can use the address.

Hosts trust the RAs they receive, so a rogue RA is a real attack: a device on the link can announce itself as the router or distribute a false prefix. The countermeasure is RA Guard on the switches.

## Types of Addresses Configured Using SLAAC

SLAAC applies to three types of addresses:

*   **Link-Local Addresses:** used for communication on a single link and never routed. The host forms them by itself, without a router.
*   **Unique Local Addresses:** used inside private networks and not routable on the internet. They can be configured using SLAAC when the router announces a unique local prefix.
*   **Global Unicast Addresses:** routable on the internet. They can be configured using SLAAC or DHCPv6.

## Benefits of SLAAC

SLAAC provides:

*   **Simplicity:** hosts configure themselves from the information in the RA.
*   **No DHCP server required:** there is one less service to manage.
*   **Scalability:** no server has to keep a state for each address, so it works with a very large number of hosts.

## SLAAC vs. DHCPv6

SLAAC is stateless: no server keeps track of the addresses. DHCPv6 can be stateful, when it assigns addresses, or stateless, when it provides only options.

SLAAC is a good choice where simplicity and scalability matter. Stateful DHCPv6 is a good choice where more control over address allocation is required.

## Conclusion

SLAAC lets a host build its own addresses from a /64 prefix announced by the router, without a DHCP server. Modern systems no longer derive the address from the MAC, which protects privacy. On networks with untrusted devices, enable RA Guard on the switches.
