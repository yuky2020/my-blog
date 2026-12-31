---
title: "Terrapin: troncare l'handshake SSH e la contromisura strict kex"
description: "Un attaccante in mezzo non può decifrare SSH, ma può cancellare un pacchetto all'inizio della connessione senza che nessuno se ne accorga. Terrapin (CVE-2023-48795) sfrutta i numeri di sequenza del Binary Packet Protocol per troncare la negoziazione delle estensioni e abbassare la sicurezza. Come funziona, perché colpisce solo ChaCha20-Poly1305 e CBC-EtM, e come lo chiude lo strict key exchange."
slug: "terrapin-attack-ssh-strict-kex"
date: 2026-12-31T09:00:00+02:00
lastmod: 2026-12-31T09:00:00+02:00
categories:
    - Security
    - Networking
tags:
    - Network Security
    - Hardening
    - Linux
    - Attacks
keywords:
    - Terrapin
    - CVE-2023-48795
    - strict key exchange
    - SSH
    - prefix truncation
    - chacha20-poly1305
image: "cover.png"
toc: true
math: true
links:
  - title: "NVD — CVE-2023-48795"
    description: "La scheda ufficiale della vulnerabilità Terrapin: prefix truncation sul protocollo di trasporto SSH."
    website: https://nvd.nist.gov/vuln/detail/CVE-2023-48795
  - title: "OpenSSH — release notes 9.6"
    description: "La release che introduce lo strict key exchange: reset dei numeri di sequenza e rifiuto dei messaggi extra durante il KEX."
    website: https://www.openssh.com/txt/release-9.6
  - title: "terrapin-attack.com"
    description: "Il sito dei ricercatori: paper USENIX Security 2024, dettagli del meccanismo e scanner di vulnerabilità."
    website: https://terrapin-attack.com/
  - title: "RFC 8308 — Extension Negotiation in SSH"
    description: "Il messaggio SSH_MSG_EXT_INFO che Terrapin cancella per fare downgrade della negoziazione."
    website: https://www.rfc-editor.org/rfc/rfc8308
---

## Perché conta

L'integrità di un canale SSH non riguarda solo i dati dopo il login: comincia dall'handshake. Prima
che la cifratura si attivi, client e server si scambiano in chiaro le liste di algoritmi e i messaggi
di key exchange. Si dà per scontato che, una volta negoziate le chiavi, nessuno possa aver manomesso
quella fase senza che il MAC se ne accorga.

