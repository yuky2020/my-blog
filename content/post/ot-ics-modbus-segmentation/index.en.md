---
title: "OT and ICS networks: Modbus/TCP, the Purdue model and segmentation"
description: "Why Modbus/TCP has no authentication, how a host on the plant network can write to PLCs, and how to defend with zones and conduits (IEC 62443), an industrial DMZ, nftables and Suricata rules, with a lab and solution."
slug: "ot-ics-modbus-segmentation"
date: 2026-12-16T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Firewall
    - IDS/IPS
    - Attacks
    - Hardening
keywords:
    - OT security
    - ICS
    - SCADA
    - Modbus
    - modello Purdue
    - IEC 62443
    - zone e conduit
image: "cover-en.jpg"
toc: true
math: true
links:
  - title: "NIST SP 800-82 Rev. 3 — Guide to Operational Technology (OT) Security"
    description: "NIST guidelines for protecting industrial control systems and OT networks."
    website: https://doi.org/10.6028/NIST.SP.800-82r3
  - title: "Modbus Application Protocol Specification V1.1b3"
    description: "The official protocol specification, function codes included."
    website: https://www.modbus.org/file/secure/modbusprotocolspecification.pdf
  - title: "Modbus/TCP Security"
    description: "The specification that adds TLS and authorisation to Modbus/TCP (port 802)."
    website: https://www.modbus.org/modbus-specifications
  - title: "Suricata — Modbus keywords"
    description: "The Modbus detection keywords in Suricata rules."
    website: https://docs.suricata.io/en/latest/rules/modbus-keyword.html
---

## Why it matters

On OT (*Operational Technology*) networks a packet does not move data, it moves metal: it opens a valve, stops a motor, changes a setpoint. Priorities and constraints are the reverse of IT: **availability and physical safety** come before confidentiality, devices live for 20 years, patches require plant shutdowns, and the protocols were born when the network was a serial cable inside a cabinet.

Modbus, from 1979, is the textbook case: no authentication, no encryption, no concept of a user. Whoever can reach TCP port 502 on a PLC can read and **write** registers and coils. The security of a plant therefore depends almost entirely on *who can talk to whom*: it is a segmentation problem, the same theme as [microsegmentation]({{< relref "post/network-microsegmentation" >}}) and [zero trust]({{< relref "post/zero-trust-architecture" >}}), with harsher constraints.

## How it works

The **Purdue model** (ISA-95) organises the plant into levels. IEC 62443 turns it into **zones** (groups of assets with the same security requirement) and **conduits** (the controlled channels between zones). Between IT and OT sits an industrial DMZ: no session should cross the boundary directly.

```mermaid
flowchart TB
    subgraph IT["Levels 4-5: Enterprise IT"]
        ERP[ERP / Office]
    end
    subgraph DMZ["Level 3.5: Industrial DMZ"]
        JH[Jump host + MFA]
        HIST[Historian replica]
    end
    subgraph OPS["Level 3: Operations"]
        SCADA[SCADA server]
    end
    subgraph CTRL["Levels 1-2: Control"]
        HMI[HMI]
        PLC[PLC Modbus/TCP :502]
    end
    ERP -->|conduit 1: HTTPS| HIST
    ERP -->|conduit 2: RDP/SSH| JH
    JH --> SCADA
    SCADA -->|conduit 3: Modbus read/write only| PLC
    HMI --> PLC
```

Modbus/TCP wraps a PDU in a 7-byte **MBAP** header: *transaction id*, *protocol id*, *length*, *unit id*; then comes the **function code** (`0x03` read holding registers, `0x05` write single coil, `0x10` write multiple registers…). Reading $n$ registers costs a 12-byte request and a $9 + 2n$ byte response. With $N$ PLCs polled every $T$ seconds, legitimate traffic is almost constant:

$$B = \frac{8\,N\,\big(12 + 9 + 2n\big)}{T}\ \text{bit/s}$$

With $N=40$, $n=100$, $T=1$ s you get about $70$ kbit/s: very little, but **regular**. That is an advantage for the defender: traffic this predictable lends itself to a tight allowlist and to anomaly detection (periodicity, function code, sources).

## The attack

Anyone with a foot in the control network (an infected maintenance laptop, a vendor VPN, an IT host with a route to level 2) does not even need to exploit a vulnerability. First reconnaissance with `nmap` and the Modbus script, then the write with a few lines of Python:

```bash
nmap -Pn -p 502 --script modbus-discover 10.20.1.0/24
```

```python
import socket, struct

PLC = ("10.20.1.11", 502)
# MBAP: transaction=1, protocol=0, length=6, unit=1
# PDU : function 0x05 (write single coil), coil 0x0003, value ON (0xFF00)
adu = struct.pack(">HHHBBHH", 1, 0, 6, 1, 0x05, 3, 0xFF00)

with socket.create_connection(PLC, timeout=3) as s:
    s.sendall(adu)
    print(s.recv(32).hex())   # echo of the request = write accepted
```

