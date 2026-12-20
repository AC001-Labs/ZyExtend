# Primary Web Interface Replacement — ZyExtend

**Status**: **Implemented & Verified (`v1.6.0`)**

ZyExtend serves as the default administration interface at `https://<lan_ip>/` (port `443`, with HTTP port `80` redirecting to HTTPS `443`), while moving the stock Zyxel Legacy Administration UI to authenticated HTTPS port `8444` (`https://<lan_ip>:8444/`), **without** modifying raw flash or SquashFS partitions. Users who prefer keeping stock Zyxel on `80`/`443` can choose `--port-mode 8443` during setup.

---

## 1. Technical Foundations
- **Bind Mounts**: BusyBox `mount -o bind` isolates runtime overrides cleanly on `/usr/shared/web/cgi-bin/menu.json`, `/etc/mini_httpd1.conf`, and `/etc/mini_httpd2.conf` so stock supervisor `/usr/bin/hachi` cannot overwrite ZyExtend ports.
- **Stock `mini_httpd` Relocation**:
  - `mini_httpd2` config is copied to `/tmp/legacy_httpd2.conf` (`port=8444`, `host=<br0_ip>`, `pidfile=/tmp/legacy_httpd2.pid`).
  - ZyExtend binds `mini_httpd` directly to `port=443`, `host=<br0_ip>`, `dir=/var/app/zyextend/www`, serving `app.html` (`cgi-bin/indexmain.cgi` redirects `/` -> `302 /app.html`).
  - Port `80` runs a lightweight HTTPS redirector (`httpd80.conf`).

---

## 2. Port Architecture (`--port-mode 443`)

| Service | Port | Bind Address | Role |
| :--- | :--- | :--- | :--- |
| **ZyExtend (HTTPS)** | **`443`** | `<br0_ip>` | Primary router dashboard (`https://<lan_ip>/`) |
| **ZyExtend Redirector (HTTP)** | **`80`** | `<br0_ip>` | Redirects `http://<lan_ip>/` -> `https://<lan_ip>/` |
| **Legacy Zyxel UI (HTTPS)** | **`8444`** | `<br0_ip>` | Authenticated Legacy Administration (GPON / VoIP / TR-069) |
| **Dropbear SSH** | **`22`** | LAN (`br0`) | Emergency & maintenance shell |

---

## 3. Healthcheck, Watchdog & Rollback
- **Pre-flight Validation ([zyextend_migrate.sh](bin/zyextend_migrate.sh))**: Validates `/var/app/zyextend/www/app.html`, `cgi-bin/indexmain.cgi`, `cgi-bin/auth.cgi`, TLS cert `/var/app/zyextend/etc/web.pem`, and shell syntax (`sh -n`) before touching stock ports.
- **Health Watchdog ([zyextend_watchdog.sh](bin/zyextend_watchdog.sh) + [zyextend_healthcheck.sh](bin/zyextend_healthcheck.sh))**: Polls every `60s`; if ZyExtend stops answering after up to 3 restart attempts, the watchdog automatically runs `zyextend_migrate.sh --rollback` to restore stock `80`/`443`.
- **Manual Rollback**: Run `sh /var/app/zyextend/bin/zyextend_migrate.sh --rollback` (returns Legacy Zyxel UI to `80`/`443`), or `sh /var/app/zyextend/uninstall.sh` to remove ZyExtend cleanly.
- **Factory Reset Recovery**: A router factory reset clears `/var/config/run_test.sh`, restores stock LAN `192.168.1.1`, disables SSH, and boots cleanly into stock Zyxel UI on `80`/`443`. Re-run `python setup_zyextend.py` to reinstall.
