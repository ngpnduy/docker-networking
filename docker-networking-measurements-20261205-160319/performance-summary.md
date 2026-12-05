# Measured performance

Mean ± sample SD across runs; p95 column aggregates per-run p95.

| Mode (runs) | HTTP p50 ms | HTTP p95 ms | TCP forward Mbps | TCP reverse Mbps | UDP10 loss % | UDP50 loss % | Stability success % |
|---|---|---|---|---|---|---|---|
| direct (1) | 1.393 (n=1) | 1.646 (n=1) | 3700.709 (n=1) | 3689.860 (n=1) | 0.000 (n=1) | 0.000 (n=1) | 100.000 (n=1) |
| overlay (1) | 1.693 (n=1) | 2.226 (n=1) | 3549.393 (n=1) | 3486.276 (n=1) | 0.000 (n=1) | 0.000 (n=1) | 100.000 (n=1) |
| encrypted (1) | 1.715 (n=1) | 2.088 (n=1) | 2582.742 (n=1) | 2521.420 (n=1) | 0.000 (n=1) | 0.035 (n=1) | 100.000 (n=1) |

## Run provenance and stability

- direct-r1-20261205T084412Z: attempts=120, failures=0, longest failure streak=0 requests.
- encrypted-r1-20261205T085901Z: attempts=120, failures=0, longest failure streak=0 requests.
- overlay-r1-20261205T085215Z: attempts=120, failures=0, longest failure streak=0 requests.

## Resource windows

Within-window mean ± sample SD; VM CPU and container CPU use different denominators. Compare idle and busy windows with matching tags.

