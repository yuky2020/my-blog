---
title: "Come creare una VPN site-to-site con WireGuard"
description: "Guida passo passo per collegare due reti con una VPN site-to-site basata su WireGuard."
slug: "wireguard-site-to-site-vpn"
date: 2024-07-27T10:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Networking
tags:
    - WireGuard
    - VPN
    - Security
image: "cover.png"
---

## Introduzione

WireGuard è una VPN moderna, veloce e facile da configurare. Questa guida crea una VPN site-to-site che collega in modo sicuro due reti, per esempio quella dell'ufficio e quella di casa.

L'esempio usa questi indirizzi:

| | `site-a` | `site-b` |
|---|---|---|
| LAN | 10.0.1.0/24 | 10.0.2.0/24 |
| Indirizzo nel tunnel | 10.99.0.1/24 | 10.99.0.2/24 |

Il tunnel ha una propria subnet, separata da entrambe le LAN. Le due LAN non devono sovrapporsi.

### Prerequisiti

*   Due server Linux, ciascuno su una rete diversa. Li chiameremo `site-a` e `site-b`.
*   Accesso root a entrambi i server.
*   Un indirizzo IP pubblico per ciascun server. In realtà è indispensabile solo da un lato: vedi la nota sul NAT alla fine del passo 3.

## Passo 1: installare WireGuard

WireGuard va installato su entrambi i server.

**Su Debian/Ubuntu:**

```bash
sudo apt update
sudo apt install wireguard
```

**Su RHEL 9 e successivi, e su Fedora:**

```bash
sudo dnf install wireguard-tools
```

Il modulo WireGuard è già nel kernel, quindi servono solo gli strumenti. Se su RHEL il pacchetto non è disponibile, si installa da EPEL.

## Passo 2: generare le chiavi

WireGuard usa la crittografia a chiave pubblica. Ogni server ha bisogno di una chiave privata e di una chiave pubblica.

**Sia su `site-a` sia su `site-b`:**

1.  Aprire una shell di root e spostarsi nella directory di configurazione di WireGuard:

    ```bash
    sudo -i
    cd /etc/wireguard
    ```

2.  Impostare una umask restrittiva, in modo che la chiave privata non sia mai leggibile da altri utenti, nemmeno per un istante:

    ```bash
    umask 077
    ```

3.  Generare la chiave privata e quella pubblica:

    ```bash
    wg genkey | tee privatekey | wg pubkey > publickey
    ```

    Vengono creati due file: `privatekey` e `publickey`. Sull'altro server va copiata solo la chiave pubblica.

## Passo 3: configurare WireGuard

Ogni server ha bisogno di un file di configurazione.

### Su `site-a`

1.  Creare un nuovo file di configurazione:

    ```bash
    sudo nano /etc/wireguard/wg0.conf
    ```

2.  Inserire il contenuto seguente, sostituendo i segnaposto con i valori reali:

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

    *   `Address`: l'indirizzo di `site-a` nel tunnel.
    *   `PrivateKey`: il contenuto del file `privatekey` di `site-a`.
    *   `ListenPort`: la porta su cui WireGuard è in ascolto.
    *   `PublicKey`: il contenuto del file `publickey` di `site-b`.
    *   `Endpoint`: l'indirizzo IP pubblico e la porta di `site-b`.
    *   `AllowedIPs`: gli indirizzi raggiungibili attraverso `site-b`: il suo indirizzo nel tunnel e la sua LAN.

3.  Il file contiene la chiave privata, quindi va reso leggibile solo da root:

    ```bash
    sudo chmod 600 /etc/wireguard/wg0.conf
    ```

### Su `site-b`

1.  Creare un nuovo file di configurazione:

    ```bash
    sudo nano /etc/wireguard/wg0.conf
    ```

2.  Inserire il contenuto seguente, sostituendo i segnaposto con i valori reali:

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

    *   `Address`: l'indirizzo di `site-b` nel tunnel.
    *   `PrivateKey`: il contenuto del file `privatekey` di `site-b`.
    *   `ListenPort`: la porta su cui WireGuard è in ascolto.
    *   `PublicKey`: il contenuto del file `publickey` di `site-a`.
    *   `Endpoint`: l'indirizzo IP pubblico e la porta di `site-a`.
    *   `AllowedIPs`: gli indirizzi raggiungibili attraverso `site-a`: il suo indirizzo nel tunnel e la sua LAN.

3.  Rendere il file leggibile solo da root:

    ```bash
    sudo chmod 600 /etc/wireguard/wg0.conf
    ```

**Se uno dei due lati è dietro NAT:** deve essere quel lato ad avviare la connessione. Sul server con l'indirizzo pubblico si omette la riga `Endpoint`. Sul server dietro NAT si aggiunge `PersistentKeepalive = 25` alla sezione `[Peer]`, in modo che la mappatura NAT resti aperta. Se entrambi i server hanno un indirizzo pubblico, `PersistentKeepalive` non serve.

## Passo 4: abilitare l'IP forwarding

Entrambi i server devono inoltrare i pacchetti tra il tunnel e la propria LAN.

1.  Creare un file in `/etc/sysctl.d`:

    ```bash
    sudo nano /etc/sysctl.d/99-wireguard.conf
    ```

2.  Aggiungere la riga seguente:

    ```
    net.ipv4.ip_forward=1
    ```

3.  Applicare le modifiche:

    ```bash
    sudo sysctl --system
    ```

Meglio non usare `/etc/sysctl.conf`: Debian 13, per esempio, non lo legge più.

## Passo 5: avviare WireGuard

Su entrambi i server, un solo comando avvia l'interfaccia e la abilita all'avvio del sistema:

```bash
sudo systemctl enable --now wg-quick@wg0
```

`wg-quick` aggiunge anche le rotte verso le reti elencate in `AllowedIPs`.

## Passo 6: configurare il firewall

Il firewall deve far entrare il traffico WireGuard e permettere il forwarding da e verso il tunnel.

**Su entrambi i server (con ufw):**

```bash
sudo ufw allow 51820/udp
sudo ufw route allow in on wg0
sudo ufw route allow out on wg0
```

Anche gli altri host di ciascuna LAN devono sapere come raggiungere la LAN remota. Se il server WireGuard è il loro default gateway, non serve altro. In caso contrario occorre aggiungere una rotta verso la LAN remota attraverso il server WireGuard, sul router della LAN o su ogni host. Per esempio, su un host Linux nella LAN di `site-a`:

```bash
sudo ip route add 10.0.2.0/24 via <site-a-lan-ip>
```

Una rotta aggiunta così si perde al riavvio, quindi va resa permanente nella configurazione di rete.

## Conclusione

Per prima cosa si controlla che il tunnel sia attivo. La riga `latest handshake` deve riportare un orario recente:

```bash
sudo wg show
```

Poi si esegue un ping verso l'altro server attraverso il tunnel:

```bash
# Da site-a
ping 10.99.0.2

# Da site-b
ping 10.99.0.1
```

Se entrambi i ping funzionano, si può provare da un host di una LAN verso un host dell'altra. Se i server si raggiungono ma gli host no, vanno controllati l'IP forwarding, il firewall e le rotte sugli host delle LAN.
