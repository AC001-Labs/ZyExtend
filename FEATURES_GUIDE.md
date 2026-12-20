# Features & Location Guide

Every feature in **ZyExtend** (`https://<lan_ip>/`) and where to find it in the UI, API, and CLI.

| Category | Feature | Where in Web UI | Backend API |
| :--- | :--- | :--- | :--- |
| **Overview** | Live Uplink Throughput Chart (`2s`/`5s`/`10s` real-time polling) | **Overview → Live Uplink Throughput** | `GET /cgi-bin/status.cgi` |
| **Overview** | Network Topology Diagram & Signal/RAM Gauges | **Overview → Network Topology** & top metric strip | `GET /cgi-bin/status.cgi` |
| **Overview** | Interface Traffic Counters & System Events | **Overview → Interface Traffic** / **Recent System Events** | `GET /cgi-bin/status.cgi`, `logs.cgi` |
| **Network** | LAN IP, Subnet Mask & DHCP Pool | **Network → LAN & DHCP Configuration** | `GET /cgi-bin/network.cgi` |
| **Network** | Custom Upstream DNS Servers | **Network → DNS Upstream Servers** | `POST /cgi-bin/network.cgi` (`action=dns`) |
| **Network** | DNS-Based Ad Blocking (`dnsmasq` + custom domains) | **Network → DNS Ad Blocking** | `POST /cgi-bin/services.cgi` (`action=adblock_set`) |
| **Network** | Kernel Routing Table | **Network → Kernel Routing Table** | `GET /cgi-bin/network.cgi` |
| **Wireless** | Internet Uplink Status, Reconnect, Disconnect | **Wireless → Internet Uplink** | `GET/POST /cgi-bin/wireless.cgi` |
| **Wireless** | 2.4 GHz & 5 GHz Network Scanner + Hidden Network | **Wireless → Network Scanner** | `GET /cgi-bin/scan.cgi` |
| **Wireless** | Connect / Switch 2.4 GHz or 5 GHz Uplink (DHCP + Static Fallback) | **Wireless → Connect to Upstream Network** | `POST /cgi-bin/wireless.cgi` (`action=uplink`) |
| **Wireless** | Independent 2.4 GHz & 5 GHz Local AP Controls | **Wireless → 2.4 GHz / 5 GHz Access Point** | `POST /cgi-bin/wireless.cgi` (`ap`, `ap_toggle`) |
| **Wireless** | Saved Wi-Fi Profiles (Add, Edit, Priority, Connect, Forget) | **Wireless → Saved Networks** | `POST /cgi-bin/wireless.cgi` (`profile_*`) |
| **Wireless** | Automatic Band Failover (`180s` anti-flapping cooldown) | **Wireless → Advanced Wireless & Failover Settings** | `POST /cgi-bin/wireless.cgi` (`action=failover`) |
| **Wireless** | Isolated Guest Wi-Fi (`wlan1-vap1` + `ebtables` L2 isolation) | **Wireless → Guest Wi-Fi (2.4 GHz Isolated)** | `POST /cgi-bin/wireless.cgi` (`action=guest_set`) |
| **Firewall** | IPv4 Forwarding & Hardware NAT Flow Count | **Firewall → Firewall & NAT** | `GET /cgi-bin/firewall.cgi` |
| **Firewall** | Port Forwarding (`TCP`/`UDP` DNAT rules) | **Firewall → Port Forwarding** | `POST /cgi-bin/firewall.cgi` (`portfwd_*`) |
| **QoS** | Upload Bandwidth Limit (`tc` HTB + SFQ) | **Bandwidth & QoS → Upload Bandwidth Limit** | `POST /cgi-bin/services.cgi` (`qos_set`/`qos_clear`) |
| **Devices** | Connected Devices, DHCP Leases & Live Filter | **Connected Devices** | `GET /cgi-bin/clients.cgi` |
| **USB** | Host Controllers, Block Devices & Mounted Storage | **USB & Storage** | `GET /cgi-bin/usb.cgi` |
| **USB** | Safe Read-Only Mount & Safe Unmount | **USB & Storage → Enumerated / Mounted** | `POST /cgi-bin/usb.cgi` (`mount_ro`/`umount`) |
| **USB** | LAN-Only Authenticated SFTP & FTP (`vsftpd`) | **USB & Storage → File Sharing** | `POST /cgi-bin/usb.cgi` (`ftp_toggle`) |
| **LEDs** | LED Presets (*Repeater Traffic*, *Power Only*, *Stealth*, *Reset*) | **LEDs → LED Presets** | `POST /cgi-bin/leds.cgi` (`action=preset`) |
| **LEDs** | Per-LED Behavior (`off`, `on`, `netdev`, `timer`, `usbdev`, `nand`) | **LEDs → Per-LED Behavior** | `POST /cgi-bin/leds.cgi` (`action=set`) |
| **Diagnostics** | Validated `ping` and `nslookup` | **Diagnostics** | `POST /cgi-bin/diag.cgi` |
| **System** | Running Services Status & Admin Password Change | **System → Services Status / Change Admin Password** | `GET services.cgi`, `POST auth.cgi` |
| **System** | Downloadable & Restorable JSON Config Backup (`v2`) | **System → Configuration Backup & Restore** | `GET/POST /cgi-bin/backup.cgi` |
| **System** | Repeater, UI Unlock & Kernel Logs | **System → System Logs** | `GET /cgi-bin/logs.cgi` |
| **Legacy UI** | Stock Zyxel Admin Interface (GPON, VoIP, TR-069) | Topbar **Legacy Zyxel UI** or Sidebar **Legacy Zyxel Dashboard ↗** | `https://<lan_ip>:8444/` |
