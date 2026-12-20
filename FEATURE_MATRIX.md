# ZyExtend — Feature Matrix & Feasibility Classification

**Target Platform**: Zyxel PMG5617-R20B (`V100ACCU0b9_RC`, Realtek RTL9607C, `Linux 4.4.140 mips`, `MemTotal: 134,804 kB`, `/var/app` ~55 MiB free UBIFS)  
**Scope Policy (Extend, Do Not Duplicate)**: **ZyExtend** (`https://<lan_ip>/`) extends the stock firmware with missing, ISP-restricted, or enhanced networking/monitoring features. Native GPON, VoIP, TR-069, and manufacturer-specific settings remain owned by the **Legacy Zyxel Dashboard** (`https://<lan_ip>:8444/`).  

**Classification Legend**:
- **Verified**: Implemented in ZyExtend and physically verified on the PMG5617-R20B
- **Native / Existing Utils**: Supported via stock kernel / `ccctest` / installed CLI tools (`iwpriv`, `ip`, `tc`, `brctl`, `iptables`, `ip6tables`, `ebtables`, `dnsmasq`, `vsftpd`, `mount -o bind`)
- **Cross-Compiled**: Requires cross-compiling static MIPS32 big-endian (`mips-linux-musl`) binaries into `/var/app/`
- **Kernel Module**: Requires building an out-of-tree `.ko` against Realtek Linux `4.4.140` headers (not on device)
- **Unsupported**: Hardware, driver, or kernel limitation

---

## 1. Network

| Feature | Classification | Mechanism / Evidence | Est. Storage / RAM / CPU | Verification & Testing |
| :--- | :--- | :--- | :--- | :--- |
| LAN IP, Netmask & DHCP Pool | **Verified** | One-reboot XML patch (`setup_zyextend.py`) + `ccctest` / `network.cgi` | 0 B / 0 B / <1% | Verified `192.168.10.1/24` + DHCP `100–200` on Windows Ethernet |
| Dual-Band Repeater (`wlan0-vxd` / `wlan1-vxd`) | **Verified** | `rtl8192cd` `vxd` (`opmode=8`) + `iwpriv` + `udhcpc -p` DHCP daemon + static fallback + `vxd_restore` cold reboot | <15 KB / 240 KB (`udhcpc`) / 1–3% | Verified 5 GHz & 2.4 GHz DHCP (`0%` loss `1.1.1.1`), bad-PSK rollback, cold reboot |
| DNS Settings (`dnsmasq`) & DNS AdBlock | **Verified** | `/usr/sbin/dnsmasq` (`2.84rc2`, `--addn-hosts`) + `services.cgi` `adblock_set` | <50 KB / ~1 MB (already running) / <1% | `network.cgi` `action=dns` & `services.cgi` verified |
| IPv6 Uplink Isolation & Route Table | **Rules Verified (Traffic Pending)** | `ip6tables` `INPUT`/`FORWARD` DROP on active uplink + `route -n` display | <5 KB / 0 B / <1% | `ip6tables -L` rules verified active after cold boot; actual IPv6 traffic verification pending |
| Ethernet WAN (`eth0.5` / LAN4) | **Native / Existing Utils** | `broadband.cgi` (Legacy UI) or `brctl delif br0 eth0.5.0` + `iptables` | <10 KB / 0 B / <1% | Physical WAN port test |
| 802.1Q VLANs & Policy Routing | **Native / Existing Utils** | `CONFIG_VLAN_8021Q=y`, `CONFIG_IP_MULTIPLE_TABLES=y`, `/bin/vconfig`, `/sbin/ip` | <10 KB / 0 B / <1% | CLI `vconfig` / `ip rule` |

## 2. Wireless

| Feature | Classification | Mechanism / Evidence | Est. Storage / RAM / CPU | Verification & Testing |
| :--- | :--- | :--- | :--- | :--- |
| Independent 2.4 GHz & 5 GHz AP Controls | **Verified** | `ccctest` (`WLANConfiguration.1` & `.5`), `ap_toggle` & `ap` | <5 KB / 0 B / <1% | `test_phaseD.py` & `wireless.cgi` |
| Saved Profiles & Priority Band Failover | **Implemented (AP-Off Failover Pending)** | `profiles.conf` (12-field parser fixed) + `zyextend_watchdog.sh` (`180s` cooldown) + same-radio channel sync | <10 KB / shared watchdog / <1% | Live switch `5G` <-> `2.4G` & bad-PSK rollback verified; unmanned upstream AP power-off failover pending |
| Non-Disruptive Wi-Fi Scanner | **Verified** | `iwpriv wlan{0,1} at_ss` -> `/proc/wlan{0,1}/SS_Result` (`scan.cgi`) | <5 KB / 0 B / transient | `test_phaseD.py` scanned networks without dropping uplink |
| Isolated Guest Wi-Fi (`wlan1-vap1`) | **Rules Implemented (Client Pending)** | `WLANConfiguration.3` + `ebtables` L2 isolation from `wlan0`/`wlan1`/`eth0+` | <5 KB / 0 B / <1% | `guest_set 1` & `ebtables -L FORWARD` verified; live guest-client ping verification pending |

