---
title: "Cisco ACI (Application Centric Infrastructure)"
description: "A technical overview of Cisco ACI architecture, components, and policy-based data center automation."
slug: "cisco-aci"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - Cisco ACI
    - SDN
    - Data Center Networking
image: "cover-en.jpg"
---

## Introduction to Cisco ACI

Cisco Application Centric Infrastructure (ACI) is a policy-based automation architecture for data center networks. It provides centralized management and policy-driven application profiles to configure and operate the fabric consistently.

## Cisco ACI Architecture

Cisco ACI uses a two-layer spine-leaf topology composed of spine switches and leaf switches. Servers connect to the leaf switches, and each leaf connects to the spine switches, with no direct links between leaves or between spines.

Spines and leaves run a VXLAN overlay over an IS-IS underlay, using COOP and MP-BGP. The fabric is managed centrally by the Application Policy Infrastructure Controller (APIC), which handles configuration, policy distribution, and monitoring. Because forwarding stays on the switches, traffic keeps flowing even if the APIC cluster goes down.

## Key Components of Cisco ACI

The Cisco ACI architecture includes the following core components:

*   **Application Policy Infrastructure Controller (APIC):** the centralized controller cluster that serves as the single management point for the fabric.
*   **Spine Switches:** the core layer of the fabric, forwarding traffic between leaf switches.
*   **Leaf Switches:** the edge layer of the fabric, connecting servers and external networks.
*   **Application Profiles:** logical containers that define an application's networking requirements by grouping endpoint groups (EPGs), contracts, and policies.
*   **Endpoint Groups (EPGs):** collections of endpoints (physical servers, virtual machines, or containers) that share the same networking requirements. Endpoints in the same EPG can communicate with each other by default.
*   **Contracts:** policy rules defining which EPGs can communicate and over which protocols. By default, EPGs cannot talk to each other without a contract.

## Policy-Based Automation

Cisco ACI configures and operates the network through centralized policies. Administrators define policies on the APIC, which pushes them down to the fabric switches. This approach simplifies day-to-day operations and automates routine configuration tasks.

## Application Centricity

Instead of configuring ports and VLANs device by device, ACI organizes network configuration around application requirements. Grouping workloads into EPGs and connecting them with contracts makes deployment and lifecycle changes easier to manage consistently.

## Benefits of Cisco ACI

Key operational benefits of Cisco ACI include:

*   **Simplified management:** a single control point manages configuration and monitoring across the fabric.
*   **Increased agility:** reusable profiles and contracts speed up application deployment.
*   **Improved security:** inter-EPG communication is denied by default and allowed only through explicit contracts.
*   **Reduced costs:** policy automation cuts down repetitive manual configuration work.

## Conclusion

Cisco ACI combines a VXLAN spine-leaf fabric with centralized, policy-based management through the APIC. By organizing workloads into Application Profiles, EPGs, and explicit contracts, it standardizes data center provisioning while keeping the data plane independent of controller availability.
