#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p checkpoints/actual
for n in SP1 SP2 LF1 LF2 LF3 LF4; do
    docker exec "$n" Cli -p 15 -c 'write memory'
    docker exec "$n" Cli -p 15 -c 'copy running-config flash:lab02-ebgp.cfg'
    docker cp "$n":/mnt/flash/lab02-ebgp.cfg "checkpoints/actual/$n.cfg"
done
