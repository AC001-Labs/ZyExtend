# Changelog

## [v1.6.0] - 2026-12-20
- Released public **ZyExtend** repository (`AC001-Labs/ZyExtend`) with interactive & non-interactive one-shot installer [setup_zyextend.py](setup_zyextend.py) and modular [unlock_lib.py](unlock_lib.py) / [deploy.py](deploy.py).
- Added Windows `IP_UNICAST_IF` + source-IP socket/SSH binding and `arp -a -N` MAC verification so dual-`192.168.1.1` Wi-Fi + Ethernet environments never touch the primary router.
- Added one-reboot XML patch (SSH + `UserLevel=0` + custom LAN IP & DHCP pool), `tar` stream bundling over single SSH session, automatic Windows DHCP renewal wait, interactive Wi-Fi scan/repeater setup, and `vxd_restore` reboot persistence.
- Verified end-to-end starting from a clean factory-reset stock Zyxel PMG5617-R20B.

## [v1.5.1] - 2026-12-20
- Rebranded UI and runtime internals (`ZYEXTEND_SID`, `ZYEXTEND_PFWD`, `/var/app/zyextend/`, `zyextend_*`) to **ZyExtend** (`AC001 Labs`, maintainer `AbhiCrackerOfficial`).
- Fixed `GET /` `mini_httpd` crash via `www/app.html` + `cgi-bin/indexmain.cgi` (`302 /app.html`), atomic session updates (`mv -f`), Edge multi-cookie parsing, and collapsed sidebar tooltips.

## [v1.3.0] - 2026-12-20
- Added dual-band `2.4 GHz` (`wlan1-vxd`) & `5 GHz` (`wlan0-vxd`) repeater modes, same-radio AP/STA channel sync, saved profiles with `180s` anti-flapping failover, independent AP toggles, `dnsmasq` AdBlock, isolated Guest Wi-Fi (`wlan1-vap1`), USB `vsftpd`, per-LED control (`leds.cgi`), and `zyextend-config-v2` JSON export/restore.

## [v1.1.0] - 2026-12-19
- Implemented Primary HTTPS `443` + HTTP `80` redirect + Legacy Zyxel UI `8444` relocation (`zyextend_migrate.sh`, `zyextend_healthcheck.sh`, `zyextend_watchdog.sh`) with Precision Industrial UI.

## [v0.6.0-phaseEFG] - 2026-12-19
- Added `firewall.cgi` (`ZYEXTEND_PFWD` DNAT port forwarding, HW NAT flow count) and `services.cgi` (`tc` HTB+SFQ upload shaping).

## [v0.4.0-phaseD] - 2026-12-19
- Added `network.cgi`, `wireless.cgi`, and non-disruptive `scan.cgi` (`at_ss`).

## [v0.2.2-phaseB-plus] - 2026-12-19
- Added salted 25-round `HMAC-SHA256` authentication (`/var/app/zyextend/etc/auth.conf`), 256-bit sessions, CSRF protection, `Host`/`Referer` checks, rate limiting, `diag.cgi`, and reversible `menu.json` bind-mount.

## [v0.1.0-phaseA] - 2026-12-19
- Initial read-only HTTPS dashboard (`https://<lan_ip>:8443/`) with system overview, uplink monitoring, `/proc/net/dev` traffic, clients, logs, and Dark/Light themes.
