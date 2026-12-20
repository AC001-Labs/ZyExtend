# API Reference — AC001 Router Manager (`https://<lan_ip>:8443/cgi-bin/`)

All endpoints except `GET /index.html` and `auth.cgi` (`GET` / `POST action=login`) require `Cookie: ZYEXTEND_SID=<64-hex>`. All `POST` endpoints require `csrf=<32-hex>` (or `X-CSRF-Token`) and valid `Host` / `Referer` headers.

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/cgi-bin/auth.cgi` | `GET` | Check session status (`authenticated`, `user`, `csrf`) |
| `/cgi-bin/auth.cgi` | `POST` | `action=login`, `logout`, `passwd`, `revoke_all` |
| `/cgi-bin/status.cgi` | `GET` | System overview, `wlan0-vxd` uplink, radios, `/proc/net/dev` traffic |
| `/cgi-bin/clients.cgi` | `GET` | DHCP leases (`/etc/udhcp_lease`), ARP, `br0` FDB |
| `/cgi-bin/logs.cgi` | `GET` | `/tmp/repeater.log`, `/tmp/unlock-ui.log`, `dmesg` |
| `/cgi-bin/diag.cgi` | `POST` | `tool=ping|nslookup`, `target=<host|ip>` |
| `/cgi-bin/network.cgi` | `GET`/`POST` | LAN/DHCP/routes; `POST action=dns` (`dns1`, `dns2`) |
| `/cgi-bin/wireless.cgi` | `GET`/`POST` | AP/repeater status; `POST action=ap` or `action=reconnect` |
| `/cgi-bin/scan.cgi` | `GET` | Non-disruptive `at_ss` Wi-Fi scan on 2.4 GHz & 5 GHz |
| `/cgi-bin/firewall.cgi` | `GET`/`POST` | Firewall/HW NAT summary; `POST action=portfwd_add|portfwd_clear` |
| `/cgi-bin/services.cgi` | `GET`/`POST` | Daemon status & `tc` QoS; `POST action=qos_set|qos_clear` |
| `/cgi-bin/backup.cgi` | `GET` | Non-credential JSON configuration snapshot |