Terrapin (CVE-2023-48795, dicembre 2023) rompe proprio questa assunzione. Un attaccante Man-in-the-Middle
non decifra nulla e non ruba chiavi: **cancella un singolo pacchetto** all'inizio della sessione, e lo fa
in modo che il MAC dei pacchetti successivi continui a tornare. Il pacchetto che gli conviene far sparire
è `SSH_MSG_EXT_INFO`, la negoziazione delle estensioni di [RFC 8308](https://www.rfc-editor.org/rfc/rfc8308):
rimuoverlo fa downgrade della connessione — algoritmi di firma più deboli, contromisure anti-timing
disattivate — senza lasciare traccia. È un attacco all'*integrità dell'handshake*, non alla riservatezza.

## Come funziona

Ogni pacchetto del Binary Packet Protocol porta con sé un **numero di sequenza** implicito: un contatore
a 32 bit che parte da zero e sale di uno a ogni pacchetto, anche durante il KEX. Non viaggia sul filo, ma
entra nel calcolo del MAC (o nel nonce dell'AEAD). È così che il destinatario si accorge se un pacchetto
viene tolto: il contatore andrebbe fuori fase e il MAC del pacchetto dopo fallirebbe.

```mermaid
sequenceDiagram
    participant C as Client
    participant M as MitM
    participant S as Server
    C->>M: banner + KEXINIT (seq 0,1…)
    M->>S: inoltra
    M->>C: SSH_MSG_IGNORE iniettato (seq del client +1)
    Note over C: contatore RX ora sfasato di +1
    S->>M: NEWKEYS → cifratura attiva
    M->>C: inoltra NEWKEYS
    S->>M: SSH_MSG_EXT_INFO (primo pacchetto cifrato)
    M--xC: lo cancella (−1)
    Note over C: +1 iniezione e −1 cancellazione si annullano:<br/>il MAC del pacchetto seguente torna
```

Il trucco è far sì che le due manomissioni si compensino. L'attaccante inietta un messaggio innocuo e non
autenticato — `SSH_MSG_IGNORE`, lecito in chiaro durante l'handshake — che fa salire di uno il contatore di
ricezione della vittima. Poi, appena la cifratura è attiva, cancella il primo pacchetto cifrato. Lo scarto
introdotto dai due interventi è

$$\Delta_{\text{seq}} = (\text{iniettati}) - (\text{cancellati}) = 1 - 1 = 0,$$

quindi il numero di sequenza atteso dalla vittima coincide di nuovo con quello del mittente e la verifica
del MAC dei pacchetti successivi va a buon fine. Un pacchetto è sparito e nessuno ha visto un errore.

Perché non funziona con qualsiasi cifrario? Solo due modalità lasciano passare inosservata la cancellazione:
`chacha20-poly1305@openssh.com` e i cifrari **CBC in Encrypt-then-MAC** (`*-cbc` con un MAC `*-etm@openssh.com`).
Con AES-GCM o con i cifrari in CTR la costruzione lega lunghezza e contenuto in modo che il taglio produca
comunque un errore. Terrapin vive in quella finestra stretta — ma `chacha20-poly1305` è spesso il primo
cifrario negoziato, quindi la finestra è tutt'altro che teorica.

## L'attacco

Il bersaglio è `SSH_MSG_EXT_INFO`, che è (opzionalmente) il **primo** messaggio inviato subito dopo
`NEWKEYS`: è lì che si trovano estensioni come `server-sig-algs` o la contromisura anti-timing di OpenSSH.
Cancellarlo non decifra la sessione, ma fa credere alla vittima che la controparte non supporti quelle
estensioni: un downgrade silenzioso.

La precondizione è che la sessione negozi un cifrario vulnerabile. Lo si legge in chiaro dal KEXINIT, e
basta un `ssh -vv` per vederlo. Qui un server che offre `chacha20-poly1305` come prima scelta:

```console {hl_lines=[2,5]}
$ ssh -vv -p 2222 host 2>&1 | grep -iE "KEX algorithms|cipher:"
debug2: KEX algorithms: sntrup761x25519-sha512@openssh.com,curve25519-sha256,…,ext-info-c,kex-strict-c-v00@openssh.com
debug2: KEX algorithms: curve25519-sha256,ext-info-s,kex-strict-s-v00@openssh.com
debug1: kex: server->client cipher: chacha20-poly1305@openssh.com MAC: <implicit> compression: none
debug1: kex: client->server cipher: chacha20-poly1305@openssh.com MAC: <implicit> compression: none
```

Le due righe `KEX algorithms` sono le liste che client e server si scambiano **in chiaro**: qui compaiono
già i marcatori della difesa (`kex-strict-c-v00@openssh.com` lato client, `kex-strict-s-v00@openssh.com`
lato server), di cui si dirà tra poco. Il cifrario negoziato è `chacha20-poly1305@openssh.com`: senza strict
kex, questa è esattamente la combinazione che Terrapin sa troncare.

Lo scanner dei ricercatori (`Terrapin_Scanner`) o `ssh-audit` dicono in un colpo solo se un endpoint è
esposto. Non serve credere sulla parola: la vulnerabilità sta nella *coppia* di peer, non in uno solo.

## La difesa

La correzione non è un patch al cifrario ma un cambio di regole dell'handshake, lo **strict key exchange**,
introdotto in OpenSSH 9.6. Fa due cose:

1. durante il KEX, qualsiasi messaggio "extra" o inatteso (`SSH_MSG_IGNORE`, `SSH_MSG_DEBUG`…) fa **abortire
   la connessione** invece di essere ignorato: l'iniezione viene scoperta subito;
2. i numeri di sequenza vengono **azzerati** dopo ogni `NEWKEYS`, così un'iniezione fatta prima non può più
   sfasare il contatore dopo.

Si negozia come pseudo-algoritmo dentro il primo KEXINIT (`kex-strict-{c,s}-v00@openssh.com`). Poiché il
KEXINIT entra nell'hash di scambio, l'attaccante non può togliere il marcatore senza far fallire il KEX:
la difesa non è strippabile. L'unica condizione è che **entrambi** i peer la supportino.

Oltre ad aggiornare client e server a OpenSSH ≥ 9.6, conviene togliere i cifrari CBC, lasciando i MAC `-etm`
(innocui se accoppiati a cifrari non-CBC). In `/etc/ssh/sshd_config`:

```text {hl_lines=[2,3]}
# strict kex è automatico su 9.6+; qui si riduce la superficie
Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com,aes256-ctr
MACs hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com
KexAlgorithms sntrup761x25519-sha512@openssh.com,curve25519-sha256
```

La verifica si fa con `ssh-audit`, che riconosce i marcatori e ricorda la condizione sui due peer:

```console {hl_lines=[2,4]}
$ ssh-audit -p 2222 host
(kex) kex-strict-s-v00@openssh.com   -- [info] … counter-measure to the Terrapin attack (CVE-2023-48795)
(enc) chacha20-poly1305@openssh.com  -- [info] available since OpenSSH 6.5
(enc) aes256-cbc                     -- [warn] using weak cipher mode
(rec) -aes256-cbc                    -- enc algorithm to remove
```

Il messaggio chiave dello strumento: il server supporta correttamente lo strict kex, ma finché un peer
*non* aggiornato può ancora negoziare `chacha20-poly1305` o un `aes256-cbc`, il canale con quel peer resta
vulnerabile. La difesa è reale solo quando è da entrambe le parti — stesso principio dell'
[hardening di SSH]({{< relref "post/ssh-hardening" >}}): restringere la negoziazione a ciò che è sano, su
client e server.

## Lab

Serve OpenSSH ≥ 9.6 (controlla con `ssh -V`). Si fa girare un `sshd` di prova su una porta alta, senza
toccare quello di sistema:

```bash {hl_lines=[8,9]}
cd "$(mktemp -d)"
ssh-keygen -q -t ed25519 -f hostkey -N ''
cat > sshd_config <<EOF
Port 2222
ListenAddress 127.0.0.1
HostKey $(pwd)/hostkey
UsePAM no
Ciphers chacha20-poly1305@openssh.com,aes256-cbc
MACs hmac-sha2-256-etm@openssh.com
EOF
/usr/sbin/sshd -f "$(pwd)/sshd_config" -D -E "$(pwd)/sshd.log" &
```

1. Lancia `ssh -vv -p 2222 127.0.0.1` (anche senza credenziali valide: basta arrivare al KEX). Nelle righe
   `KEX algorithms`, trovi `kex-strict-c-v00@openssh.com` e `kex-strict-s-v00@openssh.com`? Che cifrario
   viene negoziato?
2. Installa `ssh-audit` (`pip install ssh-audit`) e lancialo su `-p 2222 127.0.0.1`. Che cosa dice su
   Terrapin? Perché segnala comunque un warning nonostante lo strict kex sia presente?
3. Togli `aes256-cbc` dalla riga `Ciphers`, riavvia `sshd` e ripeti `ssh-audit`. Il warning su Terrapin
   sparisce o resta? E se un *client* vecchio (pre-9.6) si collegasse, la combinazione sarebbe di nuovo a
   rischio?

{{< rawhtml >}}
<details><summary>Soluzione</summary>
<ol>
<li>Sì: entrambi i marcatori compaiono perché OpenSSH 9.6+ li annuncia sempre. Il cifrario negoziato è
<code>chacha20-poly1305@openssh.com</code> — una delle due modalità che Terrapin sa troncare, ma qui protetta
dallo strict kex perché anche il client lo supporta.</li>
<li><code>ssh-audit</code> riconosce <code>kex-strict-s-v00@openssh.com</code> come contromisura a
CVE-2023-48795. Il warning resta perché la protezione dipende da <em>entrambi</em> i peer: finché il server
offre <code>chacha20-poly1305</code> o <code>aes256-cbc</code>, un peer non aggiornato può ancora creare un
canale vulnerabile. Lo strict kex tua non difende il peer altrui.</li>
<li>Il warning su <code>aes256-cbc</code> sparisce (resta solo l'avviso sui MAC <code>-etm</code>, che con
cifrari non-CBC sono innocui). Ma con un client pre-9.6 che negozia <code>chacha20-poly1305</code> senza
strict kex, il canale <em>con quel client</em> torna troncabile: la difesa è negoziata per sessione, non è
una proprietà del solo server. Per pulire: <code>pkill -f "sshd_config"</code>.</li>
</ol>
</details>
{{< /rawhtml >}}

## Conclusione

Terrapin è un promemoria utile: la crittografia di SSH è solida, ma l'integrità di un protocollo dipende
anche dai suoi margini — i messaggi in chiaro prima che la cifratura si attivi, i contatori impliciti che
tengono tutto allineato. Un attaccante che non può leggere nulla può comunque *togliere* qualcosa, se il
disegno glielo permette. La correzione giusta non è stata rendere più forte il cifrario, ma rendere rigido
l'handshake: niente messaggi extra durante il KEX, contatori azzerati a ogni rinegoziazione. La regola da
portare a casa è che una difesa negoziata vale solo quando c'è da entrambe le parti — aggiorna client e
server, e controlla con `ssh-audit` che lo siano davvero.

**Prossimo nella serie:** [Torna alla roadmap]({{< relref "post/network-security-roadmap" >}})
