# Architecture — ZyExtend

## Complementary Extension Model (Extend, Do Not Duplicate)
ZyExtend runs alongside the stock Zyxel firmware rather than replacing it:
- **ZyExtend (HTTPS `443`, HTTP `80` redirect)**: Owns extended networking and telemetry — routed 5 GHz repeater (`wlan0-vxd`), site survey, downstream AP overrides, live throughput/topology monitoring, `ZYEXTEND_PFWD` port forwarding, `tc` HTB+SFQ QoS, safe USB storage inspection/mount/unmount, and diagnostics.
- **Legacy Zyxel Dashboard (HTTPS `8444`)**: Owns native firmware provisioning, GPON, VoIP, TR-069, and manufacturer-specific configuration. Relocated safely via runtime `mount -o bind` on `/etc/mini_httpd1.conf` and `/etc/mini_httpd2.conf` so `/usr/bin/hachi` cannot reclaim `80`/`443`.

## Runtime Stack
- **Web Server**: Isolated `/usr/bin/mini_httpd` (`user=zyextend`, UID `65534`) bound to `-h <detected_br0_ip>` over TLS (`/var/app/zyextend/etc/web.pem`).
- **Root `/` Routing**: Because Zyxel's patched `mini_httpd` segfaults on `GET /` when `index.html` is present and otherwise redirects `/` to `/cgi-bin/indexmain.cgi`, the frontend lives at `www/app.html` and `www/cgi-bin/indexmain.cgi` issues a `302` redirect to `/app.html`.
- **Frontend**: Self-contained Precision Industrial vanilla HTML5/CSS3/ES6 SPA (`www/app.html`) with zero external dependencies, Dark/Light themes, and a permanent `"Legacy Zyxel Dashboard ↗"` link.
- **Backend**: Modular POSIX `/bin/sh` + `awk` CGI scripts (`www/cgi-bin/`) sharing `bin/lib_auth.sh` for session/CSRF/rate-limit/input validation and delegating system mutations to `bin/zyextend_ctl.sh`.
- **Reboot Persistence**: `/var/config/run_test.sh` invokes `/var/app/zyextend/install.sh`, which re-applies port `443`/`8444` when `/var/app/zyextend/etc/primary_mode` is present.
