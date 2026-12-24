---
title: "A Deep Dive into the ONOS SDN Controller"
description: "A technical exploration of the ONOS SDN Controller, a distributed open source platform that is worth studying today more than deploying."
slug: "onos-sdn-controller"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - ONOS
    - SDN
    - SDN Controller
image: "cover-en.jpg"
---

## Introduction to ONOS

ONOS (Open Network Operating System) is an open source SDN controller designed for service provider networks, with high availability, scalability and performance as its goals. It was developed under the Open Networking Foundation (ONF), which merged into the Linux Foundation at the end of 2023.

ONOS development has slowed a lot. Today it is a project to study, because its distributed design is instructive, and not a first choice for a new network.

## ONOS Architecture

ONOS is a distributed system: several instances of the controller run on separate servers and work together as a cluster. Adding instances increases the capacity of the controller.

The architecture is also modular. The most important parts are:

*   **The Core:** provides the basic services needed by all the other subsystems.
*   **The Southbound Interface:** communicates with the network devices. ONOS supports several southbound protocols, including OpenFlow, NETCONF and OVSDB.
*   **The Northbound Interface:** exposes the capabilities of the controller to applications. ONOS provides a RESTful API to manage the controller and the network.
*   **The Application Layer:** where the network applications run, for example for network virtualization, security and traffic engineering.

## High Availability

ONOS replicates its important data structures across several servers. If one server fails, another instance can take over the devices it was managing.

The main techniques are:

*   **Leader election:** mastership is elected per device. For each device one instance is the master and others can be on standby, so different instances are masters of different devices. There is no single master for the whole controller.
*   **Data replication:** the important data structures are copied across multiple servers.
*   **Failure detection:** the cluster detects when a server has failed, so that mastership can move to another instance.

## Scalability

ONOS scales out by dividing data and work among the servers of the cluster. It uses:

*   **Distributed data store:** the state is held by the cluster and not by a single server.
*   **Asynchronous communication:** instances exchange data without blocking while they wait for an answer.
*   **Load balancing:** the load is distributed across the servers, for example by sharing out the mastership of the devices.

## Performance

For performance ONOS relies on:

*   **In-memory data store:** the important data structures are kept in memory.
*   **Asynchronous communication:** operations do not block while waiting for others to finish.
*   **Multi-threading:** the controller uses multiple CPU cores.

## Conclusion

ONOS shows how an SDN controller can be distributed over several servers, with mastership elected device by device and replicated state. It remains a good project to study. For a new network, the slowdown in its development is a reason to look at other options first.
