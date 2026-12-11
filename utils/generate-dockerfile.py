"""Generate the Dockerfile from Dockerfile.template and config.yaml.

Each app gets its own layer, in the order of config.yaml, so Docker only
reinstalls an app when its build steps (or an app above it in the list) change.

Only the `build` plays of each playbook go into that layer (written to .build/),
so editing the `startup` plays does not reinstall anything.
"""
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / ".build"
MARKER = "# @APPS@\n"

config = yaml.safe_load((ROOT / "config.yaml").read_text())
apps = config.get("apps") or []

shutil.rmtree(BUILD_DIR, ignore_errors=True)
layers = []

for app in apps:
    app_dir = ROOT / "apps" / app
    playbook = app_dir / "playbook.yaml"
    if not playbook.exists():
        print(f"ERROR: No playbook found for '{app}' at {playbook}")
        sys.exit(1)

    plays = yaml.safe_load(playbook.read_text())
    build_plays = [p for p in plays if "build" in p.get("tags", [])]

    # Any extra file in the app folder is available to its build steps
    shutil.copytree(app_dir, BUILD_DIR / app,
                    ignore=shutil.ignore_patterns("compose.yaml", "playbook.yaml"))
    (BUILD_DIR / app / "playbook.yaml").write_text(
        yaml.safe_dump(build_plays, sort_keys=False, allow_unicode=True))

    layers.append(
        f"# --- {app} ---\n"
        f"COPY .build/{app}/ /apps/{app}/\n"
        f"RUN ansible-playbook /apps/{app}/playbook.yaml -i localhost, --tags build\n"
    )

template = (ROOT / "Dockerfile.template").read_text()
if MARKER not in template:
    print("ERROR: '# @APPS@' line not found in Dockerfile.template")
    sys.exit(1)

header = "# Generated from Dockerfile.template and config.yaml, do not edit\n"
(ROOT / "Dockerfile").write_text(header + template.replace(MARKER, "\n".join(layers)))

print(f"==> Dockerfile generated with one layer per app: {apps}")
