# Architecture — ZyExtend

## Complementary Extension Model (Extend, Do Not Duplicate)
ZyExtend runs alongside the stock Zyxel firmware rather than replacing it:
- **ZyExtend (HTTPS `443`, HTTP `80` redirect)**: Owns extended networking and telemetry — routed dual-band repeater (`wlan0-vxd` 5 GHz / `wlan1-vxd` 2.4 GHz), saved Wi-Fi profiles & automatic band failover, site survey, independent 2.4G/5G AP toggles, isolated Guest Wi-Fi (`wlan1-vap1` + `ebtables`), live throughput/topology monitoring, `ZYEXTEND_PFWD` port forwarding, `tc` HTB+SFQ QoS, `dnsmasq` DNS AdBlock, safe USB storage inspection/mount/unmount + LAN `vsftpd`, per-LED hardware control, JSON config backup/restore, and diagnostics.
- **Legacy Zyxel Dashboard (HTTPS `8444`)**: Owns native firmware provisioning, GPON, VoIP, TR-069, and manufacturer-specific configuration. Relocated safely via runtime `mount -o bind` on `/etc/mini_httpd1.conf` and `/etc/mini_httpd2.conf` so `/usr/bin/hachi` cannot reclaim `80`/`443`.

## Runtime Stack
- **Web Server**: Isolated `/usr/bin/mini_httpd` (`user=zyextend`, UID `65534`) bound to `-h <detected_br0_ip>` over TLS (`/var/app/zyextend/etc/web.pem`).
- **Root `/` Routing**: Because Zyxel's patched `mini_httpd` segfaults on `GET /` when `index.html` is present and otherwise routes `/` to `/cgi-bin/indexmain.cgi`, the self-contained SPA lives at `www/app.html` and `www/cgi-bin/indexmain.cgi` issues a `302` redirect to `/app.html`.
- **Frontend**: Self-contained Precision Industrial HTML5/CSS3/ES6 SPA (`www/app.html`) with zero external dependencies, Dark/Light themes, toast feedback, configurable polling (`2s`/`5s`/`10s`/`Off`), and a permanent `"Legacy Zyxel Dashboard ↗"` link.
- **Backend**: Modular POSIX `/bin/sh` + `awk` CGI scripts (`www/cgi-bin/`) sharing `bin/lib_auth.sh` for atomic session refresh (`mv -f`), CSRF/rate-limit/input validation, and delegating privileged system mutations to `bin/zyextend_ctl.sh`.
- **Health Watchdog & Reboot Persistence**: `/var/config/run_test.sh` invokes `/var/app/zyextend/install.sh`, which restores port `443`/`8444` migration (`zyextend_migrate.sh`), LED rules, DNS AdBlock, saved repeater uplink (`vxd_restore`), and starts `zyextend_watchdog.sh` (bounded restarts with automatic stock `80/443` fallback if ZyExtend fails health checks).
