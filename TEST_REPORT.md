# Test Report — ZyExtend (`v1.7.0`)

Verified physically on **Zyxel PMG5617-R20B (`V100ACCU0b9_RC`)** only (other firmware versions such as `V100ACCU0b16` are untested):

### 1. Physically Executed & Passed
- **One-Shot Clean-Stock Provisioning (`setup_zyextend.py`)**:
  - Verified Ethernet ARP MAC isolation via Windows `IP_UNICAST_IF` (`arp -a -N`) while PC Wi-Fi remained connected to another `192.168.1.1` router.
  - Automated stock `.cfg`/`.xml` backup, XML unlock (`UserLevel=0`, LAN SSH, `192.168.10.1/24` + DHCP `.100–.200`), Windows DHCP renewal, `tar` upload (23 router files), `PBKDF2-HMAC-SHA256` password configuration, and `443`/`8444` migration.
- **Physical Cold Boot (`unplug 10s -> plug in`)**:
  - Automatically restored ZyExtend (`https://192.168.10.1/`), Legacy UI (`https://192.168.10.1:8444/`), `PBKDF2` login, `repeater` LEDs, `iptables`/`ip6tables` rules, `802.11ac` link (`VHT NSS2-MCS5 468 Mbps`, `80 MHz`), `udhcpc` DHCP (`192.168.1.28`), and `ping 1.1.1.1` (`17.71 ms` avg, `0%` loss) with zero manual intervention.
- **Dynamic Uplink DHCP (`wlan0-vxd` & `wlan1-vxd`)**:
  - Fixed Zyxel BusyBox `udhcpc` `SIGSEGV` (`RC=139`) by passing `-p /tmp/zyextend_udhcpc.pid -b`; obtained DHCP lease `192.168.1.28` (`236–240 kB` VSZ daemon) with `0%` `1.1.1.1` loss on both 5 GHz and 2.4 GHz (`Ch 11`).
- **4-Stream Bidirectional Local NAT Benchmark (LAN `192.168.10.100` <-> NAT `192.168.10.1` <-> `wlan0-vxd` <-> Wi-Fi client)**:
  - **Before (`band=04`, legacy 802.11a, `ampdu=0`)**: `17.91 Mbps` up (`45.9%` CPU) / `7.85 Mbps` down (`77.6%` CPU).
  - **After (`band=76`, 802.11ac, `ampdu=1`, `80 MHz`)**: **`87.15 Mbps`** up (`19.4%` CPU) / **`68.87 Mbps`** down (`13.0%` CPU) with HW NAT ON vs `81.52 / 64.92 Mbps` with HW NAT OFF. *(Note: PHY link rate is `351–468 Mbps`; local 4-stream routed NAT throughput is `69–87 Mbps`; actual Internet speed depends on upstream ISP/hotspot).*
- **Band Switching, Bad-PSK Rollback & Uplink IPv4 Isolation**:
  - Verified live `profile_connect` switching between 5 GHz and 2.4 GHz (`BGN` `MCS11 52`) and automatic rollback (`vxd_rolled_back`) preserving working uplink on wrong PSK.
  - External IPv4 TCP (`21`, `22`, `53`, `80`, `443`, `8444`) and UDP (`53`) probes from `192.168.1.3` to `192.168.1.28` all blocked (`TimeoutError`).
- **DNS AdBlock & USB Storage (`Cruzer Blade` `0781:5567` FAT32)**:
  - AdBlock sinkholed test domain to `0.0.0.0` while resolving `one.one.one.one`.
  - USB drive enumerated `/dev/sda1` (`3,908,608 KiB` `vfat`), mounted read-only (`/var/mnt/zyextend_sda1`), rejected anonymous FTP (`530`), served authenticated `zyftp` (`nobody`, 16-char CSPRNG password, port `21` blocked on uplink), and safely unmounted.
- **Clean Uninstall / Reinstall & Automated Suites (`4/4` PASSED)**:
  - `uninstall.sh` restored stock `80`/`443`, closed `:8444`, removed `/var/app/zyextend/` + boot hook, and clean reinstall succeeded.
  - [test_phaseB.py](tests/test_phaseB.py) (`9/9`), [test_phaseD.py](tests/test_phaseD.py), [test_phaseEFG.py](tests/test_phaseEFG.py), and [test_security_phaseB_plus.py](tests/test_security_phaseB_plus.py) all passed on `PBKDF2-HMAC-SHA256`.

### 2. Implemented & Rule-Verified (Pending Live Multi-Client / Failure Execution)
- **IPv6 Uplink Isolation**: `ip6tables` `INPUT`/`FORWARD` DROP rules verified installed on `wlan0-vxd`; live IPv6 probe from Windows Wi-Fi hit `[WinError 10051]` (unrouted IPv6 on host Wi-Fi), so real IPv6 peer attack traffic remains untested.
- **Guest Wi-Fi Isolation (`wlan1-vap1`)**: `ebtables -L FORWARD` DROP rules (`wlan1-vap1` -> `wlan1`/`wlan0`/`eth0+`) verified installed; no second physical guest Wi-Fi client connected to test LAN ping isolation.
- **Unmanned Automatic Failover Recovery**: `zyextend_watchdog.sh` + `profile_connect` verified, but shutting off upstream 5 GHz AP physically and waiting for unmanned switch/recovery was not executed yet.
- **Side-by-Side Mode (`--port-mode 8443`) & Extended Soak**: Available (`8443` initial mode used prior to `443` migration), 24–72h continuous stability soak not yet run.
