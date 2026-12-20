# Performance Report — ZyExtend (`v1.6.0`)

All figures below were measured directly on the physical Zyxel PMG5617-R20B:

- **Persistent Storage Footprint (`/var/app` total used in `v1.6.0`)**: `448 KiB` (`1%` of `59,748 KiB` UBI volume; `< 0.5 MiB`, budget `< 5 MiB`).
- **Idle RAM (`mini_httpd` `VmRSS`)**: `2,584–2,768 kB` (`2,704 kB` measured on `v1.6.0`; `VmSize: 7,152 kB`, budget `< 5 MiB`).
- **Idle CPU**: `0%` (CGI scripts execute on-demand only; watchdog checks every `60s`).
- **Router Memory Baseline**: `MemTotal: 134,804 kB`, `MemAvailable: ~69–71 MiB`.
- **KDF Benchmark (`OpenSSL 1.0.2n`)**: `50x openssl dgst -sha256` = `1s` (~20 ms/call; 25-round `hmac25` login ~0.5s).
- **Repeater Latency & Throughput (`wlan0-vxd` 5 GHz)**:
  - `ping -c 3 1.1.1.1`: `13.467 / 13.793 / 13.991 ms` (`0%` loss, measured on `v1.6.0` via 5 GHz `wlan0-vxd` uplink).
  - Downstream LAN client (`10,001,532` bytes in `4.50s`): **`17.79 Mbps`**, HTTPS TCP RTT `25.9 ms`.
- **Hardware NAT (`pf_rt_fc`)**: `/proc/fc/ctrl/shortcut_flow_count` = `32768`.
