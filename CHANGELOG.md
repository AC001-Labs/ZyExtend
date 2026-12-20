# Changelog

## [v1.7.0] - 2026-12-20 (Reliability & Security Release)
- **Unlocked `802.11n` / `802.11ac` + `AMPDU` on Uplink Radios (`4.9x–8.8x` Speedup)**: Fixed Realtek driver defaulting `wlan0-vxd` to legacy `802.11a` (`band=04`, `ampdu=0`) and `wlan1-vxd` to `BG` (`band=03`); added explicit `band=76`/`use40M=2`/`ampdu=1` (5 GHz `ANAC`) and `band=11`/`use40M=1`/`ampdu=1` (2.4 GHz `BGN`) in [zyextend_ctl.sh](bin/zyextend_ctl.sh), raising 4-stream routed throughput from `17.91 / 7.85 Mbps` (`46–78%` CPU) to **`87.15 / 68.87 Mbps`** (`13–19%` CPU).
- **Resolved BusyBox `udhcpc` Crash on Uplink (`wlan0-vxd` / `wlan1-vxd`)**: Reverse-engineered `/bin/busybox` crash at `0x420bb8` (`NULL` pidfile dereference inside Zyxel's vendor patch); added `-p /tmp/zyextend_udhcpc.pid -b` daemon lease acquisition and renewal in [zyextend_ctl.sh](bin/zyextend_ctl.sh), eliminating the `SIGSEGV` (`RC=139`) and retaining static IP as an automatic fallback.
- **Standard PBKDF2-HMAC-SHA256 Authentication**: Replaced custom 25-round `HMAC-SHA256` with OpenSSL `1.0.2n` PKCS#8 `PBKDF2-HMAC-SHA256` (`-v2 aes-256-cbc -v2prf hmacWithSHA256`, `2048` iterations, CSPRNG salt, `~50ms` per login, zero secrets in `ps` args) in [lib_auth.sh](bin/lib_auth.sh), [auth.cgi](www/cgi-bin/auth.cgi), [install.sh](install.sh), and [deploy.py](deploy.py), keeping automatic fallback compatibility for legacy `hmac25` hashes.
- **Fixed Band Failover / Profile Switching (`profile_connect`)**: Fixed trailing pipe-field truncation when parsing 12-column entries from `profiles.conf`; verified live 2.4 GHz (`wlan1-vxd` DHCP) and 5 GHz (`wlan0-vxd` DHCP) switching, same-radio channel sync, and automatic rollback (`uplink.prev`) on failed passphrase.
- **Hardened `uninstall.sh`**: Added `zyextend_migrate.sh --rollback` and cleanup for `zyextend_watchdog.pid`, `zyextend_udhcpc.pid`, and HTTP redirector before removing `/var/app/zyextend`; verified clean stock `80`/`443` restoration and consecutive reinstall cycles.
- **Verified Cold Reboot, Isolation & HW NAT**: Confirmed automatic cold-reboot recovery (`443`/`8444` + `wlan0-vxd` DHCP `ping 1.1.1.1` `0%` loss), verified `iptables`/`ip6tables` blocking ports `22`/`53`/`80`/`443`/`8444` from untrusted uplink clients, and benchmarked HW NAT ON vs OFF.

## [v1.6.0] - 2026-12-20
- Released public **ZyExtend** repository (`AC001-Labs/ZyExtend`) with interactive & non-interactive one-shot installer [setup_zyextend.py](setup_zyextend.py) and modular [unlock_lib.py](unlock_lib.py) / [deploy.py](deploy.py).
- Added Windows `IP_UNICAST_IF` + source-IP socket/SSH binding and `arp -a -N` MAC verification so dual-`192.168.1.1` Wi-Fi + Ethernet environments never touch the primary router.

## [v1.5.1] - 2026-12-20
- Rebranded UI and runtime internals to **ZyExtend** (`AC001 Labs`, maintainer `AbhiCrackerOfficial`), fixed `GET /` `mini_httpd` crash via `www/app.html` + `cgi-bin/indexmain.cgi`, and fixed Edge cookie/CSRF races.

## [v1.3.0] - 2026-12-20
- Added dual-band `2.4 GHz` & `5 GHz` repeater profiles, `180s` anti-flapping failover, independent AP toggles, `dnsmasq` AdBlock, isolated Guest Wi-Fi (`wlan1-vap1`), USB `vsftpd`, per-LED control (`leds.cgi`), and `zyextend-config-v2` JSON export/restore.

## [v1.1.0] - 2026-12-19
- Implemented Primary HTTPS `443` + HTTP `80` redirect + Legacy Zyxel UI `8444` relocation with Precision Industrial UI.

## [v0.1.0–v0.6.0] - 2026-12-19
- Read-only dashboard, initial auth/CSRF/rate-limit security, `diag.cgi`, `network.cgi`, `wireless.cgi`, `scan.cgi`, `firewall.cgi`, and `services.cgi`.
