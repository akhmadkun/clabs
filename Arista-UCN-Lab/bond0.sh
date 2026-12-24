#!/usr/bin/env bash
# Run on the Docker host. Changes are runtime-only and interrupt data traffic.
set -euo pipefail
usage() {
  cat <<'HELP'
bash bond0.sh H1|H3 lacp|backup|single [110|120]
bash bond0.sh H1|H3 status|reset

lacp    802.3ad, fast LACP, miimon 100. Requires one logical LACP partner.
backup  Active-backup, eth1 preferred. Both access ports must share one L2 domain.
single  Use only eth1, keep eth2 down (Lab04 H3).
reset   Remove lab addressing and bond, leave both data ports down.
status  Read-only interface and bond details.

110 (default) or 120 selects the untagged subnet, not a VLAN tag.
H1 uses 10.<VLAN>.0.11/24, H3 uses 10.<VLAN>.0.13/24. No gateway.
Reapplying clears lab VLAN devices, data IPs, routes and neighbor entries.
No switch configuration or eth0 changes.
HELP
}
case ${1:-} in
  H1) last=11 ;;
  H3) last=13 ;;
  -h|--help) usage; exit 0 ;;
  *) usage >&2; exit 2 ;;
esac
host=$1
mode=${2:-}
case $mode in
  status|reset) [[ $# == 2 ]] || { usage >&2; exit 2; } ;;
  lacp|backup|single) [[ $# -le 3 ]] || { usage >&2; exit 2; } ;;
  *) usage >&2; exit 2 ;;
esac
vlan=${3-110}
case $vlan in 110|120) ;; *) usage >&2; exit 2 ;; esac
echo "$host / $mode"
docker exec -i "$host" sh -eu -s -- "$mode" "10.$vlan.0.$last/24" <<'HOST'
mode=$1
cidr=$2
fail() { echo "$*" >&2; exit 1; }
exists() { ip link show dev "$1" >/dev/null 2>&1; }
status() {
  ip -br address show
  if [ -r /proc/net/bonding/bond0 ]; then cat /proc/net/bonding/bond0; fi
}
if [ "$mode" = status ]; then status; exit 0; fi
for dev in eth0 eth1 eth2; do exists "$dev" || fail "Missing $dev"; done
if exists bond0; then
  [ -r /sys/class/net/bond0/bonding/slaves ] || fail "Unexpected bond0 type"
  for slave in $(cat /sys/class/net/bond0/bonding/slaves); do
    case $slave in eth1|eth2) ;; *) fail "Unexpected bond member $slave" ;; esac
  done
  [ ! -L /sys/class/net/bond0/master ] || fail "bond0 has a master"
fi
for dev in eth1 eth2; do
  if [ -L "/sys/class/net/$dev/master" ]; then
    [ "$(basename "$(readlink "/sys/class/net/$dev/master")")" = bond0 ] || fail "$dev has another master"
  fi
done
# Only remove named lab VLAN interfaces after confirming their parent.
for parent in eth1 eth2 bond0; do
  for vid in 110 120; do
    dev=$parent.$vid
    if exists "$dev"; then
      [ -r "/proc/net/vlan/$dev" ] && grep -Eq "Device: +$parent$" "/proc/net/vlan/$dev" || fail "Unexpected device $dev"
    fi
  done
done
# Check kernel bonding support before disturbing a single-homed host.
case $mode in
  lacp|backup)
    if ! exists bond0; then
      ip link add bond0 type bond || fail "Check NET_ADMIN and run sudo modprobe bonding on the Docker host."
    fi ;;
esac
for parent in eth1 eth2 bond0; do
  for vid in 110 120; do
    if exists "$parent.$vid"; then ip link delete dev "$parent.$vid"; fi
  done
done
if exists bond0; then
  ip link set dev bond0 down
  ip link delete dev bond0
fi
for dev in eth1 eth2; do
  ip link set dev "$dev" down
  ip address flush dev "$dev"
  ip -4 route flush dev "$dev"
  ip -6 route flush dev "$dev"
  ip neigh flush dev "$dev"
  ip link set dev "$dev" mtu 1500
done
case $mode in
  reset) status; exit 0 ;;
  single) target=eth1 ;;
  lacp|backup)
    target=bond0
    if [ "$mode" = lacp ]; then
      ip link add bond0 type bond mode 802.3ad miimon 100 lacp_rate fast
    else
      ip link add bond0 type bond mode active-backup miimon 100
    fi
    ip link set dev bond0 mtu 1500
    ip link set dev eth1 master bond0
    ip link set dev eth2 master bond0
    if [ "$mode" = backup ]; then ip link set dev bond0 type bond primary eth1; fi
    ip link set dev eth1 up
    ip link set dev eth2 up ;;
esac
ip link set dev "$target" up
ip address add "$cidr" dev "$target"
ip -br address show
if [ "$mode" = lacp ]; then
  echo "Allow LACP to converge, then run status. Check Active Aggregator Info for two ports and a nonzero Partner Mac Address."
fi
HOST
