#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
set_method "${1:?direct|overlay|encrypted}"
require_linux
out="results/security-${METHOD}-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$out"
dc a exec -T processor nmap --unprivileged -sT -Pn -p 8080,5201 "$B_IP" | tee "$out/scan.txt"
dc a exec -T processor curl -fsS http://localhost:8000/summary | tee "$out/app-check.json"
echo
echo "Saved $out. A successful internal app check is required to interpret the after-scan."
