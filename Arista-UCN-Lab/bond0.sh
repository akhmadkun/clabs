#!/usr/bin/env bash
set -euo pipefail
die(){ echo "$*" >&2; exit 2; }
case ${1:-} in
-h|--help) cat <<'EOF'
bash bond0.sh [ALL|H1,H2,H3,EXT1,H4,H5] [status|reset|delete|single|backup|lacp|auto] [VID[,VID...]] [--tagged] [--add|--replace] [--detail] [--apply]
Default: ALL status. Changes require --apply. Runtime only; interrupts traffic.
auto = H1 lacp, others single. Only H1,H3 have two ports.
VID 1-4094 default 110. IP 10.(VID%256).(VID/256).11-16/24.
Without --tagged VID selects subnet only. No gateway. Tagged defaults to ADD on compatible active parent, or initializes clean single.
Use --replace to rebuild data ports/bond and discard ALL previous data VLANs.
Untagged replaces data config; requires --replace if tagged interfaces exist.
delete VID[,VID...] removes named data VLANs only. reset clears data ports.
No switch changes. --detail includes management, routes and bond details.
Lab06:   ./bond0.sh H2,EXT1 single 110 --tagged --replace --apply
          ./bond0.sh H4,H5 single 120 --apply
H4 and H5 have eth1 only. ALL auto applies one common subnet to all six.
          ./bond0.sh H2 delete 110 --apply
EOF
exit;; esac
sel=${1:-ALL}; sel=${sel^^}; mode=${2:-status}
shift $(( $#>=2 ? 2 : $# ))
[[ $sel != ALL ]] || sel=H1,H2,H3,EXT1,H4,H5
[[ $sel =~ ^(H[1-5]|EXT1)(,(H[1-5]|EXT1))*$ ]] || die "Invalid host(s)"
IFS=, read -ra hosts <<< "$sel"
action=default; detail=no; vid=110; tag=no; apply=no; given=no
for opt in "$@"; do
 case $opt in
 --detail) detail=yes;;
 --add|--replace) [[ $action == default ]] || die "Choose one action"; action=${opt#--};;
 --apply) apply=yes;;
 --tagged) tag=yes;;
 *) [[ $given == no && $opt =~ ^[1-9][0-9]{0,3}(,[1-9][0-9]{0,3})*$ ]] || die "Expected comma-separated VIDs 1-4094"; vid=$opt; given=yes;;
 esac
done
IFS=, read -ra ids <<< "$vid"
declare -A unique=()
for id in "${ids[@]}"; do ((id<=4094)) && [[ ! ${unique[$id]+x} ]] || die "Invalid or duplicate VID $id"; unique[$id]=1; done
case $mode in
 delete) [[ $given$tag$action == yesnodefault ]] || die "delete requires VLAN IDs only";;
 status|reset) [[ $action == default ]] || die "Unexpected action"; [[ $given$tag == nono ]] || die "No VLAN for $mode";;
 single|auto|backup|lacp)
 if [[ $tag == no ]]; then [[ $action != add && $vid != *,* ]] || die "Use --tagged"; elif [[ $action == default ]]; then action=add; fi;;
 *) die "Invalid mode; see --help";;
esac
declare -A seen=()
for h in "${hosts[@]}"; do
 [[ ! ${seen[$h]+x} ]] || die "Duplicate $h"; seen[$h]=1
 case $h:$mode in H[245]:lacp|H[245]:backup|EXT1:lacp|EXT1:backup) die "$h only has eth1; use single or auto";; esac
done
run(){
 local h=$1 m=$mode ports=eth1 last
 case $h in H1) last=11; ports="eth1 eth2";; H2) last=12;; H3) last=13; ports="eth1 eth2";; EXT1) last=14;; H4) last=15;; H5) last=16;; esac
 if [[ $m == auto ]]; then m=single; if [[ $h == H1 ]]; then m=lacp; fi; fi
 echo; echo
 echo "=== $h | $2 ==="
 docker exec -i "$h" sh -eu -s -- "$m" "$last" "$ports" "$vid" "$tag" "$2" "$action" "$detail" "$h" <<'HOST'
mode=$1
last=$2
ports=$3
vid=$4
tag=$5
phase=$6
action=$7; detail=$8; host=$9
ids=$(echo "$vid" | tr ',' ' ')
address(){ echo "10.$(($1%256)).$(($1/256)).$last/24"; }
bmode(){ awk '{print $1}' /sys/class/net/bond0/bonding/mode; }
fail() { echo "$*" >&2; exit 1; }
exists() { ip link show dev "$1" >/dev/null 2>&1; }
row(){
  ips=$(ip -o -4 addr show dev "$1" | awk '{print $4}' | paste -sd, -)
  printf '%-5s %-10s %-13s %-8s %-5s %-9s %s\n' "$host" "$kind" "$1" "$(cat /sys/class/net/"$1"/operstate)" "$2" "$3" "${ips:--}"
}
status() {
  printf '%-5s %-10s %-13s %-8s %-5s %-9s %s\n' HOST MODE INTERFACE STATE VLAN ENCAP IPv4
  for d in $ports bond0; do
    exists "$d" || continue
    kind=SINGLE
    if [ "$d" = bond0 ]; then
      case $(bmode) in 802.3ad) kind=LACP;; active-backup) kind=BACKUP;; *) kind=BOND;; esac
    elif [ -L /sys/class/net/$d/master ]; then continue; fi
    children=no
    for f in /proc/net/vlan/"$d".* /proc/net/vlan/"$d"; do
      [ -f "$f" ] || continue
      children=yes; name=${f##*/}; v=$(awk '/VID:/ {print $3;exit}' "$f")
      row "$name" "$v" 802.1Q
    done
    if [ "$children" = no ] || [ -n "$(ip -o -4 addr show dev "$d")" ]; then row "$d" - UNTAGGED; fi
  done
  [ "$detail" = yes ] || return 0
  ip -br link
  ip -br address show
  ip -4 route show
  ip -6 route show
  ip -d -o link show type vlan
  if [ -r /proc/net/bonding/bond0 ]; then cat /proc/net/bonding/bond0; fi
}
if [ "$phase" = CURRENT ]; then
 status
 case $mode in status) exit 0;; reset) echo "Plan: reset";; *) echo "Plan: $mode VID=$vid tagged=$tag action=$action";; esac
