# Changelog

## [v0.6.0-phaseEFG] - 2026-12-19
- Added `firewall.cgi` (`ZYEXTEND_PFWD` DNAT port forwarding add/clear, IPv4 forwarding, uplink `INPUT` rule count, and `/proc/fc/ctrl/shortcut_flow_count` hardware NAT visibility).
- Added `services.cgi` (running daemon status + `tc` HTB + SFQ upload shaping on `wlan0-vxd`).
- Added **Firewall** and **Bandwidth & QoS** tabs to the UI.
- Verified with `tests/test_phaseEFG.py` (all passed).

## [v0.4.0-phaseD] - 2026-12-19
- Added `network.cgi` (dynamic LAN/DHCP/routes + validated DNS update), `wireless.cgi` (AP & `wlan0-vxd` status, AP update, uplink reconnect), and `scan.cgi` (non-disruptive `at_ss` site survey).
- Added **Network** and **Wireless** tabs to the UI.
- Verified with `tests/test_phaseD.py` (5/5 passed).

## [v0.2.2-phaseB-plus] - 2026-12-19
- Added salted SHA-256 authentication (`/var/app/zyextend/etc/auth.conf`, `chmod 600`) via `auth.cgi`.
- Added 256-bit session tokens (`/tmp/zyextend_sessions/`), 15-minute idle expiration, CSRF tokens, and login rate limiting (5 failures / 300s -> HTTP 429).
- Added authenticated `diag.cgi` (`ping`, `nslookup`) with strict hostname/IP allowlisting.
- Added bidirectional stock Zyxel dashboard integration via reversible `mount -o bind` on `/usr/shared/web/cgi-bin/menu.json` and a dynamic `Stock Zyxel UI` link in AC001 Router Manager.
- Added automated test suite `tests/test_phaseB.py` (9/9 passing).

## [v0.1.0-phaseA] - 2026-12-19
- Initial read-only HTTPS dashboard (`https://<lan_ip>:8443/index.html`) with system overview, `wlan0-vxd` uplink monitoring, `/proc/net/dev` traffic, DHCP/ARP clients, logs, and Dark/Light themes.
