# Roadmap — ZyExtend

Scope follows the **Extend, Do Not Duplicate** principle: ZyExtend focuses on features missing from, restricted by, or improved over the stock Zyxel firmware while delegating native GPON, VoIP, and TR-069 settings to the **Legacy Zyxel Dashboard** (`:8444`).

- **Completed through `v1.6.0`**:
  - Read-only & interactive Precision Industrial dashboard (`www/app.html`) with Dark/Light themes, topology SVG, and configurable polling (`2s`/`5s`/`10s`/`Off`).
  - Hardened security layer: salted 25-round `HMAC-SHA256` auth, atomic `mv -f` session store, CSRF tokens, rate limiting, `Host`/`Referer` checks, IPv4/IPv6 uplink drop rules.
  - Primary HTTPS `443` + HTTP `80` redirect + Legacy `8444` migration with bounded watchdog fallback.
  - Dual-band repeater (`wlan0-vxd` / `wlan1-vxd`), saved profiles, `180s` anti-flapping failover, `vxd_restore` reboot persistence, independent AP toggles, Guest Wi-Fi (`wlan1-vap1`), `dnsmasq` AdBlock, `ZYEXTEND_PFWD` port forwarding, `tc` HTB+SFQ QoS, USB read-only mount + `vsftpd`, per-LED presets/rules, and `zyextend-config-v2` JSON export/restore.
  - Interactive one-shot stock-to-ZyExtend setup wizard (`setup_zyextend.py`) with Windows `IP_UNICAST_IF` adapter binding.
- **Upcoming Priorities**:
  - 24-hour continuous multi-client stability soak test.
  - Optional cross-compiled MIPS32 big-endian VPN packages (`OpenVPN`, `wireguard-go`) gated by RAM budget.
  - USB cellular/tethering (`RNDIS` / `CDC_Ether`) physical hardware testing.
