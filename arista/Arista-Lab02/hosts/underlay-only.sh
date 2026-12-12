#!/bin/sh
set -eu
# Run INSIDE a lab Linux container. Never changes eth0 or its management default route.
if ip link show bond0 >/dev/null 2>&1; then
    ip -4 addr flush dev bond0
    ip link set bond0 down
    ip link delete bond0
fi
for dev in "$@"; do
    ip link show "$dev" >/dev/null
    ip -4 addr flush dev "$dev"
    ip link set "$dev" down
    ip -4 neigh flush dev "$dev" 2>/dev/null || true
done
ip -br addr
ip -4 route
