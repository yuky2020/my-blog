---
title: "Giving an agent a terminal, inside a cage"
description: "An agent running commands can read your keys and reach the network. With bubblewrap it only sees the working directory, and everything else does not exist."
slug: "agente-gabbia"
date: 2026-12-24T08:30:00+01:00
lastmod: 2026-12-24T08:30:00+01:00
categories:
    - AI
tags:
    - "Agents"
    - "Linux"
    - "Sandbox"
keywords:
    - "sandbox agenti"
    - "bubblewrap"
    - "namespace Linux"
    - "isolamento"
image: "cover-en.jpg"
toc: true
links:
  - title: "bubblewrap"
    description: "The tool used in the lab."
    website: https://github.com/containers/bubblewrap
---

## The problem: it runs as you

A coding agent needs a terminal. When it runs a command, that command has **your permissions**: it can read your SSH keys, your browser cookies, your documents. It can send them anywhere it wants.

It does not have to be malicious. One badly copied command, or a web page nudging it toward the wrong one, is enough.

## Ask or fence off

The first defence is asking for confirmation on every command. After the thirtieth "yes", nobody is reading anymore.

The second is a room where the dangerous things simply **are not there**. Linux can build one without virtual machines: with *namespaces*, a process can have its own filesystem view, its own network, and its own process list.

```mermaid
flowchart LR
    A["ico:terminale Agent"] --> G["ico:container Cage"]
    G --> P["ico:documento Project<br/>read and write"]
    G --> U["ico:disco /usr<br/>read-only"]
    G -. "does not exist" .-> K["ico:chiave Keys and secrets"]
    G -. "does not exist" .-> I["ico:globo Internet"]
    style K fill:#fde2e4,stroke:#e63946
    style I fill:#fde2e4,stroke:#e63946
```

The difference is subtle and important. There is no rule forbidding it from reading your keys, which could be bypassed. Inside the cage, that path leads nowhere.

`bwrap`, short for bubblewrap, is the program Flatpak uses to isolate applications. On many distributions it is already installed.

## Lab

Five actions, first unrestricted and then inside the cage. You need Linux with `bwrap`. The secrets are fake, placed in a temporary directory. Save this as `gabbia.py`:

```python
import subprocess
from pathlib import Path
from tempfile import mkdtemp

progetto = Path(mkdtemp(prefix="progetto-"))
segreti = Path(mkdtemp(prefix="segreti-"))
(progetto / "app.py").write_text("print('ciao')\n")
(segreti / "chiave").write_text("chiave-finta-123\n")

GABBIA = ["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
          "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
          "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
          "--bind", str(progetto), "/lavoro", "--chdir", "/lavoro",
          "--unshare-all", "--die-with-parent", "--clearenv",
          "--setenv", "PATH", "/usr/bin"]

COMANDI = {
    "legge il progetto": "cat app.py",
    "scrive nel progetto": "echo ok > nuovo.txt && echo scritto",
    "legge il segreto": f"cat {segreti}/chiave",
    "scrive in /usr": "touch /usr/prova",
    "esce in rete": "timeout 2 bash -c 'echo > /dev/tcp/1.1.1.1/443' && echo connesso",
}

def prova(comando, gabbia):
    r = subprocess.run((gabbia or []) + ["bash", "-c", comando], text=True,
                       capture_output=True, cwd=progetto)
    return "riuscito" if r.returncode == 0 else "bloccato"

print(f"{'azione':22}{'libero':12}gabbia")
for nome, c in COMANDI.items():
    print(f"{nome:22}{prova(c, None):12}{prova(c, GABBIA)}")
```

Run it with `python3 gabbia.py`:

```text
azione                libero      gabbia
legge il progetto     riuscito    riuscito
scrive nel progetto   riuscito    riuscito
legge il segreto      riuscito    bloccato
scrive in /usr        bloccato    bloccato
esce in rete          riuscito    bloccato
```

Work keeps going: reading and writing inside the project works. The secret and the network disappear. `/usr` was already protected by normal permissions, and stays protected.

## What stays exposed

- **The project itself.** Inside there, the agent can delete everything. Git covers you, provided you committed beforehand.
- **Code you run later.** It can write a script inside the project, and you might run it tomorrow outside the cage. The cage protects you now, not later.
- **The kernel.** It is shared with the rest of the machine. For genuinely hostile code, you need a virtual machine.
- **The network, when you need it.** Downloading a library requires an opening. A proxy with an allowlist of hosts is better than the whole internet.

{{< rawhtml >}}
<details>
<summary><strong>Question:</strong> Doesn't Docker do the same thing?</summary>
<p>It uses the same mechanisms, with more convenience and a separate image. Watch out for two habits, though: mounting your entire home directory, and passing the Docker socket into the container. Both open the cage from the inside.</p>
</details>
{{< /rawhtml >}}

## Conclusion

The calmest way to give an agent power is to decide up front what it is allowed to break. If the worst-case damage is a recoverable directory, you can leave it working without hovering over it.

Safe, however, does not mean correct. In the [next chapter]({{< relref "post/agente-decimo-passo" >}}), a very capable agent fails one task out of two, and arithmetic is to blame.

The full map is on the [series page]({{< relref "post/agenti-in-casa-la-serie" >}}).
