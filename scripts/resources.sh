#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
role="${1:?a or b}"; tag="${2:?e.g. direct-r1-busy}"
[[ "$role" == a || "$role" == b ]] || exit 2
[[ "$tag" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
set_method direct
require_linux
out="results/resources-${role}-${tag}-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$out"
echo "Recording VM and container resources to $out; Ctrl+C ends recording."
vmstat -w 1 > "$out/vmstat.txt" & vm_pid=$!
trap 'kill "$vm_pid" 2>/dev/null || true' EXIT
trap 'exit 130' INT TERM
while true; do
  timestamp="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  ids="$(docker ps -q --filter "label=com.docker.compose.project=dn-$role")"
  if [[ -n "$ids" ]]; then
    # Docker-generated IDs contain no spaces except the intentional word separation.
    docker stats --no-stream --format '{{json .}}' $ids |
      python3 -c 'import json, sys
for line in sys.stdin:
    row = json.loads(line)
    print(json.dumps({"utc": sys.argv[1], **{k: row[k] for k in ("Name", "CPUPerc", "MemUsage")}}))' "$timestamp" >> "$out/docker-stats.jsonl"
  fi
  sleep 2
done
