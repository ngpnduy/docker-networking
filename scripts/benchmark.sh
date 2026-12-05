#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
set_method "${1:?direct|overlay|encrypted}"
repeat="${2:?run label, e.g. r1}"
[[ "$repeat" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
require_linux
actual="$(dc a exec -T processor printenv METHOD)"
[[ "$actual" == "$METHOD" ]] || { echo 'A is running another method. Deploy both VMs first.'; exit 1; }
out="results/${METHOD}-${repeat}-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$out"
printf '%s\n' "method=$METHOD" "repeat=$repeat" "target=$TARGET" "data_url=$DATA_URL" "utc=$(date -u +%FT%TZ)" > "$out/metadata.txt"
docker version > "$out/docker-version.txt"
dc a exec -T processor iperf3 --version > "$out/iperf-version.txt"
docker image inspect docker-networking-lab:local > "$out/image.json"
docker inspect "$(dc a ps -q processor)" > "$out/processor.json"
echo "Writing $out. Stop monitoring and do not run other tests concurrently."
dc a exec -T processor curl -fsS "$DATA_URL/readings" > "$out/response.json"
dc a exec -T processor python bench.py "$DATA_URL/readings" --count 100 > "$out/latency.csv"
dc a exec -T processor python bench.py http://localhost:8000/summary --count 100 > "$out/app-latency.csv"
for direction in forward reverse; do
  extra=(); [[ "$direction" == reverse ]] && extra=(-R)
  dc a exec -T processor iperf3 -c "$TARGET" -t 20 -O 2 -P 1 -J "${extra[@]}" > "$out/tcp-${direction}.json"
done
for rate in 10M 50M; do
  # 1200-byte UDP payload avoids ordinary VXLAN/IPsec fragmentation in a 1500 MTU underlay.
  dc a exec -T processor iperf3 -c "$TARGET" -u -b "$rate" -l 1200 -t 20 -J > "$out/udp-${rate}.json"
done
dc a exec -T processor python bench.py "$DATA_URL/readings" --duration 120 --interval 1 > "$out/stability.csv"
python3 scripts/summarize.py "$out" > "$out/summary.json"
cat "$out/summary.json"
