#!/usr/bin/env bash
set -euo pipefail
out=${1:?Usage: capture.sh NEW_DIRECTORY}
mkdir "$out"
for n in SP1 SP2 LF1 LF2 LF3 LF4; do
  docker exec "$n" Cli -p 15 -c 'show ip bgp summary' | tee "$out/$n.bgp.txt"
  docker exec "$n" Cli -p 15 -c 'copy running-config flash:lab03-source-ebgp.cfg'
  docker cp "$n:/mnt/flash/lab03-source-ebgp.cfg" "$out/$n.cfg"
  docker exec "$n" Cli -p 15 -c 'show ip interface brief' > "$out/$n.interfaces.txt"
done
for n in H1 H2 H3 EXT1; do
  docker exec "$n" sh -c 'ip -d link show; ip -br addr; ip route show; for f in /proc/net/bonding/*; do [ ! -f "$f" ] || cat "$f"; done' > "$out/$n.host.txt"
done
printf 'Saved baseline to %s. Confirm all eight BGP sessions are healthy before proceeding.\n' "$out"
