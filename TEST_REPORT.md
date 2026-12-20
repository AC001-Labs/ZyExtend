# Test Report — ZyExtend (`v1.7.0`)

Verified physically on the Zyxel PMG5617-R20B (`V100ACCU0b9_RC`):

- **Clean Stock -> Unlocked Provisioning (`setup_zyextend.py`)**:
  - Verified Ethernet ARP MAC isolation (matching target router MAC via Windows `IP_UNICAST_IF`) while PC Wi-Fi remained connected to another `192.168.1.1` router.
  - Automated stock `.cfg`/`.xml` backup, XML unlock (`UserLevel=0`, LAN SSH, `192.168.10.1/24` + DHCP `.100–.200`), Windows DHCP renewal, `tar` upload of 25 files, PBKDF2 password configuration, and `443`/`8444` migration.
- **Dynamic Uplink DHCP Fix (`wlan0-vxd` & `wlan1-vxd`)**:
  - Verified `/bin/udhcpc -p /tmp/zyextend_udhcpc.pid -b` eliminates Zyxel's BusyBox `SIGSEGV` (`RC=139`), obtains DHCP lease (`192.168.1.28`), keeps renewal daemon running (`232–240 kB`), and routes `ping 1.1.1.1` (`0%` loss) on both **5 GHz** (`wlan0-vxd`, `14–16 ms` avg) and **2.4 GHz** (`wlan1-vxd`, Ch `11`, `23 ms` avg).
- **Automatic Rollback, Untrusted Uplink, Guest & AdBlock Verification**:
  - Bad passphrase test on `vxd_set` returned `vxd_rolled_back` (`RC=1`), preserving working uplink (`ping 1.1.1.1` `0%` loss).
  - External TCP (`22`, `53`, `80`, `443`, `8444`) and UDP (`53`) probes from upstream `192.168.1.3` to DHCP uplink IP `192.168.1.28` were blocked on both 5 GHz and 2.4 GHz, with `iptables` + `ip6tables` drop rules active.
  - Guest Wi-Fi (`guest_set 1`) verified `ebtables` `FORWARD` DROP rules (`wlan1-vap1` -> `wlan1`/`wlan0`/`eth0+`); DNS AdBlock (`adblock_set 1`) verified test ad domain returning `0.0.0.0` while `one.one.one.one` resolved normally.
- **USB Storage & Authenticated `vsftpd` Verification (`Cruzer Blade` `0781:5567`)**:
  - Physical pen-drive insertion enumerated `/dev/sda1` (`3,908,608 KiB` `vfat`), mounted read-only (`/var/mnt/zyextend_sda1`, `"mode": "ro"`), rejected anonymous FTP (`530`), authenticated unprivileged `zyftp` (`nobody`) via PAM Berkeley DB (`db_load`) with ephemeral 16-char CSPRNG credentials, blocked port `21` from upstream `192.168.1.3`, and safely unmounted `sda1` (`umount`).
- **Software Reboot & Clean Uninstall / Reinstall Cycles**:
  - Software `reboot` test verified automatic restoration of `443` ZyExtend, `8444` Legacy UI, `PBKDF2` auth, `repeater` LEDs, and `wlan0-vxd` DHCP internet connectivity (`0%` loss `14.20 ms` avg) with no manual intervention.
  - `uninstall.sh` verified clean removal (`/var/app/zyextend` & boot hook removed, `:8444` closed, stock Zyxel HTTP/HTTPS `80`/`443` restored), followed by successful clean re-installation.
- **Automated Test Suites (`4/4` PASSED on `PBKDF2-HMAC-SHA256`)**:
  - [tests/test_phaseB.py](tests/test_phaseB.py) (`9/9` checks), [tests/test_phaseD.py](tests/test_phaseD.py), [tests/test_phaseEFG.py](tests/test_phaseEFG.py), and [tests/test_security_phaseB_plus.py](tests/test_security_phaseB_plus.py).
- **Resource Footprint & 4-Stream NAT Benchmark**:
  - `mini_httpd` `VmRSS: 2,632 kB`, `/var/app` `372 KiB` (`1%`).
  - 4-stream TCP routed benchmark after `802.11ac` (`band=76`, `ampdu=1`): **`87.15 Mbps`** up / **`68.87 Mbps`** down (`19.4%`/`13.0%` CPU, HW NAT ON) vs `81.52 / 64.92 Mbps` (HW NAT OFF).
