#!/bin/bash
# Take one screenshot with Flameshot.
# The Flameshot daemon holds what you copy (on X11 the clipboard is emptied when
# the program that owns it exits) and the images you pin, so it is started on the
# first capture and left running until the launcher is closed.
#
# Do not pass --raw or other actions to `flameshot gui`: it then hides the Save,
# Copy and Pin buttons.

# A session bus at a fixed address, so that later captures find the same daemon
export DBUS_SESSION_BUS_ADDRESS=unix:path=/tmp/flameshot-bus

# Prints whether the daemon is on the bus; fails if there is no bus
daemon_status() {
    dbus-send --session --print-reply --dest=org.freedesktop.DBus /org/freedesktop/DBus \
        org.freedesktop.DBus.NameHasOwner string:org.flameshot.Flameshot 2>/dev/null
}

if ! daemon_status >/dev/null; then
    rm -f /tmp/flameshot-bus
    dbus-daemon --session --fork --address="$DBUS_SESSION_BUS_ADDRESS"
fi

if ! daemon_status | grep -q 'boolean true'; then
    # Its own session and no launcher pipes: it must outlive this script
    setsid flameshot >/dev/null 2>&1 &
    for _ in {1..50}; do
        daemon_status | grep -q 'boolean true' && break
        sleep 0.1
    done
fi

exec flameshot gui
