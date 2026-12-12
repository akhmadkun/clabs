#!/usr/bin/env bash
set -euo pipefail
root=${1:?Usage: apply.sh CHECKPOINT_DIRECTORY ebgp|ospf|isis}
phase=${2:?Specify phase}
case "$phase" in ebgp|ospf|isis) ;; *) exit 2;; esac
nodes=(SP1 SP2 LF1 LF2 LF3 LF4)
for n in "${nodes[@]}"; do
  test -s "$root/$phase/$n.cfg"
  test "$(docker inspect -f '{{.State.Running}}' "$n")" = true
  grep -qx "hostname $n" "$root/$phase/$n.cfg" || { echo "Hostname mismatch: $n"; exit 1; }
done
for n in "${nodes[@]}"; do
  docker cp "$root/$phase/$n.cfg" "$n:/mnt/flash/lab03-$phase.cfg"
done
for n in "${nodes[@]}"; do
  echo "=== $n : $phase ==="
  output=$(docker exec "$n" Cli -p 15 -c "configure replace flash:lab03-$phase.cfg" 2>&1) || { echo "$output"; exit 1; }
  echo "$output"
  if grep -Eiq '(^%|invalid input|error|failed|aborted|incomplete command)' <<< "$output"; then echo "STOP: inspect $n; restore ebgp if needed"; exit 1; fi
done
echo 'Verify every node before saving. No write memory performed.'
