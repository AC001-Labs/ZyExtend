# Security Policy & Audit — ZyExtend

- **HTTPS Transport**: Served via `/usr/bin/mini_httpd` with `ssl` and `/var/app/zyextend/etc/web.pem` on Primary port `443` (with HTTP `80` -> HTTPS redirect, Legacy Zyxel UI on `8444`) or optional `8443`, bound strictly to `-h <detected_br0_ipv4>`.
- **CVE-2018-18778 Mitigation**: `mini_httpd 1.27` runs **without** `-v` (virtual hosting), verified against traversal probes (`GET /etc/passwd` -> `404`, `../etc/auth.conf` -> `404`).
- **Uplink Isolation**: `iptables` and `ip6tables` drop unsolicited `INPUT` and `FORWARD` traffic on active uplink (`wlan0-vxd`/`wlan1-vxd`, allowing `RELATED,ESTABLISHED` only).
- **Authentication & CSRF**: Salted 25-round iterated `HMAC-SHA256` passwords (`auth.conf`, `chmod 600`), 256-bit random session IDs (`ZYEXTEND_SID`, atomic `mv -f` updates), 15-minute sliding TTL, 5-attempt / 300s rate limiting (`HTTP 429`), session rotation on password change, `Host`/`Referer` checks, `16 KiB` body limit (`HTTP 413`), and CSRF tokens on every `POST`.
- **Input Validation & Privilege Separation**: Strict regex allowlisting in `lib_auth.sh`, `zyextend_ctl.sh`, and every CGI; zero `eval`, zero raw shell command execution over HTTP, and zero script uploads on JSON config restore (`backup.cgi`).
- **One-Shot Installer Safety**: [setup_zyextend.py](setup_zyextend.py) rejects default passwords `< 8` chars, binds outbound Windows HTTP/SSH traffic via `IP_UNICAST_IF` (`unlock_lib.py`), and verifies router ARP MAC before making changes.
- **Known Limitation**: Zyxel's `mini_httpd` binary remains `Uid: 0` even with `user=zyextend`, so strict CGI allowlisting and parameterized `zyextend_ctl.sh` dispatch are enforced across all endpoints.
