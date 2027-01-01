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
| `flameshot` | [Flameshot](https://flameshot.org/) | Screenshots with annotations: **Launch** starts one, to copy, save or pin on screen. What you copy or pin lasts until you close the launcher | |
| `syncthing` | [Syncthing](https://syncthing.net/) | File synchronization between devices | |
| `docker` | [Docker CLI](https://docs.docker.com/reference/cli/docker/) | Run containers from the drive on the host's Docker (command line only, no launcher entry). Only enabled by [profiles](#profiles) that list it, [read this first](#docker) | |
| `nvidia` | [NVIDIA GPU](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/) | GPU access for CUDA programs such as PyTorch: **Launch** shows `nvidia-smi`. Skipped on machines that cannot provide it, see [NVIDIA GPU](#nvidia-gpu) | `terminal` |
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

To use an NVIDIA GPU, the host also needs the NVIDIA driver and NVIDIA Container Toolkit, see [NVIDIA GPU](#nvidia-gpu).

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
├── data/                      ← Your files and settings (auto-created)
│   ├── home/                  ← The home folder: your documents, projects, downloads
│   └── apps/
│       └── <name>/            ← The app's settings and files
├── utils/
│   ├── entrypoint.sh          ← Container entrypoint
│   ├── generate-compose.py    ← Generates compose.yaml from config.yaml
│   ├── generate-dockerfile.py ← Generates the Dockerfile, one layer per app
│   ├── launcher.py            ← GUI launcher
│   ├── profiles.py            ← Reads the apps and profiles in config.yaml
│   └── startup.py             ← Runs playbooks at startup
├── compose.main.yaml          ← Base compose file (generic, never edited)
├── .build/                    ← Generated build steps of each app, do not edit
├── compose.yaml               ← Generated from config.yaml, do not edit
├── config.yaml                ← Edit this to choose your apps
├── Dockerfile.template        ← Base of the Dockerfile
├── Dockerfile                 ← Generated from config.yaml, do not edit
├── .last-build                ← App list of the last build, do not edit
├── researcher-deskless-<version>.tar.gz ← The saved image, made by make build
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

Then group them into [profiles](#profiles), and remove from `common` and `profiles` any app you did not install.

### 3. Build the Docker image

Do this once on any machine with internet access:

```bash
make build
```

This generates `compose.yaml` and the `Dockerfile`, builds the image, and saves it as `researcher-deskless-<version>.tar.gz` on the drive (the version is set by `VERSION` in the `Makefile`).

### 4. Run

On any Ubuntu machine:

```bash
make run              # every installed app, except docker
make run <profile>    # only the apps of a profile, for example: make run write
```

If the app list in `config.yaml` has changed since the last build, the image will be rebuilt automatically. If the image is not loaded on the current machine, it will be loaded from `researcher-deskless-<version>.tar.gz`. The launcher window will then open.

Only the app list is checked. After editing a playbook, a compose file or anything in `utils/`, run `make build` yourself.

---

## Profiles

A profile is the set of apps you want for one session. All profiles share one image: `apps` in `config.yaml` says what is installed, and `profiles` says what is enabled when you run.

```yaml
apps:             # installed in the image
  - vscode
  - latex
  - obsidian
  - terminal

common:           # enabled in every profile
  - terminal

profiles:
  write:
    - vscode
    - latex
  notes:
    - obsidian
```

`make run notes` enables `obsidian` and `terminal`. The profiles that come with the project:

| Profile | For | Apps, besides `common` |
|---------|-----|------------------------|
| `write` | Papers and notes | `vscode`, `latex`, `zotero`, `obsidian`, `claude_code` |
| `notes` | Notes only | `obsidian` |
| `code` | Programming | `vscode`, `uv`, `rust`, `claude_code` |
| `cad` | 3D design | `freecad` |
| `dev` | Programming with containers | `vscode`, `uv`, `rust`, `claude_code`, `docker` |

`common` is `terminal`, `nautilus`, `chrome`, `git`, `syncthing`, `flameshot` and `nvidia`.

An app that is not enabled has no launcher entry, runs no startup tasks and gets none of its mounts (data folder, devices, sockets). Editing `common` or `profiles` does not rebuild the image.

Rules:

- every app in a profile must also be listed under `apps`;
- `latex`, `claude_code` and `rust` need `vscode` in the same profile, and `nvidia` needs `terminal`;
- only one profile can be given, and it cannot be named like a Make target (`build`, `help`, ...);
- a plain `make run` enables every installed app except `docker`;
- `nvidia` is skipped on machines that cannot provide the GPU.

### Which data is mounted

`data/home` is mounted in every profile, as the home folder `/home/researcher`. Every app can read and write it.

The rest of `data/` is not mounted as a whole: each app's `compose.yaml` mounts only its own folder from `data/apps/`, and only the enabled apps' files are used. Without `obsidian` in the profile, `data/apps/obsidian` stays on the drive and your notes are not visible at `/data/obsidian`.

You may still find an empty `/data/obsidian`. The image creates that folder, and those of `chrome`, `freecad`, `nautilus`, `syncthing` and `vscode`, at build time. It is not your data: it belongs to root, and anything in it is lost when you close the launcher.

**The exception is `docker`,** which mounts the whole of `data/` at its path on the host. In the `dev` profile your notes are reachable at `$HOST_DATA/apps/obsidian`, even without `obsidian`.

Limits:

- The software of the other apps is still in the image. For example, VS Code extensions installed by other apps still load, but what they save outside the enabled data folders is lost.
- The `docker` app mounts the whole of `data/`, so a profile with it can reach every app's files.
- Home is shared by all profiles: even `notes` can read what you keep in `data/home`.
- A profile limits one session, not the drive: see [Security](#security).

---

## The launcher

When you run `make run`, a small GUI launcher opens, with one card for each enabled app that has a launcher entry (`git` and `uv` have none). Each app runs as an independent process, so you can run multiple tools at the same time or restart one if it crashes.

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
| `make run [profile]` | Rebuild if the app list changed, load image if needed, start the launcher |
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

Each app is fully self-contained in its `apps/<name>/` folder:

- `playbook.yaml` — declares apt packages, downloads and installs the app, registers it with the launcher, and handles startup setup
- `compose.yaml` — declares the app's volume mounts

```
USB drive
├── researcher-deskless-<version>.tar.gz  ──►  docker load
├── data/apps/zotero/ ── -v mount ──►  /data/zotero   (inside container)
├── data/home/        ── -v mount ──►  /home/researcher
└── utils/launcher.py                    │
                                    Tkinter GUI
                                    ┌────┴─────┐
                                 Zotero    Obsidian
                                    └────┬─────┘
                                    X11 display  ──►  your screen
```

The container shares the host's network and IPC namespaces, and runs with the `SYS_ADMIN` capability and without a seccomp profile. It is not a strong sandbox: run only software you trust in it.

### Docker

The `docker` app lets you run `docker` and `docker compose` from a terminal inside the container. It is only enabled when you run a profile that lists it, such as `make run dev`.

> **Warning:** this gives everything inside the container, including AI assistants, scripts and editor extensions, the equivalent of **root on the host**. Read [Security](#security) before you enable it.

Containers run on the **host's** Docker, next to researcher-deskless, not inside it:

- images, containers and volumes are stored on the host, not on the drive;
- containers you start keep running after you close the launcher, until you stop them.

#### Mounting folders

The host's Docker reads bind mount paths from the host, where `/data` does not exist. Work from `$HOST_DATA`, which is the same `data/` folder under its path on the host:

```bash
cd "$HOST_DATA/home/my-project"
docker run --rm -v "$PWD:/app" python:3.12 ls /app
```

Do the same before `docker compose up` if the Compose file mounts local folders. From a `/data/...` path, Docker does not report an error: it creates an empty folder on the host and mounts that instead.

Only folders under `data/` can be mounted this way. `docker build` works from any folder.

### NVIDIA GPU

The `nvidia` app gives the container access to the host's NVIDIA GPU, for `nvidia-smi` and CUDA. The other apps do not use it to draw their windows.

The host needs:

- the NVIDIA driver;
- [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html), configured for Docker. Restart Docker after installing it.

To check a host:

```bash
docker run --rm --gpus all ubuntu:22.04 nvidia-smi
```

If the driver or the toolkit is missing, `make run` says so and starts without the app. The driver is not in the image, because it must match the one on the host.

#### PyTorch

CUDA is not in the image either: PyTorch brings its own, inside the project's virtual environment. With the `uv` app enabled:

```bash
uv init my-project && cd my-project
uv add torch
uv run python -c "import torch; print(torch.cuda.is_available())"
```

It should print `True`. This takes several GB on the drive for each project, plus uv's cache.

### Screenshots

Flameshot's **Launch** button starts one capture. Select an area, then copy it, save it or pin it on the screen.

- **Copy and Pin** are kept by a Flameshot process that starts with the first capture and stays in the background, even when the card shows *not running*. Closing the launcher ends it, so the copied image and the pins are lost.
- **Save** writes to `data/apps/flameshot/screenshots/` by default.
- While the Desktop app is open, its clipboard bridge handles text only and can overwrite a copied screenshot.

### Git and SSH

With the `git` app enabled, do this once, on the first run. Everything is saved on the drive in `data/apps/git/`.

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
| `data/apps/git/ssh/id_ed25519` exists | the drive's key; the host's SSH agent is not forwarded |
| no key | the host's SSH agent, if there is one |

This is checked when the container starts.

- **Drive key:** you are the same GitHub user on every machine. Use it only on machines you trust. If you lose the drive, delete the key on GitHub.
- **Host agent:** the private key never enters the container, but you are whoever that key belongs to. Anything running in the container can use the agent while it is up; add your key with `ssh-add -c` on the host to confirm each use.

---

## Data and privacy

Everything is kept on the drive under `data/`, in two places:

- `data/home/` is your home folder, `/home/researcher` in the container. It holds your files: `Documents`, `Downloads`, your projects. It also holds two small files, `.bashrc` and `.bash_profile`, that only point to the terminal's settings, and the shell, VS Code's terminal and other programs that do not know about this project put their own hidden files there too.
- `data/apps/<app>/` holds each app's settings and files. It appears as `/data/<app>/` inside the container.

| App | Folder on the drive | What is in it |
|-----|---------------------|---------------|
| `zotero` | `data/apps/zotero/` | Profile, and the library in `storage/` |
| `obsidian` | `data/apps/obsidian/` | Settings; create your vaults in `vaults/` |
| `git` | `data/apps/git/` | Git configuration, SSH key, known hosts |
| `vscode` | `data/apps/vscode/` | Settings; `workspace/` for your files |
| `latex` | `data/apps/latex/` | LaTeX projects |
| `claude_code` | `data/apps/claude_code/` | `config/` and `projects/` |
| `rust` | `data/apps/rust/` | Rust projects |
| `uv` | `data/apps/uv/` | Cache, Python versions, installed tools |
| `freecad` | `data/apps/freecad/` | Settings and files |
| `chrome` | `data/apps/chrome/` | Browser profile |
| `nautilus` | `data/apps/nautilus/` | Settings and cache of Files |
| `terminal` | `data/apps/terminal/` | `bashrc`, `inputrc`, `terminator.conf`, shell history |
| `syncthing` | `data/apps/syncthing/` | Configuration |
| `flameshot` | `data/apps/flameshot/` | Settings; saved screenshots in `screenshots/` |
| `desktop` | `data/apps/desktop/` | XFCE settings |

**Everything outside `/data/` and your home folder is lost when you close the launcher.** In particular:

- Save your files, and point Syncthing's folders and browser downloads, in your home folder or under `/data/`.
- The terminal's settings are written once: edit `/data/terminal/bashrc` to change your prompt or aliases. Delete a file there to get the default back. Do not edit `~/.bashrc`, it is rewritten at every start.
- If you share your home folder with Syncthing, share only the folders you need: it also holds hidden files such as caches.
- VS Code extensions you install yourself are not kept. Those installed at build time are part of the image.
- Rust's Cargo cache and `cargo install` binaries (`/data/cargo`) are not kept yet: this folder is not mounted on the drive.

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

- Use a profile with `docker` only when you need it. To rule it out altogether, comment it out under `apps` and remove it from the profiles.
- Profiles are not a security boundary between sessions: something running with Docker access can change `config.yaml`, the `Makefile` or the image on the drive, and so affect later sessions.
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
3. Add the app name under `apps` in `config.yaml`, and to the profiles that should have it
4. Run `make build`

Name the launcher file `<name>.json`, like the app folder, or the launcher will not show it in any session. If the app needs another one at run time, add it to `NEEDS` in `utils/profiles.py`.

A minimal `compose.yaml` (paths are relative to the app folder):

```yaml
services:
  main:
    volumes:
      - ../../data/apps/myapp:/data/myapp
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

## Future ideas

### Weight and dependencies

Not implemented yet. Today the apps are installed in the order they are written under `apps`, and you have to keep that order right by hand (see [Build time](#build-time)). The idea is that each app declares its own weight and dependencies in `apps/<name>/app.yaml`:

```yaml
weight: 100
needs: [vscode, texlive]
```

- A heavier app is installed earlier, whatever the order in `config.yaml`.
- A dependency wins over weight: what an app `needs` is always installed before it.
- Apps with the same weight are sorted by name. An app without a weight counts as 0 and is installed last.

**How to weigh an app.** Start from the size of its layer, shown by:

```bash
docker history --no-trunc --format '{{.Size}}  {{.CreatedBy}}' researcher-deskless:<version> | grep ansible-playbook
```

Then lower the weight of an app you change or update often, so that rebuilding it reinstalls fewer of the others. Leave gaps between the numbers so new apps fit in.

LaTeX shows why the two work together. TeX Live is by far the heaviest part but does not need VS Code, while the LaTeX extensions do. Split into two apps, `texlive` (a high weight, no dependencies) is installed first, and a change to `vscode` no longer reinstalls it.

Estimated starting weights, not measured: `texlive` 1000, `freecad` 500, `desktop` 400, `rust` 350, `vscode` 200, `chrome` 180, `zotero` and `obsidian` 150, `claude_code` 120, `latex` 100, `nautilus` 80, `docker` 60, `terminal`, `syncthing`, `git`, `uv` and `flameshot` 30.

---

## Moving from v0.8 or older

Before v0.9 each app folder was directly under `data/` and your files were in `data/nautilus/files`. Close the launcher, then do this once from the project folder on the host (add `sudo` if your user is not UID 1000):

```bash
cd data
rmdir home 2>/dev/null            # an empty one made by a newer start
mkdir -p apps
for d in */; do d=${d%/}; case $d in apps|home) ;; *) mv "$d" apps/ ;; esac; done
mv apps/nautilus/files home       # your Documents, Downloads, projects
rm -rf apps/nautilus/.cache       # old thumbnail failures
```

Nothing is deleted. If you skip this, the apps start with empty settings and an empty home, and your data stays where it is.

Claude Code names each project's history folder after the project's path, so for a project that was in `data/nautilus/files/code/x` and is now in `/home/researcher/code/x`, rename it:

```bash
cd data/apps/claude_code/config/projects
mv -- -data-nautilus-files-code-x -home-researcher-code-x
```

---

## Contributing

Pull requests are welcome. If something does not work on your machine, open an issue with your Ubuntu version and the output of `make run`.

---

## License

MIT