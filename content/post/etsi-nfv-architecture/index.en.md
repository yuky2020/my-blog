---
title: "The ETSI NFV Architecture"
description: "The ETSI framework for network function virtualization: NFVI, VNFs, MANO and the reference points between them."
slug: "etsi-nfv-architecture"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - ETSI NFV
    - NFV
    - Network Virtualization
image: "cover-en.jpg"
---

## Introduction to ETSI NFV

The European Telecommunications Standards Institute (ETSI) has developed a standardized framework for Network Function Virtualization (NFV). It is a high-level functional architecture that defines the key components of an NFV solution and the interfaces between them.

## ETSI NFV Architectural Framework

The framework is made up of three main domains:

*   **Network Functions Virtualization Infrastructure (NFVI):** the physical hardware and software resources on which the virtualized network functions run.
*   **Virtualized Network Functions (VNFs):** the software implementations of network functions, such as firewalls, load balancers and routers.
*   **Management and Orchestration (MANO):** the domain that manages and orchestrates the NFVI and the VNFs.

## Network Functions Virtualization Infrastructure (NFVI)

The NFVI is made up of three main components:

*   **Hardware Resources:** the compute, storage and networking resources used to run the VNFs.
*   **Virtualization Layer:** it abstracts the hardware resources and creates a virtual environment for the VNFs. It is typically a hypervisor, such as KVM or VMware ESXi.
*   **Virtual Resources:** the virtual compute, storage and networking that the virtualization layer makes available to the VNFs.

The Virtualized Infrastructure Manager (VIM), which controls these resources, is not part of the NFVI: it belongs to MANO.

## Virtualized Network Functions (VNFs)

VNFs run on top of the NFVI and can be instantiated and scaled on demand. They are typically packaged as virtual machines (VMs) or containers. Their lifecycle is managed by a VNF Manager (VNFM).

## Management and Orchestration (MANO)

MANO is made up of three main components:

*   **NFV Orchestrator (NFVO):** manages the lifecycle of network services, which combine several VNFs, and authorizes the use of NFVI resources.
*   **VNF Manager (VNFM):** manages the lifecycle of the VNFs, including instantiation, scaling and termination.
*   **Virtualized Infrastructure Manager (VIM):** manages the hardware and software resources of the NFVI.

## ETSI NFV Reference Points

Reference points are the interfaces between the components of the architecture. The most important are:

*   **Or-Vnfm:** between the NFVO and the VNFM. The NFVO uses it to coordinate the lifecycle of the VNFs with the VNFM.
*   **Vi-Vnfm:** between the VIM and the VNFM. The VNFM uses it for the virtual resources that the VNFs need.
*   **Or-Vi:** between the NFVO and the VIM. The NFVO uses it to manage the resources of the NFVI.
*   **Ve-Vnfm:** between the VNF, or its Element Manager (EM), and the VNFM.
*   **Nf-Vi:** between the NFVI and the VIM.

## Conclusion

The ETSI architecture separates the infrastructure (NFVI), the network functions (VNFs) and their management (MANO). The reference points define how these parts talk to each other. Service providers and enterprises use it as a common model for building virtualized networks.
