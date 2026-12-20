# Primary Web Interface Replacement Plan — AC001 Router Manager

**Objective**: Make **AC001 Router Manager** the default administration interface at `https://<lan_ip>/` (port `443`, with HTTP port `80` redirecting to HTTPS `443`), while moving the stock Zyxel Legacy Administration UI to a separate authenticated HTTPS port (`8444`), **without** modifying raw flash or SquashFS partitions.

---

## 1. Verified Technical Foundations
- **OverlayFS & Bind Mounts**: `CONFIG_OVERLAY_FS=y` is compiled into Linux `4.4.140`, and BusyBox `mount -o bind` is verified (`BIND_MOUNT_OK` on `/usr/shared/web/cgi-bin/menu.json`).
- **Stock `mini_httpd` Layout**:
  - `mini_httpd1` (`/etc/mini_httpd1.conf`): HTTP port `80`, `dir=/usr/shared/web`, `cgipat=cgi-bin/*`, `pidfile=/tmp/mini_httpd1.pid`.
  - `mini_httpd2` (`/etc/mini_httpd2.conf`): HTTPS port `443`, `dir=/usr/shared/web`, `cgipat=cgi-bin/*`, `ssl`, `certfile=/etc/mycert/web.pem`, `pidfile=/tmp/mini_httpd2.pid`.
- **Backend Preservation**: Stock CGIs (`/usr/shared/web/cgi-bin/*`) communicate with `ccc_mr` / `ccc_das` / `ccc_be`, GPON (`omcidrv`), and VoIP (`voiceApp`) independently of which port `mini_httpd2` listens on.

---

## 2. Target Port Architecture (Reversible Runtime Swap)

| Service | Current Port | Target Port | Bind Address | Role |
| :--- | :--- | :--- | :--- | :--- |
| **AC001 Router Manager (HTTPS)** | `8443` | **`443`** | `<br0_ip>` | Primary router dashboard (`https://<lan_ip>/`) |
| **AC001 HTTP->HTTPS Redirector** | — | **`80`** | `<br0_ip>` | Redirects `http://<lan_ip>/` -> `https://<lan_ip>/` |
| **Legacy Zyxel UI (HTTPS)** | `443` | **`8444`** | `<br0_ip>` | Authenticated Legacy Administration (GPON/VoIP/stock) |
| **Dropbear SSH** | `22` | **`22`** | LAN (`br0`) | Emergency & maintenance shell |

---

## 3. Startup Sequence, Port Conflict Prevention & Automatic Fallback
Executed at boot from `/var/config/run_test.sh` (after `mini_httpd1` and `mini_httpd2` start):
1. **Verify AC001 assets**: Check `/var/app/zyextend/www/index.html`, `auth.cgi`, and `/var/app/zyextend/etc/web.pem` exist and pass `sh -n` syntax check. If missing/corrupted, **abort migration and leave stock `mini_httpd1`/`mini_httpd2` on `80`/`443`**.
2. **Move Legacy Zyxel UI to `8444`**:
   - Copy `/etc/mini_httpd2.conf` -> `/tmp/legacy_httpd2.conf`, update `port=8444`, `host=<lan_ip>`, `pidfile=/tmp/legacy_httpd2.pid`.
   - Stop `/tmp/mini_httpd2.pid` and `/tmp/mini_httpd1.pid`.
   - Start `/usr/bin/mini_httpd -C /tmp/legacy_httpd2.conf &`.
3. **Start AC001 Router Manager on `443`** (and HTTP->HTTPS redirector on `80`):
   - Start `/usr/bin/mini_httpd -C /var/app/zyextend/etc/httpd.conf` (`port=443`, `host=<lan_ip>`).
   - **Health Check & Automatic Fallback**: Wait 2s and verify `/tmp/zyextend_httpd.pid` is alive and port `443` is listening. If not, **immediately kill AC001 and restart stock `/usr/bin/mini_httpd -C /etc/mini_httpd1.conf` & `mini_httpd2.conf` on `80`/`443`**.

---

## 4. Rollback & Factory Reset Behavior
- **Immediate Rollback**: `sh /var/app/zyextend/uninstall.sh` stops AC001 on `443`/`80`, unmounts `menu.json`, removes `# BEGIN_ZYEXTEND_UI` from `/var/config/run_test.sh`, and restarts stock `mini_httpd1` (`80`) and `mini_httpd2` (`443`).
- **Factory Reset Recovery**: A router factory reset clears `ubi_Config` (`/var/config`), removing `run_test.sh`; the router automatically boots straight into the untouched stock Zyxel UI on `80`/`443` (with `/var/app/zyextend/` harmlessly dormant on `ubi0_1`).

---

## 5. Readiness Gate
Primary UI replacement on port `443` will only be executed after:
1. Browser login/session handling is confirmed working cleanly in Edge/Chrome.
2. 24-hour stability soak of `v1.0.0-rc` passes without crashes or memory leaks.
3. User explicitly approves switching port `443` from stock Zyxel UI to AC001 Router Manager.
