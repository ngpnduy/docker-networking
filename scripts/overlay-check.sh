#!/usr/bin/env bash
# Verify an overlay mode before measuring it and save the evidence.
#   VM B:  bash scripts/overlay-check.sh b overlay|encrypted
#   VM A:  bash scripts/overlay-check.sh a overlay|encrypted [--capture]
# --capture (A only, needs passwordless sudo or a cached sudo session) counts VXLAN
# and ESP packets on A's NIC while sending 20 /summary requests. No pcap is kept.
set -euo pipefail
source "$(dirname "$0")/common.sh"
role="${1:?a or b}"; mode="${2:?overlay or encrypted}"; capture="${3:-}"
[[ "$role" == a || "$role" == b ]] || { echo 'Role must be a or b.' >&2; exit 2; }
[[ "$mode" == overlay || "$mode" == encrypted ]] || { echo 'Mode must be overlay or encrypted.' >&2; exit 2; }
set_method "$mode"
require_linux
out="results/check-${role}-${mode}-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$out"
log="$out/check.txt"
fails=0
say() { printf '%s\n' "$*" | tee -a "$log"; }
ok() { say "PASS  $*"; }
bad() { say "FAIL  $*"; fails=$((fails + 1)); }
section() { say ""; say "== $* =="; }

say "Overlay check: role=$role mode=$mode network=$LAB_NETWORK utc=$(date -u +%FT%TZ) host=$(hostname)"

section "Swarm membership"
state="$(docker info --format '{{.Swarm.LocalNodeState}}')"
manager="$(docker info --format '{{.Swarm.ControlAvailable}}')"
say "LocalNodeState=$state ControlAvailable=$manager NodeAddr=$(docker info --format '{{.Swarm.NodeAddr}}')"
[[ "$state" == active ]] && ok "node is in a Swarm" || bad "node is not in an active Swarm"
if [[ "$role" == a ]]; then
  [[ "$manager" == true ]] && ok "A is a manager" || bad "A should be the manager"
  docker node ls --format '{{.Hostname}} {{.Status}} {{.Availability}} {{.ManagerStatus}}' | tee -a "$log"
  ready="$(docker node ls --format '{{.Status}}' | grep -c '^Ready$' || true)"
  [[ "$ready" -ge 2 ]] && ok "$ready nodes Ready" || bad "expected 2 Ready nodes, found $ready"
fi

section "Network $LAB_NETWORK"
if info="$(docker network inspect "$LAB_NETWORK" --format '{{.Driver}}|{{.Scope}}|{{.Attachable}}|{{json .Options}}|{{json .IPAM.Config}}' 2>/dev/null)"; then
  say "$info"
  IFS='|' read -r driver scope attachable options _ipam <<<"$info"
  [[ "$driver" == overlay && "$scope" == swarm ]] && ok "overlay driver, swarm scope" || bad "driver/scope is $driver/$scope"
  [[ "$attachable" == true ]] && ok "attachable" || bad "network is not attachable"
  if [[ "$mode" == encrypted ]]; then
    [[ "$options" == *'"encrypted"'* ]] && ok "encrypted option present" || bad "encrypted option missing"
  else
    [[ "$options" != *'"encrypted"'* ]] && ok "plain overlay (no encrypted option)" || bad "dn-overlay unexpectedly has the encrypted option"
  fi
else
  bad "network $LAB_NETWORK not visible on this node (worker sees it only while a local container is attached)"
fi

if [[ "$role" == b ]]; then
  section "Containers on B"
  docker ps --filter label=com.docker.compose.project=dn-b --format '{{.Names}} | {{.Status}} | ports: {{.Ports}} | nets: {{.Networks}}' | tee -a "$log"
  for svc in data iperf; do
    id="$(dc b ps -q "$svc" 2>/dev/null || true)"
    [[ -n "$id" ]] || { bad "$svc container not running"; continue; }
    nets="$(docker inspect "$id" --format '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}')"
    [[ " $nets " == *" $LAB_NETWORK "* ]] && ok "$svc attached to $LAB_NETWORK" || bad "$svc networks: $nets"
    ports="$(docker port "$id" 2>/dev/null || true)"
    [[ -z "$ports" ]] && ok "$svc publishes no host ports" || bad "$svc still publishes: $(tr '\n' ' ' <<<"$ports")"
  done
  say ""; say "Result: $fails failure(s). Evidence: $log"
  exit $(( fails > 0 ))
