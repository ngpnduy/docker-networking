#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
action="${1:-help}"
set_method "${2:-${METHOD:-direct}}"
require_linux
anchor() {
  [[ "$METHOD" != direct ]] || return 0
  # Keep a local attachment on the worker so Compose can discover the Swarm network.
  local name="dn-anchor-${METHOD}"
  if ! docker container inspect "$name" >/dev/null 2>&1; then
    docker run -d --name "$name" --network "$LAB_NETWORK" --read-only \
      --cap-drop ALL --security-opt no-new-privileges:true \
      docker-networking-lab:local sleep infinity >/dev/null
  else
    docker start "$name" >/dev/null
  fi
}
case "$action" in
  a-up|b-up)
    role="${action:0:1}"
    service=processor; [[ "$role" == b ]] && service=data
    # Build without external-network validation; the same image is built on both VMs.
    docker compose --env-file "$ROOT/.env" -f "compose/$service.yml" build "$service"
    anchor
    dc "$role" --profile bench up -d --wait --wait-timeout 90 --remove-orphans
    dc "$role" ps
    ;;
  monitor-up) dc a --profile monitor up -d prometheus grafana ;;
  monitor-stop) dc a --profile monitor stop prometheus grafana ;;
  check) dc a exec -T processor curl -fsS --retry 4 --retry-all-errors --max-time 5 http://localhost:8000/summary; echo ;;
  delay-on) dc b exec -T data sh -c 'echo 500 > /tmp/delay-ms' ;;
  delay-off) dc b exec -T data rm -f /tmp/delay-ms ;;
  a-down|b-down)
    dc "${action:0:1}" --profile bench --profile monitor down
    for name in dn-anchor-overlay dn-anchor-encrypted; do
      if docker container inspect "$name" >/dev/null 2>&1; then docker rm -f "$name"; fi
    done
    ;;
  *) echo 'Usage: bash scripts/lab.sh {a-up|b-up|monitor-up|monitor-stop|check|delay-on|delay-off|a-down|b-down} {direct|overlay|encrypted}'; exit 2 ;;
esac