## 3. Firewall, QoS & Hardware Control

| Feature | Classification | Mechanism / Evidence | Est. Storage / RAM / CPU | Verification & Testing |
| :--- | :--- | :--- | :--- | :--- |
| Uplink NAT & Firewall Policies | **Verified** | `NAT_POSTROUTING` MASQUERADE + `INPUT`/`FORWARD` DROP on `wlan0-vxd`/`wlan1-vxd` | <5 KB / 0 B / <1% | `firewall.cgi` (`ip_forward: 1`, `uplink_rules: 2`) |
| Port Forwarding (`ZYEXTEND_PFWD`) | **Verified** | Custom `ZYEXTEND_PFWD` DNAT + `ZYEXTEND_FWD` chains (`portfwd_add`/`clear`) | <5 KB / 0 B / <1% | `test_phaseEFG.py` passed |
| Hardware NAT (`pf_rt_fc`) Visibility | **Verified** | `/proc/fc/ctrl/shortcut_flow_count` (`32768`) | 0 B / 0 B / 0% | `firewall.cgi` verified |
| Upload QoS Shaping (`tc` HTB + SFQ) | **Verified** | `CONFIG_NET_SCHED=y` + `/usr/sbin/tc` on active uplink | <5 KB / 0 B / 1–3% | `test_phaseEFG.py` `qos_set`/`qos_clear` passed |
| Per-LED Hardware Behavior Control | **Verified** | `/sys/class/leds/led_*` (`on`, `off`, `netdev`, `timer`, `usbdev`, `nand`) + `repeater`/`stealth`/`power_only`/`reset` presets | <5 KB / 0 B / 0% | `zyextend_ctl.sh led_preset repeater` applied & persistent |

## 4. Network Services, USB, Monitoring & System

| Feature | Classification | Mechanism / Evidence | Est. Storage / RAM / CPU | Verification & Testing |
| :--- | :--- | :--- | :--- | :--- |
| Live Traffic, Clients & System Logs | **Verified** | `/proc/net/dev`, `/etc/udhcp_lease`, `/proc/net/arp`, `dmesg` | Included in `app.html` | `test_phaseB.py` verified |
| Diagnostics (`ping`, `nslookup`) | **Verified** | Strict regex-validated BusyBox `ping` & `nslookup` (`diag.cgi`) | <5 KB / transient / <1% | Command injection `1.1.1.1;id` rejected (`400`) |
| USB Storage & LAN `vsftpd` Sharing | **Verified** | `SanDisk Cruzer Blade` (`0781:5567`, `vfat`) enumerated `/dev/sda1`; read-only mount, safe eject, authenticated `vsftpd` (`usb.cgi`) | <10 KB / ~1 MB when FTP enabled / <1% | `usb.cgi` verified |
| JSON Config Backup & Safe Restore | **Verified** | Non-executable `zyextend-config-v2` JSON snapshot (`backup.cgi`) | <5 KB / transient / 0% | Tested export & validated restore |
| Watchdog & Stock Auto-Fallback | **Verified** | `zyextend_watchdog.sh` + `zyextend_healthcheck.sh` + `zyextend_migrate.sh` | <10 KB / <500 KB / <1% | Healthcheck `443` & `8444` healthy |
| Bidirectional Stock UI & Primary `443` Mode | **Verified** | `mount -o bind` on `/etc/mini_httpd1.conf`, `/etc/mini_httpd2.conf`, & `menu.json` | <10 KB / 0 B / 0% | HTTPS `443` + Legacy `8444` + HTTP `80` redirect verified |
| OpenVPN / Userspace WireGuard | **Cross-Compiled** | `CONFIG_TUN=y` in kernel; requires static `mips` big-endian binary | ~1.5–15 MB / 3–20 MB / 5–15% | Deferred (binary not bundled) |
| Kernel WireGuard (`wireguard.ko`) | **Kernel Module** | Linux `4.4.140` lacks WireGuard; vendor kernel build tree absent | ~300 KB / <1 MB | Unsupported on stock firmware |
| OpenWrt Replacement Firmware | **Unsupported** | Realtek `RTL9607C` / `RTL8812F` / GPON OMCI rely on proprietary blobs | — | Out of scope (non-destructive extension only) |
| Dynamic Uplink DHCP (`udhcpc -p`) | **Verified** | BusyBox `udhcpc` requires `-p <pidfile>` (otherwise Zyxel vendor patch dereferences `NULL` `pidfile` and segfaults); `-b` keeps renewal daemon running, with static fallback if DHCP server absent | Included in busybox / 240 KB | Verified on both `wlan0-vxd` & `wlan1-vxd` (`192.168.1.28` + `0%` loss) |
| NTFS / USB Serial / USB Printer | **Unsupported** | `CONFIG_NTFS_FS`, `CONFIG_USB_SERIAL`, `CONFIG_USB_PRINTER` disabled in kernel | — | Use `FAT32`, `exFAT`, or `ext4` |
