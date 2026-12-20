# Performance Report — ZyExtend (`v1.6.0`)

All figures below were measured directly on the physical Zyxel PMG5617-R20B:

- **ZyExtend Storage Footprint (`/var/app/zyextend/`)**: ~40 KiB (`< 0.05 MiB`, budget `< 5 MiB`).
- **ZyExtend Idle RAM (`mini_httpd` `VmRSS`)**: `2,584–2,768 kB` (~2.6 MiB, budget `< 5 MiB`; `VmSize: 7,152 kB`).
- **ZyExtend Idle CPU**: `0%` (CGI scripts execute on-demand only).
- **Router Memory Baseline**: `MemTotal: 134,804 kB`, `MemAvailable: ~69–71 MiB`.
- **KDF Benchmark (`OpenSSL 1.0.2n`)**: `50x openssl dgst -sha256` = `1s` (~20 ms/call; 25-round `hmac25` login ~0.5s).
- **Repeater Throughput (Downstream LAN Client -> `wlan0-vxd` 5 GHz)**: `10,001,532` bytes in `4.50s` = **`17.79 Mbps`**, HTTPS TCP RTT `25.9 ms`, `ping 1.1.1.1` `17.9 ms` avg (`0%` loss).
- **Hardware NAT (`pf_rt_fc`)**: `/proc/fc/ctrl/shortcut_flow_count` = `32768`.
