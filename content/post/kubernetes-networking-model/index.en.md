---
title: "The Kubernetes Networking Model"
description: "How containers, pods and services communicate in a Kubernetes cluster, and the role of CNI plugins and service discovery."
slug: "kubernetes-networking-model"
date: 2026-01-25T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
    - Cloud
tags:
    - Kubernetes Networking
    - CNI
    - Service Discovery
image: "cover-en.jpg"
---

## Introduction to the Kubernetes Networking Model

The Kubernetes networking model is a set of rules that defines how containers, pods and services communicate with each other in a cluster. It is designed to be simple and flat.

## Key Principles of the Kubernetes Networking Model

The model is based on a few key principles:

*   **Every pod gets its own IP address:** each pod has an address that is unique in the cluster. This makes communication between pods simpler and network problems easier to debug.
*   **Pods can communicate with all other pods without NAT:** pods reach each other directly, without Network Address Translation (NAT).
*   **Services provide a stable endpoint for a set of pods:** a service has a stable IP address and port, so clients can reach the pods behind it even while they are created and destroyed.

## Types of Communication in a Kubernetes Cluster

The model covers four types of communication:

*   **Container-to-container communication:** containers in the same pod share the same network namespace and communicate over localhost.
*   **Pod-to-pod communication:** pods communicate directly, using their IP addresses.
*   **Pod-to-service communication:** pods use the service's IP address and port, and the traffic is load balanced across the pods of the service.
*   **External-to-service communication:** external clients can reach a service only if it is exposed outside the cluster. They use its external IP address and port, and the traffic is load balanced across the pods of the service.

## The Container Network Interface (CNI)

The Container Network Interface (CNI) is a specification for configuring network interfaces for Linux containers. Kubernetes uses it to configure the network of pods.

Several CNI plugins are available, each with a different set of features. Some of the most popular are:

*   **Calico:** a scalable network with support for network policies.
*   **Flannel:** a simple and easy-to-use network.
*   **Cilium:** a network based on eBPF, with support for network policies.

Weave Net, often mentioned in older guides, is no longer maintained: Weaveworks, the company behind it, closed in 2024.

The choice of plugin also affects security: a NetworkPolicy works only if the CNI plugin enforces it. Flannel, for example, does not.

## Service Discovery

Service discovery is the process of finding the IP address of a service. Kubernetes provides two mechanisms:

*   **DNS:** a DNS service in the cluster resolves the names of services to their IP addresses.
*   **Environment variables:** a set of variables in the pod's containers gives the IP address and port of the services.

## Conclusion

The Kubernetes model rests on a few rules: one IP address per pod, no NAT between pods, and services as stable endpoints. The CNI plugin implements the pod network. Before relying on NetworkPolicy, check that the chosen plugin enforces it.
