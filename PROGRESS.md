# ZyExtend — Project Progress Tracker

- **Current Version**: `v1.6.0`
- **Completed**:
  - Phase A–B+ (`v0.1.0`–`v0.2.2`): Read-only dashboard, 25-round iterated `HMAC-SHA256` auth, 256-bit sessions, CSRF, rate limiting, `Host`/`Referer` validation, `16 KiB` body limit, `diag.cgi`, bidirectional `menu.json` bind-mount.
  - Phase C (`v0.3.x`): Physical USB enumeration verified (`SanDisk Cruzer Blade` `0781:5567` -> `/dev/sda1` `vfat`), safe read-only mount / unmount, `vsftpd` LAN FTP.
  - Phase D (`v0.4.0`): `network.cgi`, `wireless.cgi`, `scan.cgi`, DHCP + static fallback (`udhcpc.sh`).
  - Phase E/F/G (`v0.6.0`): `firewall.cgi` (`ZYEXTEND_PFWD`, HW NAT count), `services.cgi` (`tc` HTB+SFQ QoS).
  - Phase H–M (`v1.1.0`–`v1.5.1`): Precision Industrial UI (`www/app.html`), Primary `443`/`8444` migration + `zyextend_watchdog.sh`, dual-band `2.4 GHz` + `5 GHz` profiles & failover, isolated Guest Wi-Fi (`wlan1-vap1`), `dnsmasq` AdBlock, per-LED hardware control (`leds.cgi`), `zyextend-config-v2` JSON backup/restore, ZyExtend rebrand, Edge session/cookie fixes.
  - Phase N–O (`v1.6.0`): Public `ZyExtend` repo + interactive one-shot installer (`setup_zyextend.py`, `unlock_lib.py`, `deploy.py`) with Windows `IP_UNICAST_IF` isolation, `tar` stream deploy, and full end-to-end verification from factory-reset stock router + all 4 automated test suites passing.
- **Pending Future Work**:
  - Continuous 24-hour unmanned multi-client soak test.
  - Optional cross-compiled MIPS32 static VPN binaries (`OpenVPN` / `wireguard-go`) if needed within the ~70 MiB `MemAvailable` budget.
