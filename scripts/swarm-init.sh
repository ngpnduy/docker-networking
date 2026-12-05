#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
require_linux
state="$(docker info --format '{{.Swarm.LocalNodeState}}')"
if [[ "$state" == inactive ]]; then
  docker swarm init --advertise-addr "${A_IP:?Set A_IP}" --data-path-addr "$A_IP"
else
  [[ "$(docker info --format '{{.Swarm.ControlAvailable}}')" == true ]] || {
    echo 'This node already belongs to a Swarm as worker; review its identity first.' >&2; exit 1;
  }
  actual="$(docker node inspect self --format '{{.Status.Addr}}')"
  [[ "$actual" == "$A_IP" ]] || { echo 'Existing manager address differs from A_IP; stop and inspect.'; exit 1; }
fi
for method in overlay encrypted; do
  net="dn-$method"
  if docker network inspect "$net" >/dev/null 2>&1; then
    docker network inspect "$net" --format '{{.Driver}} {{.Attachable}} {{json .Options}}'
    echo "Existing $net retained; verify overlay / attachable / encryption settings."
  else
    args=(--driver overlay --attachable)
    [[ "$method" == encrypted ]] && args+=(--opt encrypted)
    docker network create "${args[@]}" "$net"
  fi
done
echo 'On VM B, run the following join command and append: --advertise-addr <B_IP> --data-path-addr <B_IP>'
docker swarm join-token worker
echo 'Join token is sensitive: do not include it in screenshots or the report.'
