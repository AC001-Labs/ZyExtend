# Performance Report — ZyExtend (`v1.7.0`)

All figures below were measured directly on the physical Zyxel PMG5617-R20B:

- **Persistent Storage Footprint (`/var/app` total used in `v1.7.0`)**: `372 KiB` (`1%` of `59,748 KiB` UBI volume; `< 0.4 MiB`, budget `< 5 MiB`).
- **Idle RAM (`mini_httpd` `VmRSS`)**: `2,604–2,704 kB` (`2,632 kB` on `v1.7.0`; `VmSize: 7,152 kB`, budget `< 5 MiB`).
- **`udhcpc` Uplink Lease Daemon Memory**: `232–240 kB` VSZ (`0%` idle CPU).
- **Idle CPU**: `0%` (CGI scripts execute on-demand only; `zyextend_watchdog.sh` polls every `60s`).
- **Router Memory Baseline**: `MemTotal: 134,804 kB`, `MemAvailable: ~69–71 MiB`.
- **PBKDF2 Benchmark (`OpenSSL 1.0.2n` PKCS#8 `PBKDF2-HMAC-SHA256`)**: `20` verifications in `1s` (`~50 ms/login`).
- **Dual-Band Uplink Latency (Router -> `1.1.1.1`)**:
  - `5 GHz` (`wlan0-vxd`, DHCP): `13.067–16.350 ms` avg (`0%` loss, cold-reboot verified: `14.197 ms`).
  - `2.4 GHz` (`wlan1-vxd`, DHCP): `13.578–32.979 ms` (`23.018 ms` avg, `0%` loss).
- **Downstream NAT Throughput (`5 MB` HTTPS via Ethernet -> `wlan0-vxd`)**:
  - **HW NAT ON (`/proc/fc/ctrl/hwnat = 1`)**: `5,001,325 B` in `2.56s` = **`15.62 Mbps`** (wireless link limited).
  - **HW NAT OFF (`/proc/fc/ctrl/hwnat = 0`)**: `5,001,330 B` in `2.24s` = **`17.85 Mbps`**.
  - **Hardware NAT Flow Table**: `/proc/fc/ctrl/shortcut_flow_count` = `32768`.
