#!/bin/bash
# Run Files (Nautilus) on a session bus of its own.
# D-Bus starts the helpers (gvfs, trash, ...) when they are needed, and they
# exit with the bus, which is closed as soon as Nautilus exits.

exec dbus-run-session -- nautilus
