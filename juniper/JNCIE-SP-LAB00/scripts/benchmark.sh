#!/usr/bin/env bash
set -euo pipefail
profile="${1:-jncie-compact}"
case "$profile" in jncie-compact|jncie-ssb-benchmark) ;; *) echo "Unknown profile" >&2; exit 2;; esac
mkdir -p evidence
file="evidence/${profile}-$(date +%Y%m%d-%H%M%S).txt"
{
 date -Is; uptime; free -h; lscpu | grep -E '^CPU\(s\)|Model name|Thread|Core|Virtualization' || true
 docker ps --filter "label=containerlab=$profile" --format '{{.Names}} {{.Status}}'
 mapfile -t ids < <(docker ps -q --filter "label=containerlab=$profile")
 if ((${#ids[@]})); then docker stats --no-stream "${ids[@]}"; else echo 'No running lab containers matched label.'; fi
 vmstat 1 6
} | tee "$file"
