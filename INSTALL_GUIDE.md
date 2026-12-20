# ZyExtend Complete Installation & Configuration Guide

This guide explains every stage, question, and safety precaution performed by `setup_zyextend.py` so anyone with a stock **Zyxel PMG5617-R20B** (`V100ACCU0b9_RC`) can deploy **ZyExtend** safely in one run.

---

## 1. Before You Start

### Hardware & Physical Setup
1. **Disconnect the GPON optical fiber** if you are setting up the router cleanly offline, or leave it disconnected until LAN/IP settings are configured.
2. **Connect your PC directly to `LAN1`–`LAN4`** on the Zyxel router with an Ethernet cable.
3. **Verify tools installed on your PC**:
   - Python `3.8+`
   - `ssh` (Windows 10/11 OpenSSH Client or Git Bash SSH)
   - `openssl` (usually bundled with **Git for Windows** at `C:\Program Files\Git\usr\bin\openssl.exe` or **OpenSSL-Win64**; `setup_zyextend.py` detects these automatically even if not on `PATH`).

### Important Precaution: Two Routers Both at `192.168.1.1`
If your PC is connected to your home Wi-Fi (`192.168.1.1`) **and** the freshly reset Zyxel via Ethernet (also `192.168.1.1`), normal commands like `ping 192.168.1.1` or `https://192.168.1.1` may hit your home Wi-Fi router instead!

`setup_zyextend.py` prevents this in two ways:
1. **Ethernet Source-IP Binding (`--source-ip`)**: Lists your active local network adapters and lets you pick your Ethernet interface IP (e.g., `192.168.1.2`). All HTTP config calls and `ssh -b <source-ip>` bind strictly to that adapter.
2. **MAC Address Confirmation**: Displays the ARP MAC address resolved over that adapter so you can confirm you are modifying **your Zyxel** and not another router on Wi-Fi.

> **Tip:** Assign your Ethernet adapter a static IP like `192.168.1.2` (mask `255.255.255.0`) temporarily only if Wi-Fi steals DHCP, or simply disconnect Wi-Fi for 3 minutes during initial setup, then reconnect Wi-Fi after Step 4 switches the Zyxel to `192.168.10.1`.

---

## 2. What `setup_zyextend.py` Asks & Why

When you run `python setup_zyextend.py`, the wizard asks the following configuration questions upfront before changing anything on the router:

### A. Current Stock Router Connection
- **Current Router IP** (default: `192.168.1.1`): Where the Zyxel currently answers.
- **Ethernet Source IP (Optional / Recommended on Windows)**: Local IP of your PC's Ethernet adapter to bind sockets and SSH (`ssh -b`). Leave empty only if Wi-Fi is disconnected or uses a different subnet.
- **Expected Zyxel MAC (Optional safety check)**: If provided (e.g. from the router bottom label `AA:BB:CC:DD:EE:FF`), setup aborts immediately if ARP resolves a different MAC.
- **Stock Web Username / Password**: Usually `admin` / `admin` on a factory-reset Airtel unit.

### B. New Router LAN IP & Subnet (`192.168.X.1`)
- **Gateway Choice**: You choose the octet or full LAN IP (`192.168.<X>.1`), for example:
  - `192.168.10.1` *(Recommended)* — avoids conflict with Airtel (`192.168.1.1`) and common OpenWrt/upstream hotspots (`192.168.0.1`, `192.168.8.1`, `192.168.43.1`).
  - Or keep `192.168.1.1` if no upstream router uses it.
- **DHCP Range**: Automatically defaults to `.100` – `.200` in your chosen `/24` subnet (editable if desired).
- Why set this early? `setup_zyextend.py` updates `IPInterfaceIPAddress`, `IPRouters`, `DNSServers`, `MinAddress`, and `MaxAddress` alongside the SSH unlock XML in **a single reboot**, and then guides your PC Ethernet adapter to renew DHCP onto the new subnet before deploying `/var/app/zyextend/`.

### C. New ZyExtend Web Password (Security Mandatory)
- Stock firmware sets `admin/admin`, which is insecure once ZyExtend runs on port `443`.
- You set a **new dashboard password** (8–64 characters). ZyExtend encrypts a CSPRNG key using OpenSSL's standard RFC 2898 `PBKDF2-HMAC-SHA256` (`pkcs8`) inside `/var/app/zyextend/etc/auth.conf` (`chmod 600`) and never stores plaintext passwords.
- *(Note: The stock Legacy UI / SSH password remains your router account password unless changed separately in Legacy UI -> System.)*

### D. Web Interface Mode
- **`443` Primary Mode *(Recommended)***:
  - `https://<your-lan-ip>/` opens **ZyExtend** directly (HTTP `:80` redirects to HTTPS).
  - The original Zyxel interface is safely relocated to `https://<your-lan-ip>:8444` behind its own login.
  - A background watchdog monitors ZyExtend health and automatically restores Legacy Zyxel UI on `:443` if ZyExtend ever fails to answer.
