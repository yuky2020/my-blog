---
title: "VMware NSX Overview"
description: "Architecture, GENEVE network virtualization, micro-segmentation, and automation in VMware NSX."
slug: "vmware-nsx"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - VMware NSX
    - SDN
    - Network Virtualization
image: "cover-en.jpg"
---

## Introduction to VMware NSX

VMware NSX (developed by VMware, part of Broadcom since November 2023) is a network virtualization and security platform for the software-defined data center (SDDC). It decouples virtual networks from physical switching and routing so virtualized workloads can be managed centrally.

## VMware NSX Architecture

NSX builds virtual networks on top of an existing physical network. These virtual networks are isolated from each other and configured independently, while still depending on the physical underlay to carry traffic.

The architecture consists of three main components:

*   **NSX Manager:** the centralized management and control plane cluster. Since NSX-T 2.4 (the platform is now called simply NSX), the controller functions have been merged into the NSX Manager cluster, which handles configuration, policy enforcement, monitoring, and virtual routing and switching state.
*   **NSX Edge:** provides gateway and forwarding services between virtual networks and the physical network.
*   **Distributed Firewall:** a firewall built into the hypervisor that enforces security policies directly at the virtual machine level.

## Network Virtualization

Network virtualization lets operators create multiple logical networks over a shared physical infrastructure. Each virtual network is isolated from the others and managed independently, though all overlay traffic still relies on the physical network underneath.

NSX (formerly NSX-T) uses GENEVE as its overlay encapsulation protocol to build virtual Layer 2 networks on top of a Layer 3 underlay. VXLAN, which encapsulates Layer 2 Ethernet frames in Layer 3 UDP packets, was used by NSX for vSphere, which reached end of support in January 2022.

## Micro-segmentation

Micro-segmentation applies fine-grained security policies to individual virtual machines rather than relying only on network-level perimeter controls.

In NSX, this is implemented by the Distributed Firewall inside the hypervisor, which inspects traffic and enforces policies at the virtual machine interface.

## Automation

NSX exposes a RESTful API to automate network and security provisioning, reducing manual configuration work. It integrates with external automation platforms such as VCF Automation (formerly vRealize Automation) and Ansible.

## Benefits of VMware NSX

Key operational advantages include:

*   **Faster provisioning:** virtual networks and policies can be deployed alongside new applications without manual changes to physical switches.
*   **Granular security:** hypervisor-level policy enforcement limits traffic between workloads (a firewall alone does not deliver a complete "never trust, always verify" architecture, but it provides the enforcement layer for segmentation).
*   **Lower operational effort:** API-driven automation replaces repetitive manual tasks.
*   **Centralized management:** a single cluster manages virtual networking and security across the data center.

## Conclusion

VMware NSX provides GENEVE-based network virtualization, hypervisor-level micro-segmentation, and API-driven automation over existing physical networks. With controllers consolidated into the NSX Manager cluster and integrations such as VCF Automation and Ansible, it centralizes virtual network operations across the data center.
