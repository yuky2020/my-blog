---
title: "A Deep Dive into the OpenDaylight SDN Controller"
description: "A technical exploration of the OpenDaylight SDN Controller, a modular open source platform for network automation."
slug: "opendaylight-sdn-controller"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - OpenDaylight
    - SDN
    - SDN Controller
image: "cover-en.jpg"
---

## Introduction to OpenDaylight

OpenDaylight is an open source SDN controller and a project of the Linux Foundation. It is a modular and extensible platform for network automation, and it can manage both physical and virtual network devices.

## OpenDaylight Architecture

The architecture is built around the Model-Driven Service Abstraction Layer (MD-SAL), a data-centric middleware. Components do not call each other directly: they communicate through data and services described by common models.

The main parts are:

*   **The MD-SAL:** the heart of the controller. It provides the common data model, written in YANG, to all the other components.
*   **The Southbound Plugins:** they communicate with the network devices, each one through a specific protocol, and hide the protocol details from the rest of the controller.
*   **RESTCONF (northbound):** the interface that external applications use to read and change the data in the MD-SAL over HTTP.
*   **The Application Layer:** where the network applications run, for example for network virtualization, security and traffic engineering.

## The Model-Driven Service Abstraction Layer (MD-SAL)

The MD-SAL is based on YANG, a standard language for modeling configuration and state data.

It provides two main data stores:

*   **The Configuration Data Store:** contains the desired state of the network, which the controller tries to achieve.
*   **The Operational Data Store:** contains the actual state of the network, as reported by the devices.

The MD-SAL also provides a notification service, so that components can be told when the data changes.

## The Southbound Plugins

Each southbound plugin communicates with a particular type of network device and presents it to the MD-SAL through YANG models. This lets the controller manage different devices in a consistent way.

The supported plugins include:

*   **OpenFlow:** manages switches that support OpenFlow.
*   **NETCONF:** manages devices that support the NETCONF protocol.
*   **OVSDB:** manages Open vSwitch databases.

## The Service Abstraction Layer (SAL)

Older descriptions of OpenDaylight mention a separate Service Abstraction Layer with its own API. That was the API-driven SAL (AD-SAL), which was removed years ago. Its place was taken by the MD-SAL, and common services are now expressed as YANG models and data.

The functions usually associated with this layer are:

*   **Topology:** a map of the network, kept up to date by the components that discover it.
*   **Inventory:** the list of the devices known to the controller.
*   **Policy:** the rules to apply on the network, handled by applications that run on top of the MD-SAL.

## Conclusion

OpenDaylight is best understood starting from the MD-SAL: YANG models in the center, southbound plugins towards the devices and RESTCONF towards the applications. Anyone reading old documentation should check whether it still refers to the AD-SAL, which no longer exists.
