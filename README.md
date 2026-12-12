# researcher-deskless

> A portable Docker environment for researchers. Carry your full research setup (references, notes, writing and coding tools) on a USB drive and run it on any Ubuntu machine.

A minimal GUI launcher lets you start any tool independently. The launcher stays open so you can run multiple apps at the same time.

---

## What's inside

Each tool is an app you can enable in `config.yaml`, using the name in the first column.

| App | Tool | Purpose | Needs |
|-----|------|---------|-------|
| `zotero` | [Zotero](https://www.zotero.org/) | Reference manager: collect, organize, cite | |
| `obsidian` | [Obsidian](https://obsidian.md/) | Knowledge base: notes, links, ideas | |
| `git` | [Git](https://git-scm.com/) | Version control, with SSH access through the host's agent (command line only, no launcher entry) | |
| `vscode` | [VS Code](https://code.visualstudio.com/) | Code and text editor | |
| `latex` | [LaTeX Workshop](https://github.com/James-Yu/LaTeX-Workshop) | LaTeX writing: TeX Live (full), LaTeX Workshop, LTeX+ grammar check (US English) | `vscode` |
| `claude_code` | [Claude Code](https://docs.anthropic.com/en/docs/claude-code) | AI coding assistant: CLI and VS Code extension | `vscode` |
| `rust` | [Rust](https://www.rust-lang.org/) | Rust toolchain (rustup), rust-analyzer, CodeLLDB | `vscode` |
| `uv` | [uv](https://docs.astral.sh/uv/) | Python package and project manager (command line only, no launcher entry) | |
| `freecad` | [FreeCAD](https://www.freecad.org/) | 3D CAD modeller | |
| `chrome` | [Google Chrome](https://www.google.com/chrome/) | Web browser | |
| `nautilus` | [Files](https://apps.gnome.org/Nautilus/) | File manager | |
| `terminal` | [Terminator](https://gnome-terminator.org/) | Terminal emulator | |
| `syncthing` | [Syncthing](https://syncthing.net/) | File synchronization between devices | |
| `docker` | [Docker CLI](https://docs.docker.com/reference/cli/docker/) | Run containers from the drive on the host's Docker (command line only, no launcher entry). Off by default, [read this first](#docker) | |
| `desktop` | [XFCE](https://www.xfce.org/) | Full desktop environment in its own window | |

Apps in the **Needs** column must be listed **before** the app that needs them in `config.yaml`.

All data lives on the drive. All tools run in Docker. No installation required on the host beyond Docker itself.

---

## Requirements

Every host machine needs:

- Ubuntu 22.04 or later, on an x86_64 processor
- Docker with Docker Compose 2.20 or later, usable without `sudo`
- An X11 display (standard on Ubuntu with Xorg), with `DISPLAY` and `XAUTHORITY` set
- `make` and `xhost` (package `x11-xserver-utils`)

To build the image you also need internet access, `python3` and PyYAML (`python3-yaml`).

Optional, on the machine where you build: `pigz` (`sudo apt install pigz`) saves the image much faster, using all CPU cores.

---

## Project structure

```
researcher-deskless/
├── apps/
│   └── <name>/                ← One folder per app
│       ├── compose.yaml       ← Compose fragment (volumes, devices, environment)
│       └── playbook.yaml      ← Ansible playbook (install + startup)
├── data/
│   └── <name>/                ← The app's files (auto-created)
├── utils/
│   ├── entrypoint.sh          ← Container entrypoint
│   ├── generate-compose.py    ← Generates compose.yaml from config.yaml
│   ├── generate-dockerfile.py ← Generates the Dockerfile, one layer per app
│   ├── launcher.py            ← GUI launcher
│   └── startup.py             ← Runs playbooks at startup
├── compose.main.yaml          ← Base compose file (generic, never edited)
├── .build/                    ← Generated build steps of each app, do not edit
├── compose.yaml               ← Generated from config.yaml, do not edit
├── config.yaml                ← Edit this to choose your apps
├── Dockerfile.template        ← Base of the Dockerfile
├── Dockerfile                 ← Generated from config.yaml, do not edit
├── LICENSE
├── Makefile
└── README.md
```

---

## Getting started

### 1. Clone the repository onto your USB drive

```bash
git clone https://github.com/gioelemigno/researcher-deskless.git /media/$USER/your-drive/researcher-deskless
cd /media/$USER/your-drive/researcher-deskless
```

### 2. Choose your apps

Edit `config.yaml` to select which apps to install:

```yaml
apps:
  - zotero
  - obsidian
  - vscode
  - latex      # needs vscode, listed above
  # - freecad
```

### 3. Build the Docker image

Do this once on any machine with internet access:

```bash
make build
```

This generates `compose.yaml` and the `Dockerfile`, builds the image, and saves it as `researcher-deskless-<version>.tar.gz` on the drive (the version is set by `VERSION` in the `Makefile`).

### 4. Run

On any Ubuntu machine:

```bash
make run
```

If the app list in `config.yaml` has changed since the last build, the image will be rebuilt automatically. If the image is not loaded on the current machine, it will be loaded from `researcher-deskless-<version>.tar.gz`. The launcher window will then open.

Only the app list is checked. After editing a playbook, a compose file or anything in `utils/`, run `make build` yourself.

---

## The launcher

When you run `make run`, a small GUI launcher opens, with one card for each installed app that has a launcher entry (`git` and `uv` have none). Each app runs as an independent process, so you can run multiple tools at the same time or restart one if it crashes.

```
┌─────────────────────────────────────┐
│         researcher-deskless         │
│      Launch your research tools     │
│                                     │
│  ┌─────────────┐  ┌─────────────┐   │
│  │   Zotero    │  │  Obsidian   │   │
│  │   running   │  │ not running │   │
│  │ [ Launch ]  │  │ [ Launch ]  │   │
│  │    [ ≡ ]    │  │    [ ≡ ]    │   │
│  └─────────────┘  └─────────────┘   │
│                                     │
│   Close this window to exit all apps│
└─────────────────────────────────────┘
```

The `≡` button opens a menu:

- **Logs:** the app's output, useful when something does not start
- **Stop:** ask the app to close
- **Kill:** force it to close

Closing the launcher terminates all running apps.

---

## Makefile targets

| Target | Description |
|--------|-------------|
| `make run` | Rebuild if config changed, load image if needed, start the launcher |
| `make build` | Generate compose, build image and save to tar |
| `make generate` | Generate compose.yaml and Dockerfile from config.yaml |
| `make help` | Show available targets |

---

## How it works

The container starts as root, creates a `researcher` user with UID/GID 1000, fixes ownership of the data directories, then drops privileges before launching the GUI launcher.

The UID/GID is fixed to 1000 on purpose (see `PUID`/`PGID` in the `Makefile`). It does not follow the host user, so files on the drive keep the same owner on every machine and the same image runs on every host. On a host where your UID is not 1000:

- you need `sudo` to edit files in `data/` directly from the host (the apps inside the container are not affected);
- audio is forwarded through a small proxy (`socat`) that runs as your host UID (the SSH agent always goes through it).

Ownership only matters on filesystems that store it, such as ext4. On exFAT or FAT32 drives it is ignored.

### Docker

The `docker` app lets you run `docker` and `docker compose` from a terminal inside the container. It is off by default: uncomment it in `config.yaml`.

> **Warning:** this gives everything inside the container, including AI assistants, scripts and editor extensions, the equivalent of **root on the host**. Read [Security](#security) before you enable it.

Containers run on the **host's** Docker, next to researcher-deskless, not inside it:

- images, containers and volumes are stored on the host, not on the drive;
- containers you start keep running after you close the launcher, until you stop them.

#### Mounting folders

The host's Docker reads bind mount paths from the host, where `/data` does not exist. Work from `$HOST_DATA`, which is the same `data/` folder under its path on the host:

```bash
cd "$HOST_DATA/claude_code/projects/my-project"
docker run --rm -v "$PWD:/app" python:3.12 ls /app
```

Do the same before `docker compose up` if the Compose file mounts local folders. From a `/data/...` path, Docker does not report an error: it creates an empty folder on the host and mounts that instead.

Only folders under `data/` can be mounted this way. `docker build` works from any folder.

Each app is fully self-contained in its `apps/<name>/` folder:

- `playbook.yaml` — declares apt packages, downloads and installs the app, registers it with the launcher, and handles startup setup
- `compose.yaml` — declares the app's volume mounts

```
USB drive
├── researcher-deskless-<version>.tar.gz  ──►  docker load
├── data/zotero/   ── -v mount ──►  /data/zotero   (inside container)
└── utils/launcher.py                    │
                                    Tkinter GUI
                                    ┌────┴─────┐
                                 Zotero    Obsidian
                                    └────┬─────┘
                                    X11 display  ──►  your screen
```

The container shares the host's network and IPC namespaces, and runs with the `SYS_ADMIN` capability and without a seccomp profile. It is not a strong sandbox: run only software you trust in it.

### Git and SSH

With the `git` app enabled, do this once, on the first run. Everything is saved on the drive in `data/git/`.

Open a terminal inside the container (the `terminal` app, or the terminal in VS Code).

**1. Set your identity**

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

**2. Generate an SSH key for the drive**

```bash
ssh-keygen -t ed25519 -C "researcher-deskless" -f /data/git/ssh/id_ed25519
```

When asked for a passphrase:

- **If the drive is not encrypted,** set one: it protects the key if you lose the drive. You will be asked for it on every push and pull.
- **If the drive is encrypted,** you can leave it empty (press Enter twice). The encryption protects the key while the drive is locked, but not while it is unlocked: anything that can read the file then can copy it.

**3. Add the key to GitHub**

Print the public key and copy the whole line:

```bash
cat /data/git/ssh/id_ed25519.pub
```

On GitHub, open [Settings → SSH and GPG keys](https://github.com/settings/keys), click **New SSH key**, give it a title (for example `pendrive`), keep the type **Authentication Key**, paste the line and click **Add SSH key**.

**4. Restart and check**

Close the launcher, run `make run` again, then in a container terminal:

```bash
ssh -T git@github.com
```

It should answer `Hi <your-username>!`. You can now push from any machine you plug the drive into.

#### Which key is used

| On the drive | SSH uses |
|--------------|----------|
| `data/git/ssh/id_ed25519` exists | the drive's key; the host's SSH agent is not forwarded |
| no key | the host's SSH agent, if there is one |

This is checked when the container starts.

- **Drive key:** you are the same GitHub user on every machine. Use it only on machines you trust. If you lose the drive, delete the key on GitHub.
- **Host agent:** the private key never enters the container, but you are whoever that key belongs to. Anything running in the container can use the agent while it is up; add your key with `ssh-add -c` on the host to confirm each use.

---

## Data and privacy

Each app keeps its files on the drive under `data/`, which appears as `/data/` inside the container:

| App | Folder on the drive | What is in it |
|-----|---------------------|---------------|
| `zotero` | `data/zotero/` | Profile, and the library in `storage/` |
| `obsidian` | `data/obsidian/` | Settings; create your vaults in `vaults/` |
| `git` | `data/git/` | Git configuration, SSH key, known hosts |
| `vscode` | `data/vscode/` | Settings; `workspace/` for your files |
| `latex` | `data/latex/` | LaTeX projects |
| `claude_code` | `data/claude_code/` | `config/` and `projects/` |
| `rust` | `data/rust/` | Rust projects |
| `uv` | `data/uv/` | Cache, Python versions, installed tools |
| `freecad` | `data/freecad/` | Settings and files |
| `chrome` | `data/chrome/` | Browser profile |
| `nautilus` | `data/nautilus/` | `files/` (Documents, Downloads, Pictures, ...) |
| `syncthing` | `data/syncthing/` | Configuration |
| `desktop` | `data/desktop/` | XFCE settings |

**Everything outside `/data/` is lost when you close the launcher.** In particular:

- Save your files, and point Syncthing's folders and browser downloads, somewhere under `/data/`.
- The home folder (`/home/researcher`) is not kept, so shell history is lost.
- VS Code extensions you install yourself are not kept. Those installed at build time are part of the image.
- Rust's Cargo cache and `cargo install` binaries (`/data/cargo`) are not kept yet: this folder is not mounted on the drive.
- Start Claude Code from its launcher entry. Run from the `terminal` app, `claude` does not use the configuration on the drive.

The data is not encrypted by this project. Encrypt the drive if you need that.

On the host, Docker keeps the image and the build cache (and, with the [`docker`](#docker) app, whatever you create with it). To remove them:

```bash
docker image rm researcher-deskless:<version>
docker builder prune -a    # clears Docker's whole build cache
```

---

## Security

The container makes your setup portable. It is **not a sandbox**: do not rely on it to run code you do not trust.

### Without the `docker` app

The apps run as the unprivileged `researcher` user, but the container is closely tied to the host:

| Setting | What it means |
|---------|---------------|
| X11 socket, `xhost +local:docker` | Apps can see your screen, read what you type in other windows and send input to them. The `xhost` permission covers local connections in general and stays until you log out; `xhost -local:docker` removes it. |
| `network_mode: host` | Apps share the host's network, including services listening on `localhost`. |
| `ipc: host` | Apps share the host's shared memory. |
| `SYS_ADMIN`, `seccomp:unconfined` | Weaker isolation than a default container: breaking out is easier. |
| PulseAudio socket | Apps can play and record audio. |
| Host SSH agent (`git` app, no key on the drive) | Apps can authenticate as you, see [Which key is used](#which-key-is-used). |

### With the `docker` app

Access to the Docker socket is **root access to the host**, with no password. For example, any process in the container can start a new container that mounts the host's whole disk. It can then read and change any file, including other users' files, and install something that stays after you unplug the drive. Running as `researcher` does not prevent this.

- Enable it only if you need it, and comment it out again in `config.yaml` when you do not.
- Do not use it on machines where you are not allowed to have root, such as shared or work computers, even if your user can already run Docker there.
- Be careful with what runs unattended: AI assistants allowed to execute commands, editor extensions, install scripts of packages.
- Check what you left running with `docker ps` before you unplug the drive.

### The drive and the machines you use

- `make run` runs the `Makefile` and loads the image from the drive on the host. Anyone who can write to the drive, including a compromised machine you plugged it into, can change what runs on the next one.
- Whoever controls a host can read everything the container uses, including the files and keys on the unlocked drive. Use the drive only on machines you trust.
- The data is not encrypted by this project, see [Data and privacy](#data-and-privacy).

---

## Build time

Each app is installed in its own Docker layer, in the order of `config.yaml`. When you rebuild, Docker reuses the layers that did not change:

- changing the `startup` plays of an app reinstalls nothing;
- changing the `build` plays of an app reinstalls it **and every app below it** in `config.yaml`;
- adding an app at the end of the list installs only that app.

So keep slow, rarely changed apps (such as `latex`) at the top. The cache is stored by Docker on the host, so the first build on a new machine installs everything.

Cached apps are not updated. To get the latest versions, rebuild from scratch:

```bash
make generate
docker builder prune -a    # clears Docker's whole build cache
make build
```

---

## Adding a new app

1. Create `apps/<name>/playbook.yaml` with `build` and `startup` tagged plays
2. Create `apps/<name>/compose.yaml` with the app's volume mounts
3. Add the app name to `config.yaml`
4. Run `make build`

A minimal `compose.yaml` (paths are relative to the app folder):

```yaml
services:
  main:
    volumes:
      - ../../data/myapp:/data/myapp
```

The `playbook.yaml` structure:

```yaml
- name: Install MyApp
  hosts: localhost
  connection: local
  tags: build
  tasks:
    - name: Install apt dependencies
      apt:
        name: [...]
        state: present

    - name: Register with launcher
      copy:
        dest: /opt/launcher/apps/myapp.json
        content: |
          {
            "name": "MyApp",
            "cmd": ["/opt/myapp/myapp", "--no-sandbox"],
            "color": "#hexcolor",
            "env": {}
          }

- name: Setup MyApp at startup
  hosts: localhost
  connection: local
  tags: startup
  tasks:
    - name: Create data directories
      file:
        path: /data/myapp
        state: directory
        owner: "{{ lookup('env', 'PUID') }}"
        group: "{{ lookup('env', 'PGID') }}"
        mode: '0755'
```

---

## Roadmap

- [x] Zotero 9
- [x] Obsidian
- [x] GUI launcher
- [x] Ansible-based app management
- [x] Config-driven builds

---

## Contributing

Pull requests are welcome. If something does not work on your machine, open an issue with your Ubuntu version and the output of `make run`.

---

## License

MIT