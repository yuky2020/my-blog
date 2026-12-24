---
title: "How to create a Site-to-Site VPN with WireGuard"
description: "Step-by-step guide to connecting two networks with a site-to-site VPN based on WireGuard."
slug: "wireguard-site-to-site-vpn"
date: 2024-07-27T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - WireGuard
    - VPN
    - Security
image: "cover-en.jpg"
---

## Introduction

WireGuard is a modern, fast VPN that is easy to configure. This guide sets up a site-to-site VPN that securely connects two networks, for example an office network and a home network.

The example uses these addresses:

| | `site-a` | `site-b` |
|---|---|---|
| LAN | 10.0.1.0/24 | 10.0.2.0/24 |
| Tunnel address | 10.99.0.1/24 | 10.99.0.2/24 |

The tunnel has its own subnet, separate from both LANs. The two LANs must not overlap.

### Prerequisites

*   Two Linux servers, each on a different network. We will call them `site-a` and `site-b`.
*   Root access to both servers.
*   A public IP address for each server. Only one side strictly needs it: see the note on NAT at the end of Step 3.

## Step 1: Install WireGuard

Install WireGuard on both servers.

**On Debian/Ubuntu:**

```bash
sudo apt update
sudo apt install wireguard
```

**On RHEL 9 and later, and on Fedora:**

```bash
sudo dnf install wireguard-tools
```

The WireGuard module is already in the kernel, so only the tools are needed. If the package is missing on RHEL, install it from EPEL.

## Step 2: Generate Keys

WireGuard uses public-key cryptography. Each server needs a private key and a public key.

**On both `site-a` and `site-b`:**

1.  Open a root shell and go to the WireGuard configuration directory:

    ```bash
    sudo -i
    cd /etc/wireguard
    ```

2.  Set a restrictive umask, so that the private key is never readable by other users, not even for a moment:

    ```bash
    umask 077
    ```

3.  Generate the private and public keys:

    ```bash
    wg genkey | tee privatekey | wg pubkey > publickey
    ```

    This creates two files: `privatekey` and `publickey`. Only the public key is copied to the other server.

## Step 3: Configure WireGuard

Each server needs a configuration file.

### On `site-a`

1.  Create a new configuration file:

    ```bash
    sudo nano /etc/wireguard/wg0.conf
    ```

2.  Add the following content, replacing the placeholders with your actual values:

    ```ini
    [Interface]
    Address = 10.99.0.1/24
    PrivateKey = <site-a-private-key>
    ListenPort = 51820

    [Peer]
    PublicKey = <site-b-public-key>
    Endpoint = <site-b-public-ip>:51820
    AllowedIPs = 10.99.0.2/32, 10.0.2.0/24
    ```

    *   `Address`: The tunnel address of `site-a`.
    *   `PrivateKey`: The content of `site-a`'s `privatekey` file.
    *   `ListenPort`: The port WireGuard listens on.
    *   `PublicKey`: The content of `site-b`'s `publickey` file.
    *   `Endpoint`: The public IP address and port of `site-b`.
    *   `AllowedIPs`: The addresses reachable through `site-b`: its tunnel address and its LAN.

3.  The file contains the private key, so make it readable by root only:

    ```bash
    sudo chmod 600 /etc/wireguard/wg0.conf
    ```

### On `site-b`

1.  Create a new configuration file:

    ```bash
    sudo nano /etc/wireguard/wg0.conf
    ```

2.  Add the following content, replacing the placeholders with your actual values:

    ```ini
    [Interface]
    Address = 10.99.0.2/24
    PrivateKey = <site-b-private-key>
    ListenPort = 51820

    [Peer]
    PublicKey = <site-a-public-key>
    Endpoint = <site-a-public-ip>:51820
    AllowedIPs = 10.99.0.1/32, 10.0.1.0/24
    ```

    *   `Address`: The tunnel address of `site-b`.
    *   `PrivateKey`: The content of `site-b`'s `privatekey` file.
    *   `ListenPort`: The port WireGuard listens on.
    *   `PublicKey`: The content of `site-a`'s `publickey` file.
    *   `Endpoint`: The public IP address and port of `site-a`.
    *   `AllowedIPs`: The addresses reachable through `site-a`: its tunnel address and its LAN.

3.  Make the file readable by root only:

    ```bash
    sudo chmod 600 /etc/wireguard/wg0.conf
    ```

**If one side is behind NAT:** that side must start the connection. On the server with the public address, leave out the `Endpoint` line. On the server behind NAT, add `PersistentKeepalive = 25` to the `[Peer]` section, so that the NAT mapping stays open. If both servers have a public address, `PersistentKeepalive` is not needed.

## Step 4: Enable IP Forwarding

Both servers must forward packets between the tunnel and their LAN.

1.  Create a file in `/etc/sysctl.d`:

    ```bash
    sudo nano /etc/sysctl.d/99-wireguard.conf
    ```

2.  Add the following line:

    ```
    net.ipv4.ip_forward=1
    ```

3.  Apply the changes:

    ```bash
    sudo sysctl --system
    ```

Do not use `/etc/sysctl.conf`: Debian 13, for example, no longer reads it.

## Step 5: Start WireGuard

On both servers, start the interface and enable it at boot with a single command:

```bash
sudo systemctl enable --now wg-quick@wg0
```

`wg-quick` also adds the routes to the networks listed in `AllowedIPs`.

## Step 6: Configure Firewall

The firewall must let in the WireGuard traffic and allow forwarding to and from the tunnel.

**On both servers (using ufw):**

```bash
sudo ufw allow 51820/udp
sudo ufw route allow in on wg0
sudo ufw route allow out on wg0
```

The other hosts in each LAN must also know how to reach the remote LAN. If the WireGuard server is their default gateway, nothing else is needed. Otherwise add a route to the remote LAN through the WireGuard server, on the LAN's router or on each host. For example, on a Linux host in the `site-a` LAN:

```bash
sudo ip route add 10.0.2.0/24 via <site-a-lan-ip>
```

A route added this way is lost at reboot, so make it permanent in the network configuration.

## Conclusion

First check that the tunnel is up. The `latest handshake` line must show a recent time:

```bash
sudo wg show
```

Then ping the other server through the tunnel:

```bash
# From site-a
ping 10.99.0.2

# From site-b
ping 10.99.0.1
```

If both pings work, try from a host in one LAN to a host in the other. If the servers reach each other but the hosts do not, check IP forwarding, the firewall and the routes on the LAN hosts.
