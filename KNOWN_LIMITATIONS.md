# Known Limitations

1. **Zyxel `mini_httpd 1.27` Behavior**:
   - Runs as `Uid: 0` even when `user=zyextend` is set in `httpd.conf` (strict CGI input allowlisting and zero `eval` compensate).
   - Segfaults on `GET /` when `index.html` exists in `/var/app/zyextend/www/`, so the SPA is served as `www/app.html` with `www/cgi-bin/indexmain.cgi` redirecting `/` (`302 /app.html`).
   - Blocks separate `.css`/`.js` files under `/var/app/` with `403`, so ZyExtend CSS and JS are bundled inside `www/app.html`.
   - Strips `Set-Cookie:` from CGI responses and omits `HTTP_ORIGIN`, so `ZYEXTEND_SID` cookies are set client-side (`Secure; SameSite=Lax`) and `HTTP_HOST` + `HTTP_REFERER` + body CSRF tokens are enforced.
2. **BusyBox `udhcpc` Crash**: BusyBox `v1.26.2` `udhcpc` segfaults (`SIGSEGV` in `libc-2.23.so`) on virtual repeater interfaces (`wlan0-vxd` / `wlan1-vxd`); ZyExtend attempts DHCP via `udhcpc.sh` when selected and automatically falls back to configured static upstream addressing (`192.168.1.250/24` -> gateway `192.168.1.1`) when `udhcpc` fails.
3. **USB Filesystems & Power**: Compatible USB 2.0 drives (e.g., `SanDisk Cruzer Blade` `FAT32`) enumerate and mount cleanly, while NTFS/USB-Serial/USB-Printer lack kernel modules (`CONFIG_NTFS_FS`, `CONFIG_USB_SERIAL`, `CONFIG_USB_PRINTER` disabled) and high-draw USB 3.0 drives may need external power.
4. **Protected Bootloader (`mtd0`)**: Kernel/driver blocks reads on `mtd0` (`uboot`, 768 KiB) from Linux userspace.
5. **24-Hour Soak Test Pending**: Validated on `v1.6.0` after clean-stock provisioning and reboot/security suites; a continuous 24-hour multi-client soak test is recommended before declaring long-term unmanned uptime.
