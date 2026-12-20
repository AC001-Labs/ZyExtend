# ZyExtend — Aftermarket Router Management Platform for Zyxel PMG5617-R20B

**ZyExtend** (by [AC001 Labs](https://github.com/AC001-Labs/) / [AbhiCrackerOfficial](https://github.com/AbhiCrackerOfficial)) is a lightweight, open-source aftermarket router management platform for **Zyxel PMG5617-R20B** (`V100ACCU0b9_RC`, Realtek `RTL9607C`, Linux `4.4.140`) GPON routers, extending the stock firmware with advanced networking, dual-band wireless repeater functionality (`802.11n/ac`), and an independent management interface.

Rather than replacing stock firmware or modifying raw NAND partitions, ZyExtend unlocks restricted vendor capabilities, runs in persistent `/var/app/zyextend/`, and serves as your primary HTTPS dashboard (`443`) while preserving the **Legacy Zyxel Dashboard** on `https://<lan-ip>:8444`. *(Experimental beta release; see [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)).*

> [!IMPORTANT]
> **Using Ethernet alongside an existing `192.168.1.1` Wi-Fi router?**
> Both routers default to `192.168.1.1`. Keep your Zyxel connected over Ethernet and use the built-in `--source-ip` Ethernet adapter binding in `setup_zyextend.py` (or `eth_bind`) so requests never hit your active Wi-Fi router. Changing the Zyxel LAN IP (e.g., `192.168.10.1`) during setup eliminates the conflict permanently.

---

## Key Capabilities

- **One-Shot Automated Setup (`setup_zyextend.py`)**: Backs up stock encrypted + decrypted `.cfg`/`.xml`, enables LAN-only root SSH, unlocks restricted Zyxel web settings (`X_5067F0_DebugVersionFlag=1`), optionally renumbers LAN subnet (`192.168.10.1` etc.), deploys ZyExtend, enforces a custom dashboard password, configures a wireless repeater, and sets port `443`/`8444`.
- **Dual-Band Wireless Repeater (`5 GHz` & `2.4 GHz`)**: Connects via `wlan0-vxd` (`5 GHz` `802.11ac`) or `wlan1-vxd` (`2.4 GHz` `802.11n`) to an upstream hotspot/router, broadcasts downstream 2.4 GHz + 5 GHz SSIDs + Guest VAP (`wlan1-vap1`; `ebtables` isolation rules implemented, live client test pending), synchronizes same-radio AP/STA channels, supports BusyBox `udhcpc` DHCP + static IP fallback, saved Wi-Fi profiles, and band failover (`zyextend_watchdog.sh` implemented, end-to-end AP-off failover verification pending).
- **Security Controls**:
  - Standard OpenSSL RFC 2898 `PBKDF2-HMAC-SHA256` authentication (`pkcs8`, `2,048` iterations fixed by stock OpenSSL `1.0.2n`, no plaintext/fast hashes, no default ZyExtend password left after setup).
  - 256-bit random session cookies (`Secure; SameSite=Lax`; set client-side because stock `mini_httpd` strips CGI `Set-Cookie`, so `HttpOnly` is unavailable — see [SECURITY.md](SECURITY.md)), CSRF validation, Referer/Host checks, and login rate limiting.
  - LAN-only access (`iptables` IPv4 drop rules physically verified on both `5 GHz` and `2.4 GHz` uplinks; `ip6tables` drop rules verified installed, live IPv6 traffic test pending), parameterized root helper (`zyextend_ctl.sh`), and `zyextend_watchdog.sh` automatic stock fallback.
- **Full Hardware Features**:
  - Firewall rules, NAT masquerading, Port Forwarding (`ZYEXTEND_PFWD`).
  - `tc` HTB + SFQ Bandwidth/QoS shaping, hardware NAT inspection (`pf_rt_fc`).
  - `dnsmasq --addn-hosts` DNS AdBlock, custom upstream DNS, local DNS overrides.
  - USB Mass Storage inspection (`FAT32`/`exFAT`/`ext4`), read-only first mounting, safe eject, and LAN-only authenticated `vsftpd` FTP sharing (`zyftp` / `nobody`).
  - Per-LED hardware behavior control (`Power`, `xPON`, `Internet`, `Wi-Fi 2.4G`, `5G`, `USB`, `FXS`) and presets (`repeater`, `stealth`, `power_only`, `reset`).
  - Non-executable JSON config export/import (`zyextend-config-v2`) & diagnostic tools (`ping`, `nslookup`, `dmesg`).

---

## Screenshots

| Overview (Desktop) | Wireless & Dual-Band Repeater |
| :---: | :---: |
| ![Overview](docs/screenshots/overview.png) | ![Wireless](docs/screenshots/wireless.png) |

| Connected Devices | System & Services | Mobile Layout |
| :---: | :---: | :---: |
| ![Devices](docs/screenshots/devices.png) | ![Services](docs/screenshots/services.png) | ![Mobile](docs/screenshots/mobile.png) |

---

## Quick Start

### Prerequisites (Windows / Linux / macOS)

- **Python 3.8+**
- **OpenSSH (`ssh`)** with RSA host key support (`-o HostKeyAlgorithms=+ssh-rsa`)
- **OpenSSL CLI (`openssl`)** — automatically detected from `PATH`, `C:\Program Files\Git\usr\bin\openssl.exe`, or `C:\Program Files\OpenSSL-Win64\bin\openssl.exe`
- **Ethernet cable** from your PC to a LAN port (`LAN1`–`LAN4`) of a **stock Zyxel PMG5617-R20B** (`192.168.1.1`)

### Run One-Shot Setup

```bash
git clone https://github.com/AC001-Labs/ZyExtend.git
cd ZyExtend
python setup_zyextend.py
```

The interactive wizard walks you through every setting safely:
1. Checks `ssh` and `openssl` availability.
2. Lets you bind explicitly to your **Ethernet adapter IP** and verify target MAC (`arp`) so your primary Wi-Fi router is never touched.
3. Logs into stock UI, saves a timestamped encrypted & decrypted backup in `./backups/`, and verifies model/firmware.
4. Lets you pick your new **LAN Gateway IP** (recommended: `192.168.10.1` to avoid `192.168.1.1` conflicts) + DHCP range.
5. Unlocks SSH + full Zyxel settings (`DebugVersionFlag=1`) persistently via `/var/config/run_test.sh`.
6. Sets your new **ZyExtend Web Dashboard password** (min 8 characters).
7. Optionally scans and connects to your upstream Wi-Fi network (`5 GHz` or `2.4 GHz`) as a routed repeater.
8. Lets you pick an LED preset (`repeater`, `stealth`, `power_only`, `keep`) and choose **Primary HTTPS Mode** (`https://<ip>/` + Legacy UI on `:8444`) or **Side-by-Side** (`:8443`).

For full prompt-by-prompt details, see **[INSTALL_GUIDE.md](INSTALL_GUIDE.md)**.

---

## Verified Footprint & Throughput (`V100ACCU0b9_RC`)

- **Storage & RAM**: `372 KiB` used on `/var/app` (`1%` of UBI volume), `~2.6 MiB` `mini_httpd` `VmRSS`, `0%` idle CPU.
- **Repeater Uplink Performance (`4-stream local NAT`)**: Fixing stock `rtl8192cd` `vxd` defaults (`band=76`, `use40M=2`, `ampdu=1`) boosted 5 GHz routed throughput from `17.91 / 7.85 Mbps` (`46–78%` CPU) to **`87.15 Mbps` up / `68.87 Mbps` down** (`19.4% / 13.0%` CPU).
- **Clean Rollback**: Run `sh /var/app/zyextend/uninstall.sh` over SSH to restore stock Zyxel UI on `80/443`, or see [RECOVERY.md](RECOVERY.md).

---

## Documentation

| Guide | Contents |
|---|---|
| [INSTALL_GUIDE.md](INSTALL_GUIDE.md) | Complete step-by-step setup wizard walkthrough, dual-router precaution, and post-reset behavior |
| [FEATURES_GUIDE.md](FEATURES_GUIDE.md) | Where every feature lives in the UI & how to use repeater failover, LEDs, USB, AdBlock, etc. |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Boot sequence, CGI backend, bind-mounts, firewall & watchdog design |
| [SECURITY.md](SECURITY.md) | Threat model, PBKDF2/session controls, `HttpOnly` limitation, and `mini_httpd` audit |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | Memory, KDF, and 4-stream NAT benchmarks (HW NAT ON/OFF) |
| [TEST_REPORT.md](TEST_REPORT.md) | Physical cold-boot, USB/FTP, isolation, and automated test results |
| [RECOVERY.md](RECOVERY.md) | Rollback, clean uninstall, factory reset recovery, and emergency SSH access |
| [FEATURE_MATRIX.md](FEATURE_MATRIX.md) | Verified vs pending vs unsupported hardware/kernel capabilities |
| [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) | Firmware scope (`V100ACCU0b9_RC`) and hardware/driver constraints |

---

## Credits & Safety Notice

- Stock `.cfg` decryption & SSH unlock mechanism builds upon research from [sanidhyy/unlock-airtel-router](https://github.com/sanidhyy/unlock-airtel-router).
- Never flashes raw firmware, modifies `mtd0` bootloader, or alters GPON serial/PLOAM/calibration partitions.
- All user backups (`backups/`), passwords, and certificates are gitignored and stay strictly local.

Licensed under the [MIT License](LICENSE).
