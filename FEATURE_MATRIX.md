# AC001 Router Manager — Feature Matrix & Feasibility Classification

**Target Platform**: Zyxel PMG5617-R20B (`V100ACCU0b9_RC`, Realtek RTL9607C, `Linux 4.4.140 mips`, `MemTotal: 134,804 kB`, `/var/app` ~55 MiB free UBIFS)  
**Scope Policy (Extend, Do Not Duplicate)**: AC001 Router Manager (`https://<lan_ip>/`) extends the stock firmware with missing, ISP-restricted, or enhanced networking/monitoring features. Native GPON, VoIP, TR-069, and manufacturer-specific settings remain owned by the **Legacy Zyxel Dashboard** (`https://<lan_ip>:8444/`).  
**Classification Legend**:
- **Native**: Supported directly via stock firmware / `ccctest` / `/proc` / `zywifid`
- **Existing Utils**: Supported using already-installed tools (`iwpriv`, `ip`, `tc`, `vconfig`, `brctl`, `iptables`, `ip6tables`, `ebtables`, `dnsmasq`, `inadyn`, `miniupnpd`, `crond`, `dropbear`, `mount -o bind`)
- **Cross-Compiled**: Obtainable by cross-compiling static MIPS32 (`mips-linux-musl`) binaries into `/var/app/` (no `gcc` on router)
- **Kernel Module**: Requires building an out-of-tree `.ko` against Realtek Linux `4.4.140` kernel headers (not present on device)
- **Unsupported**: Hardware/driver/proprietary-blob limitation

---

## 1. Network

| Feature | Classification | Mechanism / Evidence | Est. Storage / RAM / CPU | Verification & Testing |
| :--- | :--- | :--- | :--- | :--- |
| LAN IP, Netmask & DHCP Pool | **Native** | `ccctest` (`LANHostConfigManagement`, `udhcpd`) | 0 B / 0 B / <1% | Verify `ifconfig br0`, `/etc/udhcpd.conf`, client DHCP lease |
| Ethernet WAN (e.g., `eth0.5` / LAN4) | **Native / Existing Utils** | `broadband.cgi` or `brctl delif br0 eth0.5.0` + `udhcpc`/static + `iptables` | <10 KB / 0 B / <1% | Connect WAN Ethernet to `eth0.5.0`, verify IP/NAT/routing |
| Wireless WAN / Repeater (`wlan0-vxd`, `wlan1-vxd`) | **Existing Utils** | `rtl8192cd` `vxd` (`opmode=8`) + `iwpriv` + static IP (`udhcpc` segfaults) | <15 KB / 0 B / 1–3% | Verify `sta_info` `active: 1`, `ctrlport: 1`, ping `1.1.1.1` |
| Interface Management (up/down/MTU) | **Existing Utils** | `ifconfig`, `/sbin/ip` | <5 KB / 0 B / <1% | Toggle test interface, check `ifconfig` & `/proc/net/dev` |
| 802.1Q VLANs & Bridges | **Existing Utils** | `CONFIG_VLAN_8021Q=y`, `/bin/vconfig`, `/bin/brctl` | <10 KB / 0 B / <1% | Create test VLAN subif, verify `cat /proc/net/vlan/config` |
| Static Routes & Policy Routing | **Existing Utils** | `CONFIG_IP_MULTIPLE_TABLES=y`, `/sbin/ip route`, `/sbin/ip rule` | <5 KB / 0 B / <1% | Add/verify `ip route show` & `ip rule show` |
| Multi-WAN Failover / Load-Balance | **Existing Utils** | `ip rule` + `ip route` tables + `ping` health-check script | <15 KB / <500 KB / <1% | Disconnect primary WAN, verify automatic route switchover |
| DNS Settings (`dnsmasq`) | **Existing Utils** | `/usr/sbin/dnsmasq` (`2.84rc2`), `/etc/resolv.conf` | <5 KB / ~1 MB (already running) / <1% | `nslookup` from LAN client |
| IPv6 LAN / Firewall | **Native / Existing Utils** | `radvd`, `ip6tables` (`INPUT`/`FORWARD` rules) | <5 KB / already running / <1% | `ip6tables -L -n -v` |

## 2. Wireless

