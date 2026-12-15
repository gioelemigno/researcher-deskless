#!/bin/bash
set -e

RUN_UID=${PUID:-1000}
RUN_GID=${PGID:-1000}
HOST_UID=${HOST_UID:-$RUN_UID}

echo "==> Running as PUID=$RUN_UID PGID=$RUN_GID (host UID: $HOST_UID)"
echo "==> DISPLAY=$DISPLAY"

groupadd -f -g "$RUN_GID" researcher
id -u researcher &>/dev/null || useradd -u "$RUN_UID" -g "$RUN_GID" -m -s /bin/bash researcher
# Home is mounted from the drive and may belong to the host user: only its top folder needs fixing
chown "$RUN_UID:$RUN_GID" /home/researcher

# Host sockets only accept the host user, whose UID may differ from ours.
# socat runs as the host UID and exposes a socket our group can use.
proxy_socket() {
    setpriv --reuid="$HOST_UID" --regid="$RUN_GID" --clear-groups \
        socat "UNIX-LISTEN:$2,fork,unlink-early,mode=660" "UNIX-CONNECT:$1" &
}
install -d -o "$HOST_UID" -g "$RUN_GID" -m 0750 /run/proxy

# SSH (git app): a key on the drive takes priority over the host's agent.
# Otherwise the host's key is tried first, and it may belong to another account.
if [ -f /data/git/ssh/id_ed25519 ]; then
    echo "==> Using the SSH key on the drive"
elif [ -S /run/host/ssh-agent.sock ]; then
    echo "==> Forwarding host SSH agent"
    proxy_socket /run/host/ssh-agent.sock /run/proxy/ssh-agent.sock
fi

# PulseAudio: only needs the proxy when the UIDs differ
PULSE_SOCKET="/run/user/$RUN_UID/pulse/native"
if [ "$HOST_UID" != "$RUN_UID" ] && [ -S "$PULSE_SOCKET" ]; then
    echo "==> Forwarding host PulseAudio"
    proxy_socket "$PULSE_SOCKET" /run/proxy/pulse.sock
    export PULSE_SERVER=unix:/run/proxy/pulse.sock
    # Shared memory does not work through the proxy
    mkdir -p /etc/pulse/client.conf.d
    echo "enable-shm = no" > /etc/pulse/client.conf.d/proxy.conf
fi

# Docker (docker app): the socket belongs to a group whose GID differs between
# machines, so give the user whatever group owns it here
if [ -S /var/run/docker.sock ]; then
    DOCKER_GID=$(stat -c %g /var/run/docker.sock)
    echo "==> Giving access to the host's Docker (GID $DOCKER_GID)"
    getent group "$DOCKER_GID" >/dev/null || groupadd -g "$DOCKER_GID" hostdocker
    usermod -aG "$DOCKER_GID" researcher
fi

mkdir -p /run/dbus
dbus-daemon --system --fork 2>/dev/null || true

echo "==> Running startup tasks..."
python3 /build/startup.py

echo "==> Launching researcher-deskless..."
exec gosu "$RUN_UID" python3 /opt/launcher/launcher.py 2>&1