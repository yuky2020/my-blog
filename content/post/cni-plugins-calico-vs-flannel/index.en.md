---
title: "CNI Plugins: Calico vs. Flannel"
description: "A technical comparison of two popular CNI plugins for Kubernetes: Calico and Flannel."
slug: "cni-plugins-calico-vs-flannel"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
    - Cloud
tags:
    - CNI
    - Calico
    - Flannel
    - Kubernetes Networking
image: "cover-en.jpg"
---

## Introduction to CNI Plugins

The Container Network Interface (CNI) is a specification for configuring network interfaces for Linux containers. Kubernetes uses it to configure the network of pods. Several CNI plugins are available, each with a different set of features. Calico and Flannel are two of the most popular.

## Calico

Calico is a CNI plugin that provides a Layer 3 network for Kubernetes. It can route traffic between pods with BGP, without encapsulation, or use a VXLAN or IP-in-IP overlay. It also has an optional eBPF data plane.

### Calico Architecture

The main components are:

*   **Felix:** a daemon that runs on each node of the cluster and programs the network on that node.
*   **BGP Speaker:** when BGP is used, it advertises the routes to the pods on its node to the other nodes in the cluster.
*   **Datastore:** it stores the state of the Calico network. Today the default is the Kubernetes API; etcd is optional.

### Calico Features

Calico provides:

*   **Performance:** without an overlay there is no encapsulation overhead, and the eBPF data plane is available as an option.
*   **Security:** it enforces network policies and supports encryption.
*   **Interoperability:** it works with other networking solutions, such as Istio and MetalLB.

## Flannel

Flannel is a CNI plugin that provides a simple network for Kubernetes. It gives each node a subnet, from which the pods take their addresses, and carries traffic between nodes through an overlay, or through plain routes with the host-gw backend.

### Flannel Architecture

The main components are:

*   **flanneld:** a daemon that runs on each node of the cluster, obtains the node's subnet and sets up the network towards the other nodes.
*   **Datastore:** it stores the state of the Flannel network. Today the default is the Kubernetes API; etcd is optional.

### Flannel Backends

Flannel supports several backends, including:

*   **VXLAN:** a network virtualization overlay that encapsulates Layer 2 Ethernet frames in UDP packets.
*   **host-gw:** it uses the host's routing table to route traffic between pods, without encapsulation.
*   **UDP:** it encapsulates traffic in UDP packets and is meant only for debugging.

### Flannel Features

Flannel provides:

*   **Simplicity:** it is easy to install and use.
*   **Flexibility:** it supports several backends.
*   **Interoperability:** it works with other networking solutions.

Flannel does not enforce NetworkPolicy. This is the main practical difference from Calico.

## Calico vs. Flannel

| Feature | Calico | Flannel |
|---|---|---|
| Network Model | Layer 3, routed or overlay | One subnet per node, overlay or plain routes |
| Routing | BGP, VXLAN, IP-in-IP | VXLAN, host-gw, UDP (debugging only) |
| Security | NetworkPolicy: yes | NetworkPolicy: no |
| Simplicity | Medium | High |

## Conclusion

Calico suits clusters that need network policies, BGP routing or a large number of nodes. Flannel suits clusters where a simple network is enough. If NetworkPolicy must be enforced, Flannel alone is not sufficient.
