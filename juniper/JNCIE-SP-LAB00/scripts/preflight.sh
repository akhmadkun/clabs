#!/usr/bin/env bash
set -euo pipefail
command -v containerlab; command -v docker; test -c /dev/kvm || { echo 'KVM device missing'; exit 1; }
docker image inspect vrnetlab/juniper_vjunos-router:25.4R1.12 >/dev/null
docker image inspect nicolaka/netshoot:v0.13 >/dev/null || echo 'Pull nicolaka/netshoot:v0.13 before deployment.'
echo 'Existing Docker network subnets (check overlap with 172.29.90.0/24 and 172.29.91.0/24):'
for id in $(docker network ls -q); do docker network inspect "$id" --format '{{.Name}} {{range .IPAM.Config}}{{.Subnet}} {{end}}'; done
echo 'Check host routes and existing r1–r8, rr, h1, h2, s1, vr1, vr2, core-sw names:'
ip route; docker ps -a --format '{{.Names}}'
