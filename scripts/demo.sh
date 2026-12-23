#!/usr/bin/env bash
# Exercise both roles on an isolated local bridge without publishing host ports.
set -euo pipefail
network="dn-demo-$$"
image=docker-networking-lab:local
docker network create "$network" >/dev/null
data_id=
processor_id=
cleanup() {
  if [[ -n "$processor_id" ]]; then docker rm -f "$processor_id" >/dev/null || true; fi
  if [[ -n "$data_id" ]]; then docker rm -f "$data_id" >/dev/null || true; fi
  docker network rm "$network" >/dev/null
}
trap cleanup EXIT
options=(--network "$network" --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true)
data_id=$(docker run -d "${options[@]}" --network-alias data -e ROLE=data -e METHOD=bridge "$image")
processor_id=$(docker run -d "${options[@]}" -e ROLE=processor -e METHOD=bridge -e DATA_URL=http://data:8000 "$image")
docker exec "$processor_id" curl -fsS --retry 5 --retry-all-errors --max-time 5 http://localhost:8000/summary |
  docker exec -i "$processor_id" python -c '
import json, sys
result = json.load(sys.stdin)
assert result["count"] == 256 and result["mean_temperature"] == 24.390625, result
print(json.dumps(result, indent=2))
'
