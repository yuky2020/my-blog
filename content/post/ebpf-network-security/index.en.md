---
title: "eBPF for network security"
description: "eBPF runs safe programs inside the Linux kernel, with no modules or patches. Filtering, observing and enforcing policy on traffic at kernel speed: how XDP stops packets and how eBPF gives deep visibility."
slug: "ebpf-network-security"
date: 2026-10-07T09:00:00+02:00
lastmod: 2026-10-07T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Linux
    - Network Observability
keywords:
    - eBPF
    - XDP
    - sicurezza kernel Linux
    - Cilium
    - osservabilità di rete
image: "cover-en.jpg"
toc: true
links:
  - title: "ebpf.io — introduzione a eBPF"
    description: "The official overview of the eBPF project."
    website: https://ebpf.io/what-is-ebpf/
  - title: "kernel.org — documentazione BPF"
    description: "The documentation of BPF and the verifier in the Linux kernel."
    website: https://docs.kernel.org/bpf/
  - title: "Cilium"
    description: "Networking and security for Kubernetes built on eBPF."
    website: https://cilium.io/
---

## Why it matters

Traditionally, to change how the Linux kernel handles packets you had to write a kernel
module (risky, a bug crashes the whole machine) or accept the speed and
limits of netfilter. **eBPF** opens a third way: running small programs **inside the kernel**,
checked for safety, attached to precise points of the network path. It is the technology behind
tools such as Cilium, Falco and the new generation of firewalls and observability. For network
security it means filtering, seeing and enforcing policy at kernel speed, with no blind spots.

## What eBPF is, in short

An eBPF program is loaded from user space, passed to a **verifier** that proves it is
safe (no infinite loops, no out-of-bounds memory access) and then compiled
(JIT) and run at a kernel **hook**. If it does not pass the verifier, it is not loaded: this is
the guarantee that sets eBPF apart from a kernel module.

```mermaid
flowchart LR
    U["eBPF program<br/>(user space)"] --> V{Verifier}
    V -->|safe| J["JIT + load"]
    V -->|rejected| X[Error]
    J --> H["Hook in the kernel<br/>(XDP, TC, kprobe, ...)"]
    H <-->|maps| U
    style V fill:#fde2e4,stroke:#e63946
```

**Maps** are data structures shared between the program in the kernel and user space:
that way a filter can count packets, keep lists of IPs, and be queried from outside.

## XDP: filtering before everything else

The most powerful hook for network security is **XDP (eXpress Data Path)**: it runs the eBPF
program in the network driver, **before** the packet enters the kernel stack. It is the earliest
possible point. An XDP program can return `XDP_DROP` and discard the packet at very low
cost, which is the basis of many high-performance DDoS mitigations (see
[Anatomy of a DDoS]({{< relref "post/ddos-anatomy-and-mitigation" >}})), because it discards malicious
packets before spending resources on them.

```c
// minimal XDP: drop all UDP traffic to port 53 from an IP in the blocklist
SEC("xdp")
int drop_dns_flood(struct xdp_md *ctx) {
    // ... Ethernet/IP/UDP parsing (omitted) ...
    if (udp->dest == bpf_htons(53) && in_blocklist(ip->saddr))
        return XDP_DROP;     // dropped in the driver, before the stack
    return XDP_PASS;         // carries on normally
}
```

The comparison with netfilter is sharp: an nftables rule acts after the packet has already entered
the stack; XDP stops it at first contact with the network card.

## Three security uses

1. **High-performance filtering (XDP)**: discard floods and malicious traffic at line rate.
2. **Deep observability**: attach hooks to syscalls and network events to see *which
   process* opens *which connection*. Tools such as Falco detect suspicious behaviour (a
   shell opening an outbound connection) that a network IDS does not see, because they tie the traffic
   to the process.
3. **Per-workload network policy (Cilium)**: in Kubernetes, apply rules based on the service's
   identity instead of its IP: pod IPs change all the time, identity does not.

## Watching connections with bpftrace

`bpftrace` lets you write small eBPF programs on the fly. To see every `connect()` call
(TCP, UDP and Unix sockets) and the process making it:

```bash
# trace every connect() call: command and PID
bpftrace -e 'tracepoint:syscalls:sys_enter_connect {
    printf("%s (pid %d) -> connessione\n", comm, pid);
}'
```

This kind of visibility (*which process* contacts *where*) is exactly what you lack if you
only look at traffic on the wire. It ties network activity to process identity.

## The verifier is the safety (and the limit)

The verifier is what makes eBPF safe to run in the kernel: it rejects programs that might
read arbitrary memory or never terminate. But it is also the limit: eBPF programs are not ordinary
C, they have tight constraints (size, bounded loops, checked accesses). Writing complex eBPF
is hard precisely because every program has to be *provably* safe, and that is a
trade-off worth accepting, because the alternative (a kernel module) offers no
guarantee at all.

## Lab

On a recent Linux kernel (5.x+) with `bpftrace` and `bpftool`:

1. Install `bpftrace` and run the one-liner above; in another terminal, open a
   connection (`curl`) and watch the event.
2. List the loaded eBPF programs: `bpftool prog show`.
3. (Advanced) Load a sample XDP program on an interface of the containerlab lab and
   check that it drops the chosen traffic with `XDP_DROP`.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> if eBPF runs in the kernel, isn't a malicious eBPF program a huge risk?</summary>
<p>It is the first legitimate worry, and the answer lies in the verifier and in privileges. First: loading
eBPF programs requires elevated privileges (historically <code>CAP_SYS_ADMIN</code>, today the more
granular <code>CAP_BPF</code> plus specific capabilities); an unprivileged user cannot do it.
Second: the verifier rejects up front programs that access memory out of bounds, that do not
terminate, or that use helpers not allowed for the hook type. So an eBPF program cannot
"do anything" the way a kernel module can: it works in a proven sandbox. The risk is not zero
(there have been bugs in the verifier itself, and it is a research target), but the security model is
radically stronger than that of kernel modules, which run with no checks at all.</p>
</details>
{{< /rawhtml >}}

## Conclusion

eBPF brings safe programmability to the heart of the kernel. For network security it means three things:
line-rate filters with XDP, visibility that ties traffic to processes, and policy based
on workload identity. The verifier is both the guarantee and the constraint. It is the foundation on which
the next generation of networking and security tools is being built, from Cilium to Falco.
