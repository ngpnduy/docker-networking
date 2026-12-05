#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
set_method "${1:-direct}"
require_linux
mkdir -p results
dc a exec -T processor python bench.py http://localhost:8000/summary \
  --duration "${2:-360}" --interval 0.2 --warmup 0 | tee "results/monitor-load-$(date -u +%Y%m%dT%H%M%SZ).csv"
