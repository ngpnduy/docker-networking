#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [[ ! -f .env ]]; then
  echo 'Missing .env: cp .env.example .env, then set the two VM IPs.' >&2
  exit 1
fi
set -a
# This file is your own trusted shell-compatible key=value configuration.
source .env
set +a
set_method() {
  export METHOD="${1:-${METHOD:-direct}}"
  case "$METHOD" in
    direct) export DATA_URL="http://${B_IP:?Set B_IP}:8080"; TARGET="$B_IP" ;;
    overlay|encrypted)
      export LAB_NETWORK="dn-${METHOD}" DATA_URL="http://data:8000"
      TARGET=iperf ;;
    *) echo 'Method must be direct, overlay, or encrypted.' >&2; exit 1 ;;
  esac
}
dc() {
  local role="$1"; shift
  local service=processor
  [[ "$role" == b ]] && service=data
  local args=(--env-file "$ROOT/.env" -f "compose/$service.yml")
  if [[ "$METHOD" != direct ]]; then args+=(-f "compose/$service.overlay.yml"); fi
  docker compose "${args[@]}" "$@"
}
require_linux() {
  [[ "$(uname -s)" == Linux ]] || { echo 'Run this command on a Linux Docker host.' >&2; exit 1; }
  docker info >/dev/null
}
