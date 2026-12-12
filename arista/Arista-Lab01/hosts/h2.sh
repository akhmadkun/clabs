#!/bin/sh
set -eu
case "${1:-}" in
  l2) old=10.120.0.12/24; addr=10.110.0.12/24 ;;
  l3) old=10.110.0.12/24; addr=10.120.0.12/24 ;;
  *) echo "usage: sh -s -- l2|l3" >&2; exit 2 ;;
esac
ip link set eth1 up
ip addr del "$old" dev eth1 2>/dev/null || true
ip addr replace "$addr" dev eth1
if [ "$1" = l3 ]; then
  ip route replace 10.110.0.0/24 via 10.120.0.1 dev eth1
fi
