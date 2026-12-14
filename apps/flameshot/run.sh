#!/bin/bash
# Take one screenshot and put it on the clipboard.
# On X11 the clipboard is emptied when the program that owns it exits, so xclip
# stays in the background holding the image, until something else is copied.

image=$(mktemp)
trap 'rm -f "$image"' EXIT

# --raw writes the image of a finished capture to stdout
flameshot gui --raw > "$image"

# A cancelled capture writes nothing: leave the clipboard as it was
if [ -s "$image" ]; then
    # xclip must not keep the launcher's pipes, or the app stays "running"
    xclip -selection clipboard -t image/png -i "$image" >/dev/null 2>&1
fi
