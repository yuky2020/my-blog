---
title: "sudo and controlled escalation"
description: "Giving someone root powers without handing them the root password: that is the job of sudo, which grants privileges in a granular, traceable way. But a badly written sudoers gives root away instead of lending it. How to configure it with least privilege, avoid the traps (NOPASSWD, wildcards, ALL) and read what a user can do."
slug: "sudo-ed-escalation"
date: 2026-02-10T09:00:00+01:00
lastmod: 2026-12-24T18:00:00+01:00
categories:
    - Security
tags:
    - Linux
    - Hardening
    - sudo
keywords:
    - sudo
    - sudoers
    - privilege escalation
    - NOPASSWD
image: "cover-en.jpg"
toc: true
links:
  - title: "man 5 sudoers"
    description: "The complete syntax of the sudoers file."
    website: https://man7.org/linux/man-pages/man5/sudoers.5.html
  - title: "Sudo — Security Policies"
    description: "Official documentation on policies and best practices."
    website: https://www.sudo.ws/docs/man/sudoers.man/
---

## Why it matters

Handing the root password to an administrator is a mistake on several fronts: it isn't traceable (everyone is
"root", nobody is accountable), it can't be revoked per person, and it gives total powers for a task that
may need only one. **sudo** solves all of this: each user uses their *own* password,
runs only the commands you grant, and every use is **logged**. But sudo is only as powerful as its
configuration file, and a sloppy `sudoers` is privilege escalation to root on a plate.

## The basic rule

You *always* edit it with `visudo`, which validates the syntax before saving (a syntax error can
lock you out of sudo).

```bash
visudo                      # edit /etc/sudoers with validation
visudo -f /etc/sudoers.d/ops   # better: separate files in sudoers.d/
```

A rule has the form: `WHO  ON-WHICH-HOSTS = (AS-WHICH-USER)  WHICH-COMMANDS`.

```text {hl_lines=[2,5]}
# give EVERYTHING (handy, dangerous): the user becomes root at will
matteo  ALL=(ALL:ALL) ALL

# least privilege: only the commands that are really needed
deploy  ALL=(root) /usr/bin/systemctl restart myapp, /usr/bin/journalctl --no-pager -u myapp
backup  ALL=(root) /usr/local/sbin/backup-app ""
```

The second form is the goal: `deploy` can restart *its own* service and read its logs, nothing else.
It can't open a root shell.

The details matter. Without `--no-pager`, `journalctl` opens `less`, and from there you can start a shell. With a trailing `*`
the user adds whatever options they like. And an unconstrained `rsync` runs arbitrary commands: that's why `backup` can
only run one script, owned by root and not writable by others. The empty quotes forbid arguments.

## The traps that give away root

```text {hl_lines=[1,3,5]}
NOPASSWD: ALL        → whoever gets the user's session has root without even a password
wildcard commands    → /usr/bin/vi *  allows :!sh  → root shell (see GTFOBins)
editors/pagers/interpreters → less, vi, man, python, rsync: almost all can start a shell
ALL with (ALL:ALL)   → can become ANY user, not just root
```

The subtlest trap: granting a "harmless" command that can nevertheless **escape into a shell**. `sudo
vi`, `sudo less`, `sudo find`, `sudo python`: each of them opens a root shell. If you have to grant
an editor, use `sudoedit` (it opens the file with your privileges, not a root shell):

```text
# instead of: alice ALL=(root) /usr/bin/vi /etc/nginx/nginx.conf   (escapable!)
alice  ALL=(root) sudoedit /etc/nginx/nginx.conf
```

## Reading and checking privileges

```bash
sudo -l                 # what can I run with sudo? (run it as the user)
sudo -l -U deploy       # what user 'deploy' can do (as root)
```

`sudo -l` is the first command an attacker runs after taking over an account. Run it first yourself, on
every account with sudo, and ask: "does this line allow becoming root in an unexpected way?".

## Hardening sudo

```text {hl_lines=[2,4]}
# in /etc/sudoers.d/hardening
Defaults  timestamp_timeout=5      # the password "memory" lasts 5 min, not 15
Defaults  passwd_tries=3           # attempts before aborting
Defaults  logfile="/var/log/sudo.log"   # dedicated log, besides the journal
Defaults  requiretty               # no sudo from non-tty sessions (reduces abuse from scripts)
Defaults  use_pty                  # run in a pseudo-tty (hinders some attacks)
```

And the most important thing: **who is in the sudo/wheel group?** That group is the front door to root.
Keep it short and reviewed. It's the same reasoning as for [powerful accounts and
groups]({{< relref "post/utenti-gruppi-account" >}}).

## Conclusion

sudo lends root powers in a traceable, granular way, provided the sudoers respects least
privilege, avoids NOPASSWD and wildcards, and grants no commands that open shells. It is the right way for
*local* privileged access. But most access to a server comes from remote, and that is where the
front line is: [SSH hardening]({{< relref "post/hardening-ssh" >}}), the next
chapter.
