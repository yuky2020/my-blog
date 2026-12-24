---
title: "A Deep Dive into the OpenFlow Protocol"
description: "How the OpenFlow protocol works: architecture, flow tables, message types, and where it stands today in Software-Defined Networking (SDN)."
slug: "openflow-protocol"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - OpenFlow
    - SDN
    - Networking Protocols
image: "cover-en.jpg"
---

## Introduction to OpenFlow

OpenFlow is one of the founding protocols of Software-Defined Networking (SDN). It gives a central SDN controller a standard way to program the forwarding plane of network devices such as switches and routers. Separating the control plane from the data plane is the core idea of SDN, and OpenFlow is the best-known protocol that implements it.

## OpenFlow Architecture

The OpenFlow architecture has three main components:

*   **OpenFlow Controller:** Software running on a server that decides how traffic should be forwarded.
*   **OpenFlow Switch:** The network device that forwards traffic according to the rules pushed by the controller.
*   **OpenFlow Protocol:** The language the controller and the switch use to talk to each other.

The channel between controller and switch can be protected with TLS, but TLS is optional in the specification and is often left off. Enable it: whoever can write to that channel can reprogram the network.

## The OpenFlow Flow Table

The heart of an OpenFlow switch is the flow table, a list of flow entries that tell the switch what to do with a given type of traffic. Since OpenFlow 1.1 a switch can have several flow tables, which a packet goes through as a pipeline. A flow entry has three main parts:

*   **Match Fields:** The fields compared with incoming packets, such as source and destination MAC addresses, source and destination IP addresses, TCP/UDP port numbers, and VLAN ID.
*   **Priority:** The order in which entries are matched. Higher priority entries win over lower priority ones.
*   **Instructions:** What to do with a matching packet, for example forward it to a port, drop it, modify its headers, or send it to another table in the pipeline.

In OpenFlow 1.3 and later, a packet that matches no entry is dropped by default. To send it to the controller instead, the table needs an explicit table-miss entry that says so.

## OpenFlow Message Types

The protocol defines three types of messages:

*   **Controller-to-Switch Messages:** Sent by the controller to manage the switch, query its capabilities, and add, modify, or delete flow entries.
*   **Asynchronous Messages:** Sent by the switch to notify the controller of events, such as a port going down or a packet handed over by a table-miss entry.
*   **Symmetric Messages:** Sent by either side, for things like keep-alives and errors.

## A Closer Look at Controller-to-Switch Messages

These are the messages that let the controller program the forwarding plane. The most important ones are:

*   **OFPT_FEATURES_REQUEST:** Asks the switch for its capabilities. The switch answers with an `OFPT_FEATURES_REPLY` message, which describes the switch and the features it supports. Since OpenFlow 1.3 this reply no longer contains the ports: the controller gets them with a multipart `PORT_DESC` message.
*   **OFPT_FLOW_MOD:** Adds, modifies, or deletes flow entries in a flow table.
*   **OFPT_PACKET_OUT:** Sends a packet out of a given port on the switch. It is useful for sending ARP requests or injecting traffic into the network.

## A Closer Look at Asynchronous Messages

Asynchronous messages let the switch report to the controller without being asked. The most important ones are:

*   **OFPT_PACKET_IN:** Hands a packet to the controller, typically because it matched no other entry and the table-miss entry sends it there. The controller decides what to do with it and can install a new flow entry for similar packets.
*   **OFPT_PORT_STATUS:** Reports a change in the status of a port, such as a port going down or coming up.
*   **OFPT_FLOW_REMOVED:** Reports that a flow entry has been removed, for example because its idle timeout expired. The switch sends it only for entries that the controller installed with the flag requesting this notification.

## Conclusion

OpenFlow showed that a central controller can program the forwarding plane of many devices through a standard protocol. Today it is little used outside Open vSwitch and research, and P4, gNMI and NETCONF have taken its place. It is still a good way to understand how SDN separates control from forwarding.
