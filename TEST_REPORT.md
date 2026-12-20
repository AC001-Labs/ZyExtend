# Test Report — ZyExtend (`v1.6.0`)

Verified physically on the Zyxel PMG5617-R20B (`V100ACCU0b9_RC`) after factory reset via `setup_zyextend.py`:

- **One-Shot Provisioning (`setup_zyextend.py`)**:
  - Dual `192.168.1.1` adapter safety: verified Ethernet ARP MAC over Windows `IP_UNICAST_IF` (`arp -a -N`) and logged into stock router without touching Wi-Fi `192.168.1.1`.
  - Automated stock `.cfg`/`.xml` backup, XML unlock (`UserLevel=0`, LAN SSH, `192.168.10.1/24` + DHCP `.100–.200`), Windows DHCP renewal, `tar` upload of 25 files, primary `443`/`8444` migration, 5 GHz repeater uplink (`0%` loss `ping 1.1.1.1`, `13.79 ms` avg), and `repeater` LED preset.
- **`tests/test_phaseB.py` (9 / 9 PASSED)**: `GET /` `200`, unauth `401`, `hmac25` login `200`, authenticated JSON endpoints, CSRF `403`, command injection `400`, `diag.cgi` ping `200`, logout `401`, rate limit `429`.
- **`tests/test_phaseD.py` (PASSED)**: `network.cgi` LAN/DHCP/routes, invalid DNS `400` + valid DNS `200`, `wireless.cgi` AP/radio state, AP injection `400`, non-disruptive `scan.cgi` (6 networks returned, uplink active).
- **`tests/test_phaseEFG.py` (PASSED)**: `firewall.cgi` (`ip_forward: 1`, `hw_shortcut_flows: 32768`), `ZYEXTEND_PFWD` port forward add/verify/clear, `services.cgi`, `tc` HTB+SFQ QoS set/verify/clear.
- **`tests/test_security_phaseB_plus.py` (PASSED)**: Auth bypass & path traversal blocked (`401`/`403`/`404`), bad `Referer`/`Host` `403`, `>16 KiB` payload `413`, no credential leak in `status`/`logs`, password rotation + session replay block + `revoke_all`.
- **Resource Footprint**: `mini_httpd` `VmRSS: 2,704 kB` (`~2.6 MiB`), `VmSize: 7,152 kB`, `/var/app` `448 KiB` (`1%`), `0%` idle CPU.
