"""Print the apps that config.yaml enables.

  profiles.py               apps for a plain `make run`
  profiles.py <profile>     apps for `make run <profile>`
  profiles.py --installed   apps installed in the image
"""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

# Apps that must be asked for by name in a profile: a plain run leaves them out
OPT_IN = {"docker"}

# Apps that keep their settings in another app's data folder, so both must be
# enabled together
NEEDS = {
    "latex": ["vscode"],
    "claude_code": ["vscode"],
    "rust": ["vscode"],
}

# Make targets, which therefore cannot be profile names
RESERVED = {"help", "run", "build", "generate", "check-profile", "check-rebuild"}


def fail(message):
    sys.exit(f"ERROR: {message}")


def load_config():
    return yaml.safe_load((ROOT / "config.yaml").read_text()) or {}


def enabled_apps(profile=None):
    config = load_config()
    installed = config.get("apps") or []
    profiles = config.get("profiles") or {}

    reserved = RESERVED & set(profiles)
    if reserved:
        fail(f"these profile names are Make targets, rename them: {', '.join(sorted(reserved))}")

    if profile is None:
        apps = [a for a in installed if a not in OPT_IN]
    else:
        if profile not in profiles:
            names = ", ".join(profiles) or "none"
            fail(f"unknown profile '{profile}'. Profiles in config.yaml: {names}")
        wanted = (config.get("common") or []) + (profiles[profile] or [])
        apps = list(dict.fromkeys(wanted))

    for app in apps:
        if app not in installed:
            fail(f"'{app}' is used by profile '{profile}' but is not listed under 'apps' in config.yaml")
        for needed in NEEDS.get(app, []):
            if needed not in apps:
                fail(f"'{app}' needs '{needed}': add it to the same profile")

    return apps


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--installed"]:
        print(" ".join(load_config().get("apps") or []))
    else:
        print(" ".join(enabled_apps(*args)))
