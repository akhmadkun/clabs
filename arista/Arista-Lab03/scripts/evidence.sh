#!/usr/bin/env bash
set -euo pipefail
root=${1:?checkpoint directory}; phase=${2:?ebgp|ospf|isis}; label=${3:-healthy}
source "$root/targets.env"
mkdir -p evidence
case "$phase" in
 ebgp) cmds=('show ip bgp summary' 'show ip bgp');;
 ospf) cmds=('show ip ospf neighbor' 'show ip ospf interface' 'show ip ospf database router');;
 isis) cmds=('show isis neighbors' 'show isis interface' 'show isis database detail');;
 *) exit 2;;
esac
for n in SP1 SP2 LF1 LF2 LF3 LF4; do
 { for c in "${cmds[@]}" 'show ip interface brief' 'show ip route'; do echo "=== $c ==="; docker exec "$n" Cli -p 15 -c "$c"; done; } | tee "evidence/$phase-$label-$n.txt"
done
{ date -Is; docker exec LF3 Cli -p 15 -c "show ip route $LF4_LO/32"; docker exec LF4 Cli -p 15 -c "show ip route $LF3_LO/32"; docker exec LF3 Cli -p 15 -c "ping $LF4_LO source $LF3_LO"; docker exec LF4 Cli -p 15 -c "ping $LF3_LO source $LF4_LO"; } | tee "evidence/$phase-$label-ping.txt"
