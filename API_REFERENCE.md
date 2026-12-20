# API Reference — ZyExtend (`https://<lan_ip>/cgi-bin/`)

In Primary UI mode (`443`), endpoints live under `https://<lan_ip>/cgi-bin/` (or `:8443/cgi-bin/` in Side-by-Side mode). All endpoints except `GET /`, `GET /app.html`, `GET /cgi-bin/indexmain.cgi`, and `auth.cgi` (`GET` / `POST action=login`) require `Cookie: ZYEXTEND_SID=<64-hex>`. All `POST` endpoints require `csrf=<32-hex>` (or `X-CSRF-Token`) and valid `Host` / `Referer` headers.

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/cgi-bin/indexmain.cgi` | `GET` | Redirects `/` -> `302 /app.html` (avoids stock `mini_httpd` `GET /` crash) |
| `/cgi-bin/auth.cgi` | `GET` | Check session status (`authenticated`, `user`, `csrf`) |
| `/cgi-bin/auth.cgi` | `POST` | `action=login`, `logout`, `passwd`, `revoke_all` |
| `/cgi-bin/status.cgi` | `GET` | System overview, active `wlan0-vxd`/`wlan1-vxd` uplink, radios, `/proc/net/dev` traffic, cached `1.1.1.1` health |
| `/cgi-bin/clients.cgi` | `GET` | DHCP leases (`/etc/udhcp_lease`), ARP, `br0` FDB |
| `/cgi-bin/logs.cgi` | `GET` | `/tmp/repeater.log`, `/tmp/unlock-ui.log`, `/tmp/zyextend_watchdog.log`, `dmesg` |
| `/cgi-bin/diag.cgi` | `POST` | `tool=ping|nslookup`, `target=<host|ip>` |
| `/cgi-bin/network.cgi` | `GET`/`POST` | LAN/DHCP/routes; `POST action=dns` (`dns1`, `dns2`) |
| `/cgi-bin/wireless.cgi` | `GET`/`POST` | Radio map, APs (`ap`, `ap_toggle`), uplink (`uplink`, `reconnect`, `disconnect`), `guest_set`, `failover`, `profile_*` |
| `/cgi-bin/scan.cgi` | `GET` | Non-disruptive `at_ss` Wi-Fi scan on 2.4 GHz & 5 GHz |
| `/cgi-bin/firewall.cgi` | `GET`/`POST` | Firewall/HW NAT summary; `POST action=portfwd_add|portfwd_clear` |
| `/cgi-bin/services.cgi` | `GET`/`POST` | Daemon status, `tc` QoS (`qos_set`/`qos_clear`), `dnsmasq` AdBlock (`adblock_set`) |
| `/cgi-bin/usb.cgi` | `GET`/`POST` | Enumerated USB controllers/disks/mounts; `POST action=mount_ro|umount|ftp_toggle` |
| `/cgi-bin/leds.cgi` | `GET`/`POST` | Per-LED state & triggers; `POST action=set|preset` (`repeater`, `stealth`, `power_only`, `reset`) |
| `/cgi-bin/backup.cgi` | `GET`/`POST` | Non-credential `zyextend-config-v2` JSON config export (`GET`) & validated restore (`POST action=restore`) |
