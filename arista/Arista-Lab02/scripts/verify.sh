#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p evidence
for n in SP1 SP2 LF1 LF2 LF3 LF4; do
    { date -Is; docker exec "$n" Cli -p 15 -c 'show ip bgp summary'; docker exec "$n" Cli -p 15 -c 'show ip route'; } | tee "evidence/$n.txt"
done
docker exec LF3 Cli -p 15 -c 'show ip bgp 10.255.0.4/32'
docker exec LF3 Cli -p 15 -c 'ping 10.255.0.4 source 10.255.0.3'
docker exec LF4 Cli -p 15 -c 'ping 10.255.0.3 source 10.255.0.4'
