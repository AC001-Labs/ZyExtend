# Performance Report — ZyExtend (`v1.7.0`)

All figures below were measured directly on the physical Zyxel PMG5617-R20B:

- **Persistent Storage Footprint (`/var/app` total used)**: `372 KiB` (`1%` of `59,748 KiB` UBI volume; `< 0.4 MiB`, budget `< 5 MiB`).
- **Idle RAM (`mini_httpd` `VmRSS`)**: `2,604–2,704 kB` (`2,632 kB` measured; `VmSize: 7,152 kB`, budget `< 5 MiB`).
- **`udhcpc` Uplink Lease Daemon Memory**: `232–240 kB` VSZ (`0%` idle CPU).
- **Idle CPU**: `0%` (CGI scripts execute on-demand only; `zyextend_watchdog.sh` polls every `60s`).
- **Router Memory Baseline**: `MemTotal: 134,804 kB`, `MemAvailable: ~69–71 MiB`.
- **PBKDF2 Benchmark (`OpenSSL 1.0.2n` PKCS#8 `PBKDF2-HMAC-SHA256`)**: `20` verifications in `1s` (`~50 ms/login`).
- **4-Stream Bidirectional Local NAT Benchmark (Ethernet LAN Client -> Zyxel NAT -> `wlan0-vxd` -> Upstream Wi-Fi Client, with `/proc/stat` Router CPU%)**:
  - **Before (`band=04` stock 802.11a default, `ampdu=0`, `20 MHz`, `hwnat=1`)**:
    - Upload (`LAN -> WAN`): `17.91 Mbps` (`11.57 MB` in `5.17s`), Router CPU **`45.9%`**
    - Download (`WAN -> LAN`): `7.85 Mbps` (`5.90 MB` in `6.02s`), Router CPU **`77.6%`**
  - **After (`band=76` 802.11ac, `ampdu=1`, `use40M=2`, `80 MHz`, `VHT NSS2-MCS5 468 Mbps`, `hwnat=1`)**:
    - Upload (`LAN -> WAN`): **`87.15 Mbps`** (`56.59 MB` in `5.19s`), Router CPU **`19.4%`** (`4.86x` speedup)
    - Download (`WAN -> LAN`): **`68.87 Mbps`** (`43.58 MB` in `5.06s`), Router CPU **`13.0%`** (`8.77x` speedup)
  - **After (`band=76` 802.11ac, `ampdu=1`, `hwnat=0`)**:
    - Upload (`LAN -> WAN`): `81.52 Mbps` (`52.56 MB` in `5.16s`), Router CPU **`14.4%`**
    - Download (`WAN -> LAN`): `64.92 Mbps` (`41.38 MB` in `5.10s`), Router CPU **`10.5%`**
- **Hardware NAT Flow Table**: `/proc/fc/ctrl/shortcut_flow_count` = `32768`.
