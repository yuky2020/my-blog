---
title: "BGP Security: RPKI"
description: "A technical overview of Resource Public Key Infrastructure (RPKI) and how origin validation protects BGP routing."
slug: "bgp-security-rpki"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
    - Security
tags:
    - BGP Security
    - RPKI
    - BGP
image: "cover-en.jpg"
---

## Introduction to BGP Security and RPKI

The Border Gateway Protocol (BGP) exchanges routing information between autonomous systems (ASes) on the internet, but it lacks built-in cryptographic verification. As a result, BGP is vulnerable to disruptions such as BGP hijacking and BGP route leaks.

Resource Public Key Infrastructure (RPKI) is a public key infrastructure designed to validate the authenticity of BGP route origin announcements. RPKI origin validation stops many BGP hijacks, but not route leaks.

## How RPKI Works

RPKI establishes a chain of trust rooted at the Regional Internet Registries (RIRs), which allocate IP address space and AS numbers. RIRs issue digital certificates to resource holders, who use them to sign Route Origin Authorizations (ROAs). A ROA is a digitally signed object authorizing a specific AS to originate a prefix up to a defined maximum prefix length.

The BGP router does not verify ROA signatures itself. Instead, a validator checks the cryptographic signatures and sends the router a list of validated entries containing each prefix, its maximum length, and its authorized origin AS. When the router receives a BGP announcement, it evaluates it against this list and assigns one of three states:

*   **Valid:** a matching entry authorizes the origin AS and the announced prefix length does not exceed the ROA max length.
*   **Invalid:** a covering entry exists, but either the origin AS does not match or the announced prefix is more specific than the ROA max length.
*   **NotFound:** no covering ROA entry exists for the prefix.

## RPKI Components

The RPKI architecture consists of four main components:

*   **Regional Internet Registries (RIRs):** the trust anchors of RPKI, issuing digital certificates for allocated IP prefixes and AS numbers.
*   **Certificate Authorities (CAs):** entities that issue digital certificates along the chain of trust.
*   **Relying Parties (RPs):** validators (such as Routinator or rpki-client) that download RPKI repositories, verify signatures, and pass the validated prefix, max length, and origin AS list to routers over the RTR protocol.
*   **RPKI Cache:** the local validated dataset produced by the RP and queried by routers for route origin validation.

## Benefits of RPKI

RPKI provides several practical security improvements:

*   **Limits BGP hijacking:** origin validation rejects announcements from an unauthorized AS. An attacker who forges the legitimate origin AS in the AS path can still bypass origin validation.
*   **Stops many mistakes:** a mistyped prefix or wrong origin becomes *Invalid* and can be dropped. Route leaks are different because the origin AS remains correct, so origin validation does not detect them; BGP roles (RFC 9234) and ASPA address that case.
*   **Strengthens internet routing security:** broader validation makes it harder to disrupt BGP with unauthorized origin announcements.

## Challenges of RPKI

Key challenges in RPKI adoption include:

*   **Deployment:** many large networks now drop *Invalid* routes, but coverage remains incomplete because protection requires both the prefix holder (creating ROAs) and transit or peer networks along the path (enforcing validation).
*   **Complexity:** operating RPKI infrastructure and maintaining accurate ROAs adds operational overhead.
*   **NotFound routes:** a prefix not covered by any ROA evaluates to *NotFound*. Routers normally accept *NotFound* routes, leaving those prefixes unprotected against origin hijacking.

## Conclusion

RPKI uses signed ROAs and off-router validators to classify BGP announcements as Valid, Invalid, or NotFound. Origin validation stops many hijacks and configuration errors, though full protection still depends on widespread deployment and complementary mechanisms for route leaks.
