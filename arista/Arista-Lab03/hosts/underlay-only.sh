#!/usr/bin/env bash
# Fresh deployment only. Not for an existing Lab02 deployment.
set -euo pipefail
for n in H1 H2 H3 EXT1; do
  case "$n" in H1|H3) ports='eth1 eth2';; *) ports=eth1;; esac
  for i in $ports; do
    docker exec "$n" ip link set "$i" down
    docker exec "$n" ip addr flush dev "$i"
  done
  docker exec "$n" ip -br addr
  docker exec "$n" ip route show
 done