The PLC replies with an echo of the request and turns the coil on. There is no login to brute force and no token to steal: the network **is** the access control. A sneakier variant: read the registers continuously to map the process, then write just a few values in a targeted way (*stealth manipulation*) that trips no threshold alarms. At level 2, [layer 2 attacks]({{< relref "post/layer2-attacks-arp-spoofing" >}}) also apply, to intercept and alter the responses the HMI shows the operator.

## The defence

**1. Zones and conduits with default-deny.** The zone firewall admits only the flows in the communication matrix: the SCADA server and the HMIs talk to the PLCs on 502, nothing else. (At this level the firewall does not tell reads from writes: that takes point 2.) PLCs must have no way out to the Internet or to IT ([egress filtering]({{< relref "post/egress-filtering-data-exfiltration" >}})).

```text {hl_lines=[8,9,10,11]}
table inet ot_zone {
  set scada  { type ipv4_addr; elements = { 10.20.0.10 } }
  set hmi    { type ipv4_addr; elements = { 10.20.0.21, 10.20.0.22 } }
  set plc    { type ipv4_addr; elements = { 10.20.1.11, 10.20.1.12 } }
  chain forward {
    type filter hook forward priority 0; policy drop;
    ct state established,related accept
    ip saddr @scada ip daddr @plc tcp dport 502 accept
    ip saddr @hmi   ip daddr @plc tcp dport 502 accept
    ip saddr @plc ct state new log prefix "OT-PLC-NEW-OUT " drop
    ip daddr @plc tcp dport 502 log prefix "OT-502-DENY " counter drop
  }
}
```

**2. Deep packet inspection on the conduits.** An L3/L4 firewall does not see the function code. Suricata decodes Modbus and lets you separate reads from writes, flagging those that do not come from the SCADA server. `alert` rules only warn; to block you need Suricata inline with `drop`:

```bash {hl_lines=[2,3]}
# /etc/suricata/rules/ot.rules
alert modbus !$SCADA_SERVERS any -> $PLC_NETS 502 (msg:"OT Modbus write da host non SCADA"; modbus: access write; sid:3000001; rev:1;)
alert modbus any any -> $PLC_NETS 502 (msg:"OT Modbus function code diagnostico"; modbus: function 8; sid:3000002; rev:1;)
```

**3. DMZ and remote access.** Vendors come in only through a jump host with MFA and session recording; data goes out to IT through a historian replica, never through IT→PLC connections. Where the device supports it, Modbus/TCP Security wraps the protocol in TLS (port 802, mutual authentication with certificates: see [mTLS]({{< relref "post/mtls-service-to-service" >}}) and [internal PKI]({{< relref "post/internal-pki-acme-step-ca" >}})). For legacy PLCs you use a gateway that terminates TLS in front of them.

**4. Passive visibility.** In OT you prefer listening to active scanning (which can crash fragile firmware): a TAP or a SPAN port ([TAP and SPAN]({{< relref "post/network-tap-span-mirroring" >}})) feeding Zeek/Suricata, with logs sent to the [SIEM]({{< relref "post/siem-log-correlation" >}}). The baseline of traffic periodicity picks out an anomalous master; for aggregate flows see [NetFlow and IPFIX]({{< relref "post/netflow-ipfix-flow-analysis" >}}).

## Lab

Goal: simulate a Modbus PLC and show that segmentation blocks writes from an unauthorised host. In [containerlab]({{< relref "post/network-security-roadmap" >}}) create three nodes (`scada`, `intruder`, `plc`) connected to a Linux router with the nftables rules above.

1. On `plc` start a server: `pip install pymodbus` and `pymodbus.server run --modbus-server tcp --port 502`.
2. From `scada` read with `mbpoll -t 4 -r 1 -c 10 10.20.1.11`; from `intruder` run the Python write script.
3. Questions: (a) what does the `intruder` see? (b) which firewall line generates the log? (c) how much traffic does the SCADA server generate if it polls 40 PLCs with $n=100$ every 2 s?

{{< rawhtml >}}
<details>
<summary>Solution</summary>

<p>(a) The TCP connection gets no reply (timeout) because the <code>drop</code> policy discards the SYN; the <em>intruder</em> does not even know whether the port is open, and the <code>modbus-discover</code> scan fails.</p>
<p>(b) The last rule, <code>ip daddr @plc tcp dport 502 log prefix "OT-502-DENY " counter drop</code>: the prefix shows up in <code>journalctl -k</code> and is an excellent alert source for the SIEM.</p>
<p>(c) $B = 8 \cdot 40 \cdot (12 + 9 + 200) / 2 = 8 \cdot 40 \cdot 221 / 2 = 35\,360$ bit/s, about 35 kbit/s: doubling the period halves the traffic, which stays constant and therefore easy to profile.</p>
</details>
{{< /rawhtml >}}

## Conclusion

You cannot "put a password" on Modbus: the security of an OT network is architecture. Zones and conduits with default-deny, a DMZ between IT and OT, writes allowed from a single master, passive inspection of the function code and tracked remote access cover most realistic risks, without touching PLC firmware. Industrial traffic is boring and periodic: exploit that, because every deviation is a signal.

**Next in the series:** [Back to the roadmap]({{< relref "post/network-security-roadmap" >}})