- **`8443` Side-by-Side Mode**:
  - Legacy Zyxel UI stays on `:80`/`:443` (with a sidebar link injected to ZyExtend), and ZyExtend runs on `https://<your-lan-ip>:8443/`.

### E. Optional Wireless Repeater Setup
If you want your Zyxel to repeat an existing Wi-Fi / mobile hotspot immediately:
- Choose whether to configure an upstream repeater now (`Y/n`).
- Choose preferred band (`5 GHz` -> `wlan0-vxd`, `2.4 GHz` -> `wlan1-vxd`, or `Auto` scan).
- Pick an SSID discovered from the router's live `scan` (or type a hidden SSID) and enter its Wi-Fi passphrase.
- Choose **DHCP *(recommended)* or Static IP** fallback, plus optional custom downstream AP names (default: `ZyExtend-2.4G` / `ZyExtend-5G` or keep stock names).

### F. LED Behavior Preset
- `repeater` *(Default)*: Power ON, Internet green tracks active repeater uplink (`wlan0-vxd`/`wlan1-vxd`), Wi-Fi LEDs track `wlan1`/`wlan0`, PON/FXS off.
- `stealth`: Turns off all indicator LEDs (bedroom/dark mode).
- `power_only`: Keeps only Power green LED on.
- `keep`: Leaves stock hardware LED triggers untouched.

---

## 3. Automated Stages Executed

1. **Pre-Flight Backup**: Downloads `/romfile.cfg` from the router, saves both `config-original.cfg` (encrypted) and `config-original.xml` (decrypted) under `./backups/backup-YYYYMMDD-HHMMSS/`.
2. **XML Patch & SSH Unlock**: Enables `UserLevel=0` + `X_5067F0_RemoteMGMT/SSH` (`Interface=LAN`, `Port=22`) and sets your chosen LAN IP/DHCP pool in `config-unlocked.xml`, encrypts it, and uploads to `/cgi-bin/backupRestore.cgi`. Waits cleanly for router reboot (~60–90s).
3. **PC Subnet Renewal Check**: If LAN IP changed (e.g., `192.168.1.1 -> 192.168.10.1`), runs `ipconfig /renew` (on Windows) or waits until your Ethernet adapter picks up an IP on the new subnet and reaches the router over SSH.
4. **Persistent UI Unlock**: Executes `/usr/bin/ccctest` to set `X_5067F0_DebugVersionFlag=1` and installs `/var/config/run_test.sh` boot persistence (`# BEGIN_UNLOCK_UI`).
5. **Deploy ZyExtend (`/var/app/zyextend/`)**: Uploads scripts, CGI handlers, web UI assets, generates a 2048-bit TLS certificate (with SAN for your LAN IP + `zyextend.lan`), sets your chosen dashboard password (`hmac25`), applies `443`/`8444` migration if selected, applies LED preset, and configures repeater + saved profile if requested.
6. **Health & Security Verification**: Verifies HTTPS login, CSRF session APIs, legacy UI availability on `:8444`, watchdog status, and uptime.

---

## 4. Non-Interactive / Scripted Usage

You can pass all flags directly via CLI (useful for automation or testing):

```bash
python setup_zyextend.py --non-interactive \
  --current-ip 192.168.1.1 \
  --source-ip 192.168.1.2 \
  --expected-mac AA:BB:CC:DD:EE:FF \
  --stock-pass admin \
  --new-lan-ip 192.168.10.1 \
  --dhcp-start 192.168.10.100 \
  --dhcp-end 192.168.10.200 \
  --ui-pass "YourStrongPass123" \
  --port-mode 443 \
  --led-preset repeater
```

Run `python setup_zyextend.py --help` for all options.

---

## 5. What Happens After a Physical Factory Reset?

- **Hold Reset button >= 10 seconds**: Clears NVRAM/TR-069 user config (`/var/config/` reset to stock defaults), returns LAN IP to `192.168.1.1`, disables SSH, and restores stock `mini_httpd` on `80/443`.
- Note: Files inside persistent `/var/app/zyextend/` on NAND flash may remain across partial resets unless `/var/app` is wiped, **but boot hooks (`/var/config/run_test.sh`) and SSH are disabled on factory reset**, so the router boots safely back into clean stock Zyxel UI (`192.168.1.1`).
- **To reinstall cleanly after any factory reset**: Just connect over Ethernet and re-run `python setup_zyextend.py`.
- If you previously exported a **ZyExtend JSON Backup** (`System -> Backup & Recovery -> Export Config`), you can restore your saved Wi-Fi profiles, LED rules, AdBlock setting, and port forwards in 1 click after setup finishes!
