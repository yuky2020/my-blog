---
title: "Disk encryption with LUKS"
description: "An unencrypted disk is plaintext data for anyone who pulls it out: stolen laptops, retired drives, copied VMs. LUKS is the Linux standard for encryption at rest: it encrypts the entire volume, asks for a passphrase (or key) at boot, and stays transparent from there on. How LUKS envelope encryption works, cryptsetup commands, and what it actually protects."
slug: "cifratura-dischi-luks"
date: 2026-04-21T09:00:00+02:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - Cryptography
keywords:
    - LUKS
    - cryptsetup
    - cifratura disco
    - encryption at rest
image: "cover-en.jpg"
toc: true
links:
  - title: "man 8 cryptsetup"
    description: "The tool for creating and managing LUKS volumes."
    website: https://man7.org/linux/man-pages/man8/cryptsetup.8.html
  - title: "Cryptsetup / LUKS FAQ"
    description: "Documentation and frequently asked questions for the LUKS project."
    website: https://gitlab.com/cryptsetup/cryptsetup/-/wikis/FrequentlyAskedQuestions
---

## Why it matters

[Secure Boot]({{< relref "post/boot-e-secure-boot" >}}) protects what boots, but not the data on a
*removed* drive. A stolen laptop, a retired disk tossed without wiping, a VM copied from a
datastore: in all of these cases, if the disk is in plaintext, the data is a free giveaway,
passwords, keys, databases, everything. **Encryption at rest** is the final safety net: if someone
gets hold of the physical storage, they find noise instead of information. On Linux, the standard is
**LUKS**.

## How LUKS works (envelope encryption)

LUKS does not encrypt your data directly with your passphrase. It uses a random **master key** to
encrypt the volume, and that master key is itself encrypted by your passphrase (or keyfile) in one
of the **key slots** (8 in LUKS1, up to 32 in LUKS2). This decoupling gives you two practical
benefits: you can **change the passphrase** without re-encrypting the disk (you only update the
slot), and you can have **multiple valid passphrases/keys** (different slots) for the same volume.

```mermaid
flowchart LR
    PP["Passphrase"] -->|unlocks| SLOT["Key slot"]
    SLOT -->|decrypts| MK["Master key"]
    MK -->|encrypts/decrypts| DATA[("Data on disk")]
    style MK fill:#fde2e4,stroke:#e63946
```

## Creating and opening a volume

```bash
# format a device as LUKS (DESTRUCTIVE: erases all contents)
cryptsetup luksFormat /dev/sdb1

# open the volume: creates a mapped device at /dev/mapper/dati
cryptsetup open /dev/sdb1 dati
mkfs.ext4 /dev/mapper/dati
mount /dev/mapper/dati /mnt/dati

# close it
umount /mnt/dati
cryptsetup close dati
```

## Managing keys

```bash
cryptsetup luksDump /dev/sdb1          # volume status and active key slots
cryptsetup luksAddKey /dev/sdb1        # add a second passphrase/keyfile (new slot)
cryptsetup luksChangeKey /dev/sdb1     # change a passphrase (without re-encrypting data)
cryptsetup luksKillSlot /dev/sdb1 1    # revoke slot 1 (e.g. compromised key)
```

Back up the header right away, and store that copy **off** the disk: if the header gets corrupted,
your data is gone even with the right passphrase.

```bash
cryptsetup luksHeaderBackup /dev/sdb1 --header-backup-file intestazione-sdb1.img
```

Anyone who has that backup and an old passphrase can still open the disk, so guard it like a key.

Being able to revoke a slot is your emergency kill switch: if a key leaks, you wipe it without
touching the data.

## Automatic mounting at boot

To have a LUKS volume open at boot, declare it in `/etc/crypttab` and mount it from `/etc/fstab`:

```text {hl_lines=[3,5]}
# /etc/crypttab   (name  device  keyfile/none  options)
# 'none' = prompt for passphrase at boot
dati   UUID=xxxx-...   none   luks
# /etc/fstab
/dev/mapper/dati   /mnt/dati   ext4   defaults,nosuid,nodev   0 2
```

Notice the `nosuid,nodev` options from the [special permissions chapter]({{< relref
"post/permessi-speciali-suid-sgid" >}}): they apply here too.

## What it protects and what it does not

```text {hl_lines=[1,4]}
Protects: powered-off disk removed/stolen → data unreadable without the passphrase
Does NOT protect: RUNNING and unlocked system → data is plaintext to the live OS
  (an attacker who compromises the running machine reads everything: LUKS is transparent there)
Cloud/server note: a boot passphrase requires a console; headless servers use
  protected keyfiles, TPM (clevis/tang), or network unlocking, each with its own trade-offs
```

LUKS defends against theft of the storage medium, not against compromise of a running system; for
that you need all the other chapters. It is complementary, not a replacement.

## Conclusion

LUKS makes a disk unreadable at rest, using envelope encryption so you can rotate and revoke keys
without re-encrypting: the right defense against theft and drive disposal. Now we return to the
running system and a privileges topic: moving beyond all-or-nothing root with finer-grained
control, [capabilities]({{< relref "post/capabilities-linux" >}}), next chapter.
