# Security Policy & Audit — AC001 Router Manager

- **HTTPS Transport**: Served via `/usr/bin/mini_httpd` with `ssl` and `/var/app/zyextend/etc/web.pem` on port `8443`, bound strictly to `-h <detected_br0_ipv4>`.
- **CVE-2018-18778 Mitigation**: `mini_httpd 1.27` is run **without** `-v` (virtual hosting), verified against `GET /etc/passwd` (`HTTP 404`).
- **Uplink Isolation**: `iptables` and `ip6tables` drop all unsolicited `INPUT` and `FORWARD` traffic on `wlan0-vxd` (`RELATED,ESTABLISHED` only).
- **Authentication & CSRF**: Salted SHA-256 passwords (`auth.conf`, `chmod 600`), 256-bit random session IDs (`ZYEXTEND_SID`), 15-minute sliding TTL, 5-attempt / 300s rate limiting (`HTTP 429`), and CSRF token validation on all `POST` endpoints.
- **Input Validation**: Strict regex allowlisting on `diag.cgi` and `auth.cgi`; zero `eval` or unquoted shell execution; zero script uploads.
- **Known Limitation**: Zyxel's `mini_httpd` binary remains `Uid: 0` even with `user=zyextend`, so strict CGI allowlisting and non-execution of user strings are enforced in every endpoint.
