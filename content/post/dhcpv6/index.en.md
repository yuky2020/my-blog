---
title: "How DHCPv6 Works"
description: "DHCPv6 in detail: the four-message exchange, message types, options, and how it relates to SLAAC and Router Advertisements."
slug: "dhcpv6"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - IPv6
    - DHCPv6
    - Autoconfiguration
image: "cover-en.jpg"
---

## Introduction to DHCPv6

Dynamic Host Configuration Protocol for IPv6 (DHCPv6) is a client-server protocol that assigns IPv6 addresses and other configuration information to IPv6 hosts. It can be stateful, when the server assigns addresses and keeps track of the leases, or stateless, when it provides only options such as the DNS servers.

DHCPv6 does not provide the default gateway: hosts learn it from Router Advertisements.

## How DHCPv6 Works

Address assignment uses a four-message exchange, often abbreviated as SARR (Solicit, Advertise, Request, Reply). DORA (Discover, Offer, Request, Acknowledge) is the DHCPv4 equivalent. Clients use UDP port 546, servers UDP port 547.

1.  **Solicit:** the host sends a Solicit message to `ff02::1:2`, the multicast address of all DHCP relay agents and servers.
2.  **Advertise:** the DHCPv6 servers respond with an Advertise message, which contains an IPv6 address and other configuration information.
3.  **Request:** the host sends a Request message that identifies the server it has chosen.
4.  **Reply:** the chosen server responds with a Reply message, which contains the assigned IPv6 address and the other configuration information.

## DHCPv6 Messages

The most important DHCPv6 messages are:

*   **Solicit:** sent by a client to discover the DHCPv6 servers.
*   **Advertise:** sent by a server to offer an IPv6 address and other configuration information.
*   **Request:** sent by a client to request an address and other configuration information from a chosen server.
*   **Reply:** sent by a server to assign an address and other configuration information.
*   **Renew:** sent by a client to the server that assigned the address, to extend its lease.
*   **Rebind:** sent by a client to any available server to extend its lease, when the original server does not answer the Renew.
*   **Release:** sent by a client to give up its lease on an address.
*   **Decline:** sent by a client to tell the server that the assigned address is already in use on the link.

## DHCPv6 Options

DHCPv6 carries configuration information in options. The most important are:

*   **IA_NA (Identity Association for Non-temporary Addresses):** carries non-temporary IPv6 addresses.
*   **IA_TA (Identity Association for Temporary Addresses):** carries temporary IPv6 addresses.
*   **IA_PD (Identity Association for Prefix Delegation):** delegates a prefix to a router.
*   **DNS_SERVERS:** carries the IPv6 addresses of the DNS servers.
*   **DOMAIN_SEARCH:** carries the domain search list.

## Benefits of DHCPv6

DHCPv6 provides:

*   **Centralized management:** addresses and other configuration information are managed in one place.
*   **More control:** the administrator has more control over address allocation than with SLAAC.
*   **Prefix delegation:** a router can receive a whole prefix, which SLAAC cannot do. Temporary addresses, instead, are not exclusive to DHCPv6: SLAAC has them too (RFC 8981).

One limit matters in practice: Android does not support DHCPv6 address assignment (IA_NA), so a network that relies only on DHCPv6 for addresses leaves those devices out.

## Conclusion

DHCPv6 gives centralized control over addresses, options and delegated prefixes. It does not replace Router Advertisements, which are still needed for the default gateway. Before choosing it as the only source of addresses, check which clients are on the network, because Android does not support IA_NA.