| Window | Metric | Mean ± SD |
|---|---|---|
| resources-a-direct-r1-busy-20261205T084354Z | VM CPU us+sy (%) | 2.561 ± 3.388 |
| resources-a-direct-r1-busy-20261205T084354Z | dn-a-processor-1 CPU (%) | 5.344 ± 10.350 |
| resources-a-direct-r1-busy-20261205T084354Z | dn-a-processor-1 memory (MiB) | 23.252 ± 6.204 |
| resources-a-direct-r1-busy-20261205T084354Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-a-direct-r1-busy-20261205T084354Z | dn-anchor-encrypted memory (MiB) | 0.410 ± 0.000 |
| resources-a-direct-r1-busy-20261205T084354Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-a-direct-r1-busy-20261205T084354Z | dn-anchor-overlay memory (MiB) | 0.414 ± 0.000 |
| resources-a-direct-r1-idle-20261205T084239Z | VM CPU us+sy (%) | 1.418 ± 1.075 |
| resources-a-direct-r1-idle-20261205T084239Z | dn-a-processor-1 CPU (%) | 0.234 ± 0.844 |
| resources-a-direct-r1-idle-20261205T084239Z | dn-a-processor-1 memory (MiB) | 16.055 ± 0.269 |
| resources-a-direct-r1-idle-20261205T084239Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-a-direct-r1-idle-20261205T084239Z | dn-anchor-encrypted memory (MiB) | 0.410 ± 0.000 |
| resources-a-direct-r1-idle-20261205T084239Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-a-direct-r1-idle-20261205T084239Z | dn-anchor-overlay memory (MiB) | 0.414 ± 0.000 |
| resources-a-encrypted-r1-busy-20261205T085850Z | VM CPU us+sy (%) | 5.746 ± 9.246 |
| resources-a-encrypted-r1-busy-20261205T085850Z | dn-a-processor-1 CPU (%) | 3.558 ± 5.846 |
| resources-a-encrypted-r1-busy-20261205T085850Z | dn-a-processor-1 memory (MiB) | 23.737 ± 6.120 |
| resources-a-encrypted-r1-busy-20261205T085850Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-a-encrypted-r1-busy-20261205T085850Z | dn-anchor-encrypted memory (MiB) | 0.410 ± 0.000 |
| resources-a-encrypted-r1-busy-20261205T085850Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-a-encrypted-r1-busy-20261205T085850Z | dn-anchor-overlay memory (MiB) | 0.414 ± 0.000 |
| resources-a-encrypted-r1-idle-20261205T085801Z | VM CPU us+sy (%) | 1.550 ± 1.154 |
| resources-a-encrypted-r1-idle-20261205T085801Z | dn-a-processor-1 CPU (%) | 0.026 ± 0.007 |
| resources-a-encrypted-r1-idle-20261205T085801Z | dn-a-processor-1 memory (MiB) | 16.224 ± 0.160 |
| resources-a-encrypted-r1-idle-20261205T085801Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-a-encrypted-r1-idle-20261205T085801Z | dn-anchor-encrypted memory (MiB) | 0.410 ± 0.000 |
| resources-a-encrypted-r1-idle-20261205T085801Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-a-encrypted-r1-idle-20261205T085801Z | dn-anchor-overlay memory (MiB) | 0.414 ± 0.000 |
| resources-a-overlay-r1-busy-20261205T085157Z | VM CPU us+sy (%) | 2.611 ± 3.512 |
| resources-a-overlay-r1-busy-20261205T085157Z | dn-a-processor-1 CPU (%) | 5.068 ± 9.444 |
| resources-a-overlay-r1-busy-20261205T085157Z | dn-a-processor-1 memory (MiB) | 23.600 ± 6.234 |
| resources-a-overlay-r1-busy-20261205T085157Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-a-overlay-r1-busy-20261205T085157Z | dn-anchor-encrypted memory (MiB) | 0.410 ± 0.000 |
| resources-a-overlay-r1-busy-20261205T085157Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-a-overlay-r1-busy-20261205T085157Z | dn-anchor-overlay memory (MiB) | 0.414 ± 0.000 |
| resources-a-overlay-r1-idle-20261205T085050Z | VM CPU us+sy (%) | 1.218 ± 0.937 |
| resources-a-overlay-r1-idle-20261205T085050Z | dn-a-processor-1 CPU (%) | 0.033 ± 0.009 |
| resources-a-overlay-r1-idle-20261205T085050Z | dn-a-processor-1 memory (MiB) | 15.969 ± 0.232 |
| resources-a-overlay-r1-idle-20261205T085050Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-a-overlay-r1-idle-20261205T085050Z | dn-anchor-encrypted memory (MiB) | 0.410 ± 0.000 |
| resources-a-overlay-r1-idle-20261205T085050Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-a-overlay-r1-idle-20261205T085050Z | dn-anchor-overlay memory (MiB) | 0.414 ± 0.000 |
| resources-b-direct-r1-busy-20261205T084402Z | VM CPU us+sy (%) | 2.513 ± 3.103 |
| resources-b-direct-r1-busy-20261205T084402Z | dn-b-data-1 CPU (%) | 0.677 ± 1.233 |
| resources-b-direct-r1-busy-20261205T084402Z | dn-b-data-1 memory (MiB) | 14.948 ± 0.181 |
| resources-b-direct-r1-busy-20261205T084402Z | dn-b-iperf-1 CPU (%) | 4.095 ± 9.697 |
| resources-b-direct-r1-busy-20261205T084402Z | dn-b-iperf-1 memory (MiB) | 1.391 ± 1.075 |
| resources-b-direct-r1-busy-20261205T084402Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-b-direct-r1-busy-20261205T084402Z | dn-anchor-encrypted memory (MiB) | 0.406 ± 0.000 |
| resources-b-direct-r1-busy-20261205T084402Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-b-direct-r1-busy-20261205T084402Z | dn-anchor-overlay memory (MiB) | 0.410 ± 0.000 |
| resources-b-direct-r1-idle-20261205T084254Z | VM CPU us+sy (%) | 1.286 ± 1.000 |
| resources-b-direct-r1-idle-20261205T084254Z | dn-b-data-1 CPU (%) | 0.445 ± 1.008 |
| resources-b-direct-r1-idle-20261205T084254Z | dn-b-data-1 memory (MiB) | 14.928 ± 0.213 |
| resources-b-direct-r1-idle-20261205T084254Z | dn-b-iperf-1 CPU (%) | 0.000 ± 0.000 |
| resources-b-direct-r1-idle-20261205T084254Z | dn-b-iperf-1 memory (MiB) | 0.797 ± 0.000 |
| resources-b-direct-r1-idle-20261205T084254Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-b-direct-r1-idle-20261205T084254Z | dn-anchor-encrypted memory (MiB) | 0.406 ± 0.000 |
| resources-b-direct-r1-idle-20261205T084254Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-b-direct-r1-idle-20261205T084254Z | dn-anchor-overlay memory (MiB) | 0.410 ± 0.000 |
| resources-b-encrypted-r1-busy-20261205T085855Z | VM CPU us+sy (%) | 5.623 ± 9.147 |
| resources-b-encrypted-r1-busy-20261205T085855Z | dn-b-iperf-1 CPU (%) | 2.611 ± 5.693 |
| resources-b-encrypted-r1-busy-20261205T085855Z | dn-b-iperf-1 memory (MiB) | 1.363 ± 1.024 |
| resources-b-encrypted-r1-busy-20261205T085855Z | dn-b-data-1 CPU (%) | 0.506 ± 0.914 |
| resources-b-encrypted-r1-busy-20261205T085855Z | dn-b-data-1 memory (MiB) | 15.012 ± 0.199 |
| resources-b-encrypted-r1-busy-20261205T085855Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-b-encrypted-r1-busy-20261205T085855Z | dn-anchor-encrypted memory (MiB) | 0.406 ± 0.000 |
| resources-b-encrypted-r1-busy-20261205T085855Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-b-encrypted-r1-busy-20261205T085855Z | dn-anchor-overlay memory (MiB) | 0.410 ± 0.000 |
| resources-b-encrypted-r1-idle-20261205T085805Z | VM CPU us+sy (%) | 1.412 ± 1.131 |
| resources-b-encrypted-r1-idle-20261205T085805Z | dn-b-iperf-1 CPU (%) | 0.000 ± 0.000 |
| resources-b-encrypted-r1-idle-20261205T085805Z | dn-b-iperf-1 memory (MiB) | 0.801 ± 0.000 |
| resources-b-encrypted-r1-idle-20261205T085805Z | dn-b-data-1 CPU (%) | 0.426 ± 1.113 |
| resources-b-encrypted-r1-idle-20261205T085805Z | dn-b-data-1 memory (MiB) | 14.836 ± 0.107 |
| resources-b-encrypted-r1-idle-20261205T085805Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-b-encrypted-r1-idle-20261205T085805Z | dn-anchor-encrypted memory (MiB) | 0.406 ± 0.000 |
| resources-b-encrypted-r1-idle-20261205T085805Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-b-encrypted-r1-idle-20261205T085805Z | dn-anchor-overlay memory (MiB) | 0.410 ± 0.000 |
| resources-b-overlay-r1-busy-20261205T085207Z | VM CPU us+sy (%) | 2.399 ± 3.295 |
| resources-b-overlay-r1-busy-20261205T085207Z | dn-b-data-1 CPU (%) | 0.511 ± 0.978 |
| resources-b-overlay-r1-busy-20261205T085207Z | dn-b-data-1 memory (MiB) | 14.938 ± 0.184 |
| resources-b-overlay-r1-busy-20261205T085207Z | dn-b-iperf-1 CPU (%) | 4.481 ± 10.134 |
| resources-b-overlay-r1-busy-20261205T085207Z | dn-b-iperf-1 memory (MiB) | 1.398 ± 1.104 |
| resources-b-overlay-r1-busy-20261205T085207Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-b-overlay-r1-busy-20261205T085207Z | dn-anchor-encrypted memory (MiB) | 0.406 ± 0.000 |
| resources-b-overlay-r1-busy-20261205T085207Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-b-overlay-r1-busy-20261205T085207Z | dn-anchor-overlay memory (MiB) | 0.410 ± 0.000 |
| resources-b-overlay-r1-idle-20261205T085056Z | VM CPU us+sy (%) | 1.396 ± 1.044 |
| resources-b-overlay-r1-idle-20261205T085056Z | dn-b-data-1 CPU (%) | 0.270 ± 0.868 |
| resources-b-overlay-r1-idle-20261205T085056Z | dn-b-data-1 memory (MiB) | 15.078 ± 0.169 |
| resources-b-overlay-r1-idle-20261205T085056Z | dn-b-iperf-1 CPU (%) | 0.000 ± 0.000 |
| resources-b-overlay-r1-idle-20261205T085056Z | dn-b-iperf-1 memory (MiB) | 0.801 ± 0.000 |
| resources-b-overlay-r1-idle-20261205T085056Z | dn-anchor-encrypted CPU (%) | 0.000 ± 0.000 |
| resources-b-overlay-r1-idle-20261205T085056Z | dn-anchor-encrypted memory (MiB) | 0.406 ± 0.000 |
| resources-b-overlay-r1-idle-20261205T085056Z | dn-anchor-overlay CPU (%) | 0.000 ± 0.000 |
| resources-b-overlay-r1-idle-20261205T085056Z | dn-anchor-overlay memory (MiB) | 0.410 ± 0.000 |

N/A means missing measurement, not zero. Inspect raw results and trial counts before drawing conclusions.