fi

section "Processor on A"
actual="$(dc a exec -T processor printenv METHOD 2>/dev/null || true)"
url="$(dc a exec -T processor printenv DATA_URL 2>/dev/null || true)"
say "METHOD=$actual DATA_URL=$url"
[[ "$actual" == "$mode" ]] && ok "processor runs $mode" || bad "processor runs '${actual:-nothing}', redeploy A with: bash scripts/lab.sh a-up $mode"
[[ "$url" == http://data:8000 ]] && ok "DATA_URL uses overlay DNS name" || bad "DATA_URL should be http://data:8000"

section "Service discovery and MTU inside processor"
dns="$(dc a exec -T processor python -c '
import socket
for name in ("data", "iperf"):
    try:
        print(name, "->", socket.gethostbyname(name))
    except OSError as exc:
        print(name, "-> FAILED", exc)
' 2>&1 || true)"
say "$dns"
[[ -n "$dns" && "$dns" != *FAILED* ]] && ok "data and iperf resolve through Docker DNS" || bad "overlay DNS lookup failed"
dc a exec -T processor sh -c 'for i in /sys/class/net/*; do n=${i##*/}; [ "$n" = lo ] || echo "$n mtu=$(cat "$i/mtu")"; done' | tee -a "$log"
say "Note: Docker overlay interfaces normally use MTU 1450 (50-byte VXLAN header on a 1500 underlay)."

section "Application path A -> B"
if body="$(dc a exec -T processor curl -fsS --max-time 5 http://localhost:8000/summary)"; then
  say "$body"
  [[ "$body" == *'"count": 256'* || "$body" == *'"count":256'* ]] && ok "/summary returned count=256 via B" || bad "unexpected /summary body"
else
  bad "/summary failed; see docs/troubleshooting.md (UDP 4789, TCP/UDP 7946, ESP for encrypted, MTU)"
fi
if dc a exec -T processor iperf3 -c iperf -t 2 -J >"$out/iperf-smoke.json" 2>&1; then
  ok "iperf server reachable as 'iperf' (2 s smoke test, not a measurement)"
else
  bad "iperf3 -c iperf failed (server busy or overlay broken); see $out/iperf-smoke.json"
fi

if [[ "$capture" == --capture ]]; then
  section "On-the-wire encapsulation (A NIC, 20 /summary requests)"
  nic="$(ip -o route get "${B_IP:?Set B_IP}" | awk '{for (i=1;i<=NF;i++) if ($i=="dev") print $(i+1)}')"
  if ! sudo -n true 2>/dev/null; then
    say "SKIP  sudo needs a password; run 'sudo -v' first, then repeat with --capture."
  else
    say "Interface toward B: $nic"
    sudo -n timeout 15 tcpdump -nni "$nic" -c 400 "host $B_IP and (udp port 4789 or ip proto 50)" >"$out/capture.txt" 2>"$out/capture.err" &
    cap=$!
    sleep 1
    for _ in $(seq 20); do dc a exec -T processor curl -fsS -o /dev/null http://localhost:8000/summary || true; done
    wait "$cap" || true
    vxlan="$(grep -c 'VXLAN\|\.4789' "$out/capture.txt" || true)"
    esp="$(grep -c 'ESP' "$out/capture.txt" || true)"
    say "Packets seen: VXLAN/UDP4789=$vxlan ESP=$esp (tcpdump text summary in $out/capture.txt)"
    if [[ "$mode" == overlay ]]; then
      [[ "$vxlan" -gt 0 && "$esp" -eq 0 ]] && ok "plain overlay carried as cleartext VXLAN" || bad "expected VXLAN packets and no ESP"
    else
      [[ "$esp" -gt 0 && "$vxlan" -eq 0 ]] && ok "encrypted overlay carried inside ESP; no cleartext VXLAN" || bad "expected ESP packets and no cleartext VXLAN"
    fi
    sas="$(sudo -n ip xfrm state 2>/dev/null | grep -c '^src' || true)"
    say "IPsec security associations on A (ip xfrm state): ${sas:-0}"
  fi
fi

say ""
say "Result: $fails failure(s). Evidence: $log"
say "Do not measure this mode until the result is 0 failures on both VMs."
exit $(( fails > 0 ))
