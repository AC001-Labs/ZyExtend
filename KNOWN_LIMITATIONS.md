# Known Limitations

1. **Zyxel `mini_httpd 1.27` Behavior**:
   - Runs as `Uid: 0` even when `user=zyextend` is set in `httpd.conf` (strict CGI input allowlisting and parameterized `zyextend_ctl.sh` dispatch compensate).
   - Segfaults on `GET /` when `index.html` exists in `/var/app/zyextend/www/`, so the SPA is served as `www/app.html` with `www/cgi-bin/indexmain.cgi` redirecting `/` (`302 /app.html`).
   - Blocks separate `.css`/`.js` files under `/var/app/` with `403`, so ZyExtend CSS and JS are bundled inside `www/app.html`.
   - Strips `Set-Cookie:` from CGI responses and omits `HTTP_ORIGIN`, so `ZYEXTEND_SID` cookies are set client-side (`Secure; SameSite=Lax`) and `HTTP_HOST` + `HTTP_REFERER` + body CSRF tokens are enforced.
2. **Legacy Zyxel UI Login Isolation**: Legacy Zyxel UI (`https://<lan_ip>:8444/`) retains its own independent stock authentication (`admin/admin` by default unless changed inside Legacy UI -> System) rather than bypassing vendor auth via SSO.
3. **Firmware Scope & Verification Status**: Tested exclusively on Zyxel PMG5617-R20B firmware **`V100ACCU0b9_RC`**; other firmware builds (e.g., `V100ACCU0b16`) are untested. IPv6 isolation (`ip6tables`) and Guest Wi-Fi isolation (`ebtables`) rules are installed and verified, while live IPv6 peer attack traffic, a connected guest-client isolation test, unmanned AP power-off failover recovery, `--port-mode 8443` standalone regression, and a 24–72h continuous soak test remain pending.
4. **PBKDF2 Iteration Ceiling in Stock OpenSSL `1.0.2n`**: Uses OpenSSL `1.0.2n` PKCS#8 `PBKDF2-HMAC-SHA256` (`2,048` iterations fixed in OpenSSL `1.0.2n` C code, mitigated against online brute force by 5-attempt / 300s IP + user rate limiting). Higher counts (`100,000+`) would require adding a cross-compiled MIPS32 binary.
5. **USB Filesystems & Power**: Compatible USB 2.0 drives (e.g., `SanDisk Cruzer Blade` `FAT32`) enumerate and mount cleanly, while NTFS/USB-Serial/USB-Printer lack kernel modules (`CONFIG_NTFS_FS`, `CONFIG_USB_SERIAL`, `CONFIG_USB_PRINTER` disabled) and high-draw USB 3.0 drives may need external power.
6. **Protected Bootloader (`mtd0`)**: Kernel/driver blocks reads on `mtd0` (`uboot`, 768 KiB) from Linux userspace.