| Feature | Classification | Mechanism / Evidence | Est. Storage / RAM / CPU | Verification & Testing |
| :--- | :--- | :--- | :--- | :--- |
| AP Mode (`AC001-Zyxel`, `AC001-Zyxel-5G`) | **Native** | `ccctest` (`WLANConfiguration.1` & `.5`) | <5 KB / 0 B / <1% | Verify `mib_all` & client Wi-Fi association |
| Universal Repeater / Client (`vxd`) | **Existing Utils** | `iwpriv wlan0-vxd` / `wlan1-vxd set_mib ...` (`opmode=8`) | <10 KB / 0 B / 1–3% | Verify `sta_info` + downstream NAT internet |
| Wi-Fi Network Scanning | **Existing Utils** | `iwpriv wlan{0,1} at_ss` -> `/proc/wlan{0,1}/SS_Result` | <5 KB / 0 B / transient | Trigger scan, parse SSID/BSSID/Channel/RSSI/Encryption |
| Channel & Bandwidth Settings | **Native / Existing Utils** | `ccctest` `Channel`/`AutoChannelEnable`, `iwpriv` `use40M` | <5 KB / 0 B / <1% | Verify `dot11channel` in `mib_all` |
| TX Power Settings | **Native / Existing Utils** | `wlan_others.cgi` / `iwpriv` `txPower` | <5 KB / 0 B / <1% | Read back MIB after apply |
| Guest Networks (Multi-SSID VAPs) | **Native** | `WLANConfiguration.2..4` / `.6..8` (`wlan{0,1}-vap0..3`) | <5 KB / 0 B / <1% | Enable `vap1`, verify SSID broadcast & `brctl` |
| Client Isolation & MAC Filtering | **Native / Existing Utils** | `ccctest` `ClientIsolation` / `ebtables` `MACFilter` | <5 KB / 0 B / <1% | Test client-to-client ping blocked / MAC filter drop |

## 3. Firewall

| Feature | Classification | Mechanism / Evidence | Est. Storage / RAM / CPU | Verification & Testing |
| :--- | :--- | :--- | :--- | :--- |
| Firewall Rules & Zones (`INPUT`/`FORWARD`) | **Existing Utils** | `/bin/iptables`, `/bin/ip6tables`, `/usr/bin/ebtables` | <10 KB / 0 B / <1% | Verify `iptables -L -n -v` & external port probe |
| NAT & Port Forwarding | **Native / Existing Utils** | `NAT_PREROUTING`, `NAT_POSTROUTING` | <5 KB / 0 B / <1% | Add test DNAT rule, verify `iptables -t nat -L` |
| DMZ | **Native / Existing Utils** | `DMZ_PREROUTING` chain | <5 KB / 0 B / <1% | Verify `DMZ_PREROUTING` target |
| UPnP | **Native / Existing Utils** | `/usr/sbin/miniupnpd`, `/bin/upnpctrl` | 0 B / ~1 MB / <1% | Check `miniupnpd` process & port-map |
| Access Controls (LAN-only mgmt) | **Existing Utils** | `mini_httpd -h <lan_ip>` + `iptables`/`ip6tables` `wlan0-vxd` DROP | <5 KB / 0 B / <1% | Probe mgmt ports from uplink IP -> `TimeoutError` |

## 4. Network Services

| Feature | Classification | Mechanism / Evidence | Est. Storage / RAM / CPU | Verification & Testing |
| :--- | :--- | :--- | :--- | :--- |
| Dynamic DNS | **Native / Existing Utils** | `/usr/sbin/inadyn`, `/bin/updateddctrl` | <5 KB / ~1 MB / <1% | Check `inadyn` status/log |
| DNS-Based Ad Blocking | **Existing Utils** | `dnsmasq 2.84rc2` (`--addn-hosts=/var/app/ac001-ui/etc/adblock.hosts`) | 0.5–3 MB / 2–6 MB RAM / <1% | `nslookup` blocked domain -> `0.0.0.0` |
| QoS & Bandwidth Management | **Existing Utils** | `CONFIG_NET_SCHED=y` (`HTB`, `PRIO`, `SFQ`) + `/usr/sbin/tc` | <10 KB / 0 B / 1–3% | `tc qdisc show` + download speed cap test |
| Scheduled Tasks | **Existing Utils** | `/usr/sbin/crond` (`/var/spool/cron/crontabs/`) | <5 KB / already running / <1% | Schedule test job, verify execution |
| Auto-Recovery Watchdogs | **Existing Utils** | Shell watchdog in `/var/app/ac001-ui/bin/` | <10 KB / <500 KB / <1% | Simulate `vxd_disassoc`, verify auto-recovery |
| OpenVPN Client / Server | **Cross-Compiled** | `CONFIG_TUN=y` in kernel; needs static `openvpn` MIPS32 binary | ~1.5–2.5 MB / 3–6 MB / 5–15% | Verify `/dev/net/tun` + tunnel ping |
| Tailscale / Userspace WireGuard (`boringtun`) | **Cross-Compiled** | `CONFIG_TUN=y` in kernel; needs static MIPS32 binary (`tailscale` is ~15–25 MB — tight on RAM; `wireguard-go` / `boringtun` smaller) | 3–15 MB / 8–20 MB / 5–15% | Memory stress test (`MemAvailable` ~70 MB) |
| Kernel WireGuard | **Kernel Module** | Linux `4.4.140` lacks built-in WireGuard; requires compiling `wireguard.ko` against vendor kernel headers | ~300 KB / <1 MB / 3–8% | Not feasible without exact kernel build tree |

## 5. Monitoring & 6. System

