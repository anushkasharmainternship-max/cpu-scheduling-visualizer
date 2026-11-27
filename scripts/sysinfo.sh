#!/usr/bin/env bash
# Live Linux resource snapshot used by the simulator (menu option 6).
# Reads the real OS: CPU, memory, disk, top processes and load.
set -u
OUT="${1:-output/system_snapshot.txt}"
mkdir -p "$(dirname "$OUT")"

section() { printf '\n==== %s ====\n' "$1"; }

{
  echo "System snapshot taken $(date '+%Y-%m-%d %H:%M:%S')"
  section "Kernel / host"
  uname -srm 2>/dev/null || echo "uname not available"
  section "CPU"
  echo "Logical CPUs: $(nproc 2>/dev/null || echo unknown)"
  if [ -r /proc/loadavg ]; then
    read -r l1 l5 l15 _ < /proc/loadavg
    echo "Load average (1/5/15 min): $l1 $l5 $l15"
  fi
  section "Memory (MB)"
  free -m 2>/dev/null || echo "free not available"
  section "Disk usage"
  df -h / 2>/dev/null || echo "df not available"
  section "Top 5 processes by CPU"
  ps -eo pid,comm,%cpu,%mem,stat --sort=-%cpu 2>/dev/null | head -n 6 || echo "ps not available"
  section "Process states (count)"
  ps -eo stat= 2>/dev/null | cut -c1 | sort | uniq -c | awk '{
      s=$2; n=(s=="R")?"Running":(s=="S")?"Sleeping":(s=="D")?"Uninterruptible":(s=="Z")?"Zombie":(s=="T")?"Stopped":(s=="I")?"Idle":s;
      printf "%-16s %s\n", n, $1 }'
} > "$OUT"
cat "$OUT"
