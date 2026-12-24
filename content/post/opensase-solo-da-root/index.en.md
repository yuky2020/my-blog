---
title: "The 1.0.0 that only worked as root: release stories"
description: "All checks green, five systems tested by hand, and the app on Linux wouldn't connect. Three OpenSASE release problems and what they have in common."
slug: "opensase-solo-da-root"
date: 2026-12-23T13:19:00+01:00
lastmod: 2026-12-23T13:19:00+01:00
categories:
    - DevOps
    - Security
tags:
    - OpenSASE
    - Linux
    - systemd
    - Hardening
keywords:
    - CAP_CHOWN
    - CapabilityBoundingSet
    - systemd hardening
    - release engineering
    - errori ignorati
image: "cover-en.jpg"
toc: true
links:
  - title: "The fix in 1.0.1"
    description: "One capability, one warning and a clearer message."
    website: https://github.com/yuky2020/opensase/commit/cc52729
  - title: "Release requirements"
    description: "What every OpenSASE version has to pass."
    website: https://yuky2020.github.io/opensase/release-quality-bar/
  - title: "OpenSASE ADR-0038"
    description: "How versions are numbered and supported."
    website: https://yuky2020.github.io/opensase/adr/0038-release-and-support-policy/
---

## 6 December

OpenSASE version 1.0.0 comes out on 6 December 2026. Behind it are five release candidates, the automated
tests, the security suite and a list of manual tests passed on Debian, Fedora, Arch, Windows and Android.

Version 1.0.1 comes out **the same day**. On Linux the app and the `opensase` command only worked for root.

## One line too many of security

On Linux the job is split in two. A privileged service, `opensased`, manages the tunnel and the firewall. The
app runs as a normal user and talks to it through a socket, a special file:

```text
/run/opensase/opensased.sock    srw-rw----   root   opensase
```

The `opensase` group can use it, others can't. At startup the service, which is root, creates the file and
hands it to the group.

But a root service can do far more than necessary, and good practice is to take everything else away. With
[systemd]({{< relref "post/systemd-hardening-servizi" >}}) you list only the
[capabilities]({{< relref "post/capabilities-linux" >}}) that are needed. The list contained the one for
managing the network. `CAP_CHOWN` was missing, the one for **changing a file's owner**.

From then on the service was root, but a root that can't hand a file to a group. The socket stayed
`root:root`.

## Why nobody noticed

The kernel had answered with a very clear error: *operation not permitted*. The program had received it and
**ignored** it.

So the fault moved. The service started, its status was green, the log was clean. What failed was the app, on
the other side of the socket, with a message saying "the service is not running". False, and able to send
anyone looking in the wrong place.

The manual test list didn't contain the right question. A check started for something else found it: the
graphical app tried on a Fedora with Wayland, as a normal user.

The fix has three parts, and the first is the least interesting:

1. add `CAP_CHOWN` to the list;
2. **write a warning** when the handover fails;
3. explain in the app how to join the `opensase` group.

Point 1 fixes this bug. Point 2 makes the next one last five minutes.

## The compiler that changes on its own

The same night there had been another snag. Before publishing, the release process checks that the build
doesn't modify files in the repository: what gets published must be what was written. The check failed,
without anyone having touched anything.

The build used "the latest stable version" of Flutter, and a new one had just come out. It generated a
translation file slightly different from the saved one. Specifying an exact version was enough.

"Latest version" is not a version. It's a variable that someone else changes, at the moment they choose. Here a
strict check turned an invisible difference into an obvious error, and that's the reason to have it. If the
topic interests you, it continues in
[SBOMs and transparency]({{< relref "post/sbom-trasparenza" >}}).

## The version number that isn't enough

The third case is on Windows. The installer doesn't know about release candidates: to it `1.0.0-rc.5` and
`1.0.0` are both `1.0.0`. Someone who had tried a candidate and installed the final version wasn't upgrading,
as far as Windows was concerned they were already set.

Here there was no fix, only a line in the notes: uninstall the candidate first. Sometimes the honest answer is
to document.

## What they have in common

| Case | What it looked like | Where the problem was |
|---|---|---|
| Root socket | service running, app broken | an error received and thrown away |
| Flutter | nobody changed anything | a dependency without a version |
| Installer | version already installed | two systems that count differently |

None of them is a logic error, and none would have surfaced by rereading the code line by line. They live
**between** the pieces: between the service and systemd, between the code and whoever builds it, between two
ways of numbering.

## What it doesn't solve

- **Testing everything is impossible.** Adding an item to the list protects against this bug, not the next one.
- **Only the latest version is supported.** With a single maintainer there are no fixes for old versions.
  Whoever installs OpenSASE has to keep it updated, and that's written in the project's rules.
- **A warning in the log has to be read.** If nobody looks, it stays an ignored error with a date next to it.

## Lab

Let's reproduce the socket. The program tries to hand it to a group you don't belong to, just like a root
without `CAP_CHOWN`. Run it as a normal user. Save it as `socket_gruppo.py`:

```python
import grp
import os
import socket
import stat
import tempfile

percorso = os.path.join(tempfile.mkdtemp(), "demone.sock")
s = socket.socket(socket.AF_UNIX)
s.bind(percorso)
os.chmod(percorso, 0o660)                 # readable by owner and group


def consegna(gruppo, avvisa):
    try:
        os.chown(percorso, -1, grp.getgrnam(gruppo).gr_gid)
    except PermissionError as e:
        if avvisa:
            print(f"  ATTENZIONE: socket non consegnato a '{gruppo}': {e.strerror}")


def stato():
    st = os.stat(percorso)
    mio = grp.getgrgid(os.getegid()).gr_name
    gruppo = grp.getgrgid(st.st_gid).gr_name
    print("  permessi", stat.filemode(st.st_mode), "- gruppo", "invariato" if gruppo == mio else gruppo)


print("versione silenziosa:")
consegna("daemon", avvisa=False)
stato()
print("versione che avvisa:")
consegna("daemon", avvisa=True)
stato()
```

Run it with `python3 socket_gruppo.py`:

```text
versione silenziosa:
  permessi srw-rw---- - gruppo invariato
versione che avvisa:
  ATTENZIONE: socket non consegnato a 'daemon': Operation not permitted
  permessi srw-rw---- - gruppo invariato
```

The end result is identical: in both cases the group didn't change. What changes is whether anyone knows.

To check your own services there's a command that shows which capabilities a unit keeps:

```bash
systemctl show NOME.service -p CapabilityBoundingSet
```

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> wouldn't it have been better to make the service fail at startup?</summary>
<p>It depends on what stays usable. Here root could still use everything, and a server without a graphical app
worked perfectly: stopping the tunnel over a group problem would have been worse. You can carry on with fewer
features, but not silently. The criterion: if the fault removes security, stop; if it removes convenience, go on
and say so.</p>
</details>
{{< /rawhtml >}}

## Conclusion

Removing privileges is right, and every privilege removed can break something. The two things coexist only if
the program tells you what it failed to do.

Ignoring an error is convenient, and it's not the only way a system can lie. In the [next chapter]({{< relref "post/opensase-segreti-sul-disco" >}}) a
database claims it has encrypted a secret, while on disk it's still readable. The full map is on the
[series page]({{< relref "post/opensase-la-serie" >}}).
