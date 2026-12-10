#!/bin/bash
# Read-only status of this Mac mini for the Chromebook's job monitor. Installed at ~/chromebook-access/status.sh;
# the Chromebook's monitor key may run only this (authorized_keys: restrict,command=...).
export PATH=/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin
echo "host: $(scutil --get ComputerName 2>/dev/null)   $(date '+%a %d %b %H:%M')"
echo "load:$(uptime | sed 's/.*load averages*://')"
echo "memory free: $(memory_pressure -Q 2>/dev/null | awk -F': ' '/free percentage/{print $2}')"
echo "disk free: $(df -h /System/Volumes/Data | awk 'NR==2{print $4" of "$2}')"
echo
echo "jobs (python under ~/worker or ~/claude_test):"
ps -Ao pid=,etime=,%cpu=,rss=,command= | awk '/[p]ython/ && /(worker|claude_test)/ {
  rss=int($4/1024); cmd=""; for(i=5;i<=NF;i++) cmd=cmd" "$i; sub(/.*\/(worker|claude_test)\//,"",cmd);
  printf "  JOB %-6s up %-11s cpu %5s%%  %5d MB  %s\n", $1, $2, $3, rss, substr(cmd,1,70) }'
echo
echo "newest logs:"
ls -t ~/worker/*/runs/*.log 2>/dev/null | head -3 | while read -r f; do
  echo "  ${f#$HOME/worker/}  ($(date -r "$f" '+%a %H:%M'))"
  tail -n 2 "$f" | cut -c1-100 | sed 's/^/     /'
done
echo
for p in 5555:robotd 8785:dashboard; do
  lsof -nP -iTCP:${p%%:*} -sTCP:LISTEN >/dev/null 2>&1 && echo "robot ${p##*:}: running" || echo "robot ${p##*:}: off"
done
