# AC001 Router Manager — Persistent Progress Tracker

- **Current Version**: `v1.0.0-rc`
- **Completed**:
  - Phase A (`v0.1.0-phaseA`): Read-only HTTPS dashboard
  - Phase B (`v0.2.0-phaseB`): Auth, sessions, CSRF, rate limiting, `diag.cgi`, bidirectional `menu.json` bind-mount
  - Phase B+ (`v0.2.2-phaseB-plus`): 25-round HMAC-SHA256 KDF, `Host`/`Referer` checks, `16 KiB` limit, `bin/zyextend_ctl.sh`
  - Phase C: Physical USB enumeration tested (documented `PARTIALLY SUPPORTED / NO ENUMERATION`, `/proc/realtek/usbport=0`)
  - Phase D (`v0.4.0-phaseD`): `network.cgi`, `wireless.cgi`, `scan.cgi` + UI tabs
  - Phase E/F/G (`v0.6.0-phaseEFG`): `firewall.cgi` (`ZYEXTEND_PFWD`), `services.cgi` (`tc` HTB+SFQ QoS + daemon status) + UI tabs
  - Phase H/J/L/N/O (`v1.0.0-rc`): MIPS32 BE/glibc 2.23 ABI verified, `backup.cgi` added, full post-reboot regression (24/24 checks passed), complete documentation suite
- **Pending for `v1.0.0`**:
  - 24-hour continuous stability soak test
  - User confirmation on USB drive LED / VBUS state and custom non-default AC001 UI password
