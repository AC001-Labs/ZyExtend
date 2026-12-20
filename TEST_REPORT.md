# Test Report — AC001 Router Manager (`v0.2.0-phaseB`)

- **Automated Security & API Suite (`tests/test_phaseB.py`)**: **9 / 9 PASSED**
  - `GET /index.html` -> `200`
  - Unauthenticated `/cgi-bin/{status,clients,logs}.cgi` -> `401`
  - Login (`admin`) -> `200`, 256-bit `sid` + 128-bit `csrf`
  - Authenticated `/cgi-bin/{status,clients,logs}.cgi` -> `200` valid JSON
  - `POST /cgi-bin/diag.cgi` without CSRF -> `403`
  - `POST /cgi-bin/diag.cgi` with `1.1.1.1;id` -> `400 invalid_target`
  - `POST /cgi-bin/diag.cgi` with `1.1.1.1` + CSRF -> `200` real ping output
  - `POST /cgi-bin/auth.cgi` (`action=logout`) -> invalidates session (`401`)
  - 6th failed login -> `429 Too Many Requests`
- **Stock UI Bind-Mount**: Verified `ubi0_1 on /usr/shared/web/cgi-bin/menu.json` and `"zyextendManager"` entry present.
- **Resource Footprint**: `mini_httpd` `VmRSS: 2,768 kB` (~2.7 MiB RAM), `/var/app/zyextend` ~38 KiB flash, `0%` idle CPU.
