import yaml
import sys
import os
from pathlib import Path

from profiles import enabled_apps

# Optional argument: the profile to run
apps = enabled_apps(*sys.argv[1:], warn=True)

includes = ["compose.main.yaml"]

dir_script = Path(__file__).resolve().parent

for app in apps:
    compose_fragment = f"apps/{app}/compose.yaml"
    if not os.path.exists(compose_fragment):
        print(f"ERROR: No compose fragment found for '{app}' at {compose_fragment}")
        sys.exit(1)
    includes.append(compose_fragment)
    dir_data_app = Path(dir_script / Path(f"../data/apps/{app}")).resolve()
    os.makedirs(dir_data_app, exist_ok=True)

os.makedirs(Path(dir_script / "../data/home").resolve(), exist_ok=True)

output = {"include": includes}

with open("compose.yaml", "w") as f:
    yaml.dump(output, f, default_flow_style=False)

print(f"==> compose.yaml generated with: {includes}")