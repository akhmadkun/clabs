#!/bin/sh
set -eu
ip link show bond0 >/dev/null 2>&1 || ip link add bond0 type bond mode 802.3ad miimon 100 lacp_rate fast
for dev in eth1 eth2; do
  if [ "$(basename "$(readlink /sys/class/net/$dev/master || true)")" != bond0 ]; then
    ip link set "$dev" down
    ip link set "$dev" master bond0
  fi
  ip link set "$dev" up
done
ip link set bond0 up
ip addr replace 10.110.0.11/24 dev bond0
ip route replace 10.120.0.0/24 via 10.110.0.1 dev bond0
