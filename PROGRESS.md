# ZyExtend — Project Progress Tracker

- **Current Version**: `v1.7.0`
- **Completed**:
  - Phase A–B+ (`v0.1.0`–`v0.2.2`, hardened in `v1.7.0`): Read-only dashboard, OpenSSL PKCS#8 `PBKDF2-HMAC-SHA256` auth (`auth.conf`, legacy `hmac25` compat), 256-bit atomic sessions (`mv -f`), CSRF, rate limiting, `Host`/`Referer` checks, `16 KiB` body limit, `diag.cgi`, bidirectional `menu.json` bind-mount.
  - Phase C (`v0.3.x`): Physical USB enumeration verified (`SanDisk Cruzer Blade` `0781:5567` -> `/dev/sda1` `vfat`), safe read-only mount / unmount, `vsftpd` LAN FTP.
  - Phase D (`v0.4.0`, completed in `v1.7.0`): `network.cgi`, `wireless.cgi`, `scan.cgi`, fixed `udhcpc -p` dynamic DHCP + lease renewal daemon + static fallback.
  - Phase E/F/G (`v0.6.0`–`v1.7.0`): `firewall.cgi` (`ZYEXTEND_PFWD`, uplink isolation verified on 5 GHz & 2.4 GHz), `services.cgi` (`tc` HTB+SFQ QoS), HW NAT ON/OFF benchmark.
  - Phase H–M (`v1.1.0`–`v1.5.1`): Precision Industrial UI (`www/app.html`), Primary `443`/`8444` migration + `zyextend_watchdog.sh`, dual-band `2.4 GHz` + `5 GHz` profiles & failover, isolated Guest Wi-Fi (`wlan1-vap1`), `dnsmasq` AdBlock, per-LED hardware control (`leds.cgi`), `zyextend-config-v2` JSON backup/restore.
  - Phase N–O (`v1.6.0`–`v1.7.0`): Public `ZyExtend` repo + interactive one-shot installer (`setup_zyextend.py`, `unlock_lib.py`, `deploy.py`) with Windows `IP_UNICAST_IF` isolation, hardened `uninstall.sh`, cold-reboot & uninstall/reinstall verification, and all 4 automated suites passing on `PBKDF2-HMAC-SHA256`.
- **Pending Future Work**:
  - Continuous 24-hour unmanned multi-client soak test.
  - Optional cross-compiled MIPS32 static VPN binaries (`OpenVPN` / `wireguard-go`) if needed within the ~70 MiB `MemAvailable` budget.
