#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for h in H1 H2 H3 EXT1; do
    case "$h" in H1|H3) set -- eth1 eth2;; *) set -- eth1;; esac
    docker exec -i "$h" sh -s -- "$@" < hosts/underlay-only.sh
done
