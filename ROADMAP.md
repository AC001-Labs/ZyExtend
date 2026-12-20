# Roadmap — ZyExtend

Scope follows the **Extend, Do Not Duplicate** principle: AC001 focuses on features missing from, restricted by, or improved over the stock Zyxel firmware while delegating native GPON/VoIP/manufacturer settings to the Legacy Zyxel Dashboard (`:8444`).

- **Phase A (Complete)**: Read-only HTTPS dashboard (system, uplink, traffic, clients, logs, Dark/Light themes).
- **Phase B / B+ (Complete)**: 25-round iterated HMAC-SHA256 auth, 256-bit sessions, CSRF, rate limiting, `Host`/`Origin`/`Referer` validation, `diag.cgi`, IPv6 uplink isolation, and bidirectional stock UI integration.
- **Phase C (Complete)**: Physical USB enumeration (`sda`/`sda1` vfat), safe read-only mount / unmount, repeater uplink switching (`vxd_set`), downstream AP editing (`ap_set`), and non-disruptive site survey.
- **Phase D–G (Complete / Active)**: Precision Industrial UI redesign (`DESIGN_SYSTEM.md`), `ZYEXTEND_PFWD` port forwarding, `tc` HTB+SFQ QoS, and Primary UI migration to port `443` (`80` redirect) with Legacy UI on `8444` (`v1.1.0`).
- **Next Priorities**:
  - Extended networking: DNS-based ad-blocking (`dnsmasq`), policy-based / multi-WAN failover, and scheduled recovery watchdogs.
  - Security & lifecycle hardening: PBKDF2/KDF refinements if needed, atomic configuration snapshots/rollback, and 24-hour stability soak.
  - Optional cross-compiled MIPS32 extensions (e.g., WireGuard userspace / OpenVPN) gated by RAM budget.