| Feature | Classification | Mechanism / Evidence | Est. Storage / RAM / CPU | Verification & Testing |
| :--- | :--- | :--- | :--- | :--- |
| Live Traffic & Resource Stats | **Existing Utils** | `/proc/net/dev`, `/proc/meminfo`, `/proc/loadavg`, `/proc/uptime` | Implemented (Phase A) | Verified `HTTP 200` JSON |
| Connected Devices Monitoring | **Existing Utils** | `/etc/udhcp_lease`, `/proc/net/arp`, `brctl showmacs br0` | Implemented (Phase A) | Verified `HTTP 200` JSON |
| System & Service Logs | **Existing Utils** | `/tmp/repeater.log`, `/tmp/unlock-ui.log`, `dmesg`, `/var/log/messages` | Implemented (Phase A) | Verified `HTTP 200` JSON |
| Network Diagnostics (`ping`, `traceroute`, `nslookup`) | **Existing Utils** | BusyBox `ping`, `ping6`, `traceroute`, `traceroute6`, `nslookup` (with strict IP/hostname allowlist) | <10 KB / transient / <1% | Test allowlist rejects `;`, `|`, `$()` |
| Service & Custom App Management | **Existing Utils** | PID/init wrappers in `/var/app/ac001-ui/bin/` | <15 KB / 0 B / <1% | Start/stop/status cycle |
| Backup, Restoration & Versioned Updates | **Native / Existing Utils** | Tarball of `/var/app/ac001-ui/etc/` (strictly non-executable config only, no script upload) + Git-versioned releases | <20 KB / transient / <1% | Export, verify checksum, import config-only |

## 7. Stock Dashboard Integration & 8. Remote Management

| Feature | Classification | Mechanism / Evidence | Est. Storage / RAM / CPU | Verification & Testing |
| :--- | :--- | :--- | :--- | :--- |
| Link in Stock Zyxel UI | **Existing Utils** | `CONFIG_OVERLAY_FS=y` & `mount -o bind` verified (`BIND_MOUNT_OK`). Bind-mount a modified copy of `/usr/shared/web/cgi-bin/menu.json` (or footer/header HTML) from `/var/app/ac001-ui/` at runtime without touching raw flash. | <10 KB / 0 B / 0% | Verify link on stock `https://192.168.10.1/`, `umount` restores original |
| Return Link in AC001 UI | **Existing Utils** | Link `https://<detected_lan_ip>/` in AC001 header | <1 KB / 0 B / 0% | Click link -> opens stock Zyxel UI |
| Remote Management | **Existing Utils / Cross-Compiled** | Keep LAN-only by default. Optional remote admin via **SSH tunnel** (`dropbear` over VPN) or **OpenVPN/WireGuard** (`CONFIG_TUN=y`); never expose port `8443` or `22` directly on `wlan0-vxd`/WAN. | 0 B (SSH) or ~2 MB (VPN) | External port scan confirms `8443`/`22` closed on uplink |

---

## Explicitly Unsupported / Impractical Features
- **OpenWrt / Custom Firmware Replacement**: Unsupported upstream (Realtek `RTL9607C`, `RTL8812F`, and GPON OMCI rely on proprietary blobs).
- **Kernel WireGuard (`wireguard.ko`)**: No vendor kernel source/headers on device to compile `.ko` for `4.4.140`.
- **Upstream `udhcpc` on `wlan0-vxd`**: BusyBox `v1.26.2` `udhcpc` segfaults (`SIGSEGV` in `libc-2.23.so` immediately after reading `MAC`) on this firmware; static IP or a cross-compiled `udhcpc`/DHCP client is required.
- **NTFS, USB Serial, and USB Printer (`CONFIG_NTFS_FS`, `CONFIG_USB_SERIAL`, `CONFIG_USB_PRINTER`)**: Not compiled into the stock kernel.
- **Unauthenticated / WAN-Exposed Admin UI**: Prohibited by security policy.

---

## Verified USB & Hardware NAT Capabilities (Updated)

| Subsystem | Kernel / Hardware Evidence | Status |
| :--- | :--- | :--- |
| **USB Host Controllers & Storage** | `usb1`–`usb4` (`EHCI 2.0`/`OHCI 1.1`), `RTK USB PHY v1.1`; physical test with `SanDisk Cruzer Blade` (`0781:5567`, `480 Mbps`) enumerated `/dev/sda` & `/dev/sda1` (`3,908,608 KiB` `vfat`), auto-mounted by `/sbin/zhotplugd` at `/var/mnt/302E-1D1A` | **VERIFIED** (FAT32 `vfat` auto-mount & `usb.cgi` enumeration confirmed; `usbport` reports `1` when drive attached) |
| **USB Mass Storage & Filesystems** | `CONFIG_USB_STORAGE=y`, `CONFIG_SCSI=y`, `CONFIG_BLK_DEV_SD=y`, `CONFIG_VFAT_FS=y` (FAT32), `CONFIG_EXFAT_FS=y` (exFAT), `CONFIG_EXT4_FS=y` (ext4) | **Supported in kernel** (NTFS not enabled) |
| **USB Networking** | `CONFIG_USB_NET_DRIVERS=y` | **Supported in kernel** (pending physical device test) |
| **Hardware NAT (`pf_rt_fc`)** | `/proc/fc/ctrl/hwnat`, `flow_mode`, `skbmark_skipFcFunc`, `skbmark_swshaper_enable`, `host_policing_config` | **Active**; QoS/`tc` & `iptables` accounting on hardware-offloaded flows require `skbmark_skipFcFunc` or disabling `hwnat` for shaped flows |