fi
for dev in eth0 $ports; do exists "$dev" || fail "Missing $dev"; done
if exists bond0; then
  [ -r /sys/class/net/bond0/bonding/slaves ] || fail "Unexpected bond0 type"
  for slave in $(cat /sys/class/net/bond0/bonding/slaves); do
    case $slave in eth1|eth2) ;; *) fail "Unexpected bond member $slave" ;; esac
  done
  [ ! -L /sys/class/net/bond0/master ] || fail "bond0 has a master"
fi
for dev in $ports; do
  if [ -L "/sys/class/net/$dev/master" ]; then
    [ "$(basename "$(readlink "/sys/class/net/$dev/master")")" = bond0 ] || fail "$dev has another master"
  fi
done
vlans=""
for parent in $ports bond0; do
 for path in /sys/class/net/"$parent".*; do
  [ -e "$path" ] || continue
  dev=${path##*/}
  case ${dev#*.} in *[!0-9]*|'') continue;; esac
  [ -r "/proc/net/vlan/$dev" ] && grep -Eq "Device: +$parent$" "/proc/net/vlan/$dev" || fail "Unexpected device $dev"
  [ "$(awk '/VID:/ {print $3;exit}' "/proc/net/vlan/$dev")" = "${dev#*.}" ] || fail "VID mismatch $dev"
  vlans="$vlans $dev"
 done
done
if [ "$mode" = delete ]; then
 for dev in $vlans; do
  case " $ids " in *" ${dev#*.} "*) echo "Delete $dev"; if [ "$phase" = APPLY ]; then ip link delete dev "$dev"; fi;; esac
 done
 if [ "$phase" = APPLY ]; then status; fi
 exit 0
fi
if [ "$mode" != reset ] && [ "$tag" = no ] && [ -n "$vlans" ] && [ "$action" != replace ]; then fail "Tagged VLANs exist; use --replace to discard them"; fi
addtags(){
 for n in $ids; do
  sub=$target.$n; addr=$(address "$n")
  if exists "$sub"; then
   ip -o -4 addr show dev "$sub" | awk '{print $4}' | grep -Fxq "$addr" || fail "$sub exists with different addressing"
   continue
  fi
  ip link add link "$target" name "$sub" type vlan id "$n"
  ip link set dev "$sub" up
  ip addr add "$addr" dev "$sub"
 done
}
if [ "$action" = add ]; then
 target=eth1
 if [ "$mode" = single ]; then
  if exists bond0; then fail "Existing bond; use --replace for mode change"; fi
 else
  target=bond0
  if ! exists bond0; then
   [ -z "$vlans" ] || fail "Use --replace to migrate existing VLANs"
   for p in $ports; do [ -z "$(ip -o -4 addr show dev "$p")" ] || fail "Use --replace to migrate $p"; done
   action=initialize
  else
   case "$mode:$(bmode)" in lacp:802.3ad|backup:active-backup) :;; *) fail "Mode mismatch; use --replace";; esac
  fi
 fi
 if [ "$action" = add ]; then
  for n in $ids; do
   if exists "$target.$n"; then ip -o -4 addr show dev "$target.$n" | awk '{print $4}' | grep -Fxq "$(address "$n")" || fail "Address mismatch $target.$n"; fi
   if ip -o -4 addr show dev "$target" | awk '{print $4}' | grep -Fxq "$(address "$n")"; then fail "Same IP on untagged parent; use --replace"; fi
  done
  if [ "$phase" = APPLY ]; then ip link set dev "$target" up; addtags; status; fi
  exit 0
 fi
fi
if [ "$phase" = CURRENT ]; then echo "Rebuild data interfaces; remove:$vlans"; exit 0; fi
# Check kernel bonding support before disturbing a single-homed host.
case $mode in
  lacp|backup)
    if ! exists bond0; then
      ip link add bond0 type bond || fail "Check NET_ADMIN and run sudo modprobe bonding on the Docker host."
    fi ;;
esac
for dev in $vlans; do ip link delete dev "$dev"; done
if exists bond0; then
  ip link set dev bond0 down
  ip link delete dev bond0
fi
for dev in $ports; do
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
if [ "$tag" = yes ]; then addtags; else ip address add "$(address "$vid")" dev "$target"; fi
status
if [ "$mode" = lacp ]; then
  echo "Allow LACP to converge, then run status. Check Active Aggregator Info for two ports and a nonzero Partner Mac Address."
fi
HOST

}
rc=0
for h in "${hosts[@]}"; do run "$h" CURRENT || rc=1; done
if ((rc)); then die "Status/preflight failed; no changes made"; fi
if [[ $mode == status ]]; then exit 0; fi
if [[ $apply != yes ]]; then echo "DRY RUN: add --apply to change data interfaces"; exit 0; fi
for h in "${hosts[@]}"; do run "$h" APPLY || die "Failed on $h; partial changes possible"; done
