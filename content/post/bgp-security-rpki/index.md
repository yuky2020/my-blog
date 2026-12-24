---
title: "A Deep Dive into BGP Security: RPKI"
description: "A technical exploration of Resource Public Key Infrastructure (RPKI), a framework for securing the internet's routing infrastructure."
slug: "bgp-security-rpki"
date: 2026-01-25T10:00:00+02:00
categories:
    - Networking
    - Security
tags:
    - BGP Security
    - RPKI
    - BGP
image: "cover.png"
---

## Introduction to BGP Security and RPKI

The Border Gateway Protocol (BGP) is the routing protocol that is used to exchange routing information between autonomous systems (ASes) on the internet. BGP is a very important protocol, but it is also a very insecure protocol. There are a number of different attacks that can be used to disrupt BGP, such as BGP hijacking and BGP route leaks.

Resource Public Key Infrastructure (RPKI) is a framework for securing the internet's routing infrastructure. It is a public key infrastructure that is used to validate the authenticity of BGP route announcements. RPKI origin validation stops many BGP hijacks, but not route leaks.

This article will provide a technical deep dive into BGP security and RPKI, exploring how RPKI works, how it is used, and the benefits that it provides.

## How RPKI Works

RPKI works by using a public key infrastructure to create a chain of trust. The chain of trust starts with the Regional Internet Registries (RIRs). The RIRs are responsible for allocating IP addresses and AS numbers.

The RIRs issue digital certificates to the organizations that they have allocated IP addresses and AS numbers to. These certificates are used to sign Route Origin Authorizations (ROAs). A ROA is a digitally signed object that authorizes an AS to originate a particular prefix.

When a BGP router receives a BGP route announcement, it can use RPKI to validate the authenticity of the announcement. The router will first check to see if there is a ROA for the prefix in the announcement. If there is a ROA, the router will then check to see if the AS number in the ROA matches the AS number in the BGP route announcement. If the AS numbers match, the router will then check to see if the ROA is valid. If the ROA is valid, the router will then accept the BGP route announcement.

## RPKI Components

The RPKI architecture is made up of a number of different components:

*   **Regional Internet Registries (RIRs):** The RIRs are the root of the RPKI chain of trust. They are responsible for issuing digital certificates to the organizations that they have allocated IP addresses and AS numbers to.
*   **Certificate Authorities (CAs):** CAs are responsible for issuing digital certificates.
*   **Relying Parties (RPs):** RPs are the validators (such as Routinator or rpki-client): software that downloads the RPKI repositories, checks the signatures and passes the result to the routers over the RTR protocol.
*   **RPKI Cache:** The RPKI cache is a local copy of the RPKI repository. It is produced by the RP, and routers query it to validate BGP route announcements.

## Benefits of RPKI

RPKI provides a number of benefits, including:

*   **Limits BGP hijacking:** origin validation rejects announcements that come from the wrong AS. An attacker who forges the correct origin AS in the path still gets through.
*   **Stops many mistakes:** a mistyped prefix or a wrong origin becomes *Invalid* and can be dropped. Route leaks are different: the origin is still correct, so origin validation does not see them. BGP roles (RFC 9234) and ASPA address that case.
*   **Improves the security of the internet's routing infrastructure:** RPKI improves the security of the internet's routing infrastructure by making it more difficult for attackers to disrupt BGP.

## Challenges of RPKI

There are a number of challenges that need to be addressed in RPKI, including:

*   **Deployment:** many large networks now drop *Invalid* routes, but coverage is still incomplete: protection depends on both the prefix owner (ROA) and the networks along the path (validation).
*   **Complexity:** RPKI is a complex technology, and it can be difficult to deploy and manage.
*   **NotFound routes:** a prefix that is not covered by any ROA is *NotFound*. Routers normally accept it, so it gets no protection from hijacking.

## Conclusion

RPKI is a framework for securing the internet's routing infrastructure. It is a public key infrastructure that is used to validate the authenticity of BGP route announcements. RPKI origin validation stops many BGP hijacks, but not route leaks. As RPKI becomes more widely deployed, it will help to make the internet's routing infrastructure more secure.
