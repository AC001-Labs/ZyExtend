# Known Limitations

1. **Zyxel `mini_httpd 1.27` Behavior**:
   - Runs as `Uid: 0` even when `user=zyextend` is set in `httpd.conf`.
   - Strips `Set-Cookie:` from CGI responses and omits `HTTP_ORIGIN`, so session cookies are set client-side (`Secure; SameSite=Strict`) and `HTTP_HOST` + `HTTP_REFERER` + body CSRF tokens are enforced.
   - Blocks `.css`/`.js` static files in `/var/app/` with `403`, so CSS and JS are inlined into `index.html`.
2. **BusyBox `udhcpc` Crash**: `udhcpc` segfaults (`SIGSEGV` in `libc-2.23.so`) on `wlan0-vxd`; static IP (`192.168.1.250/24`) is used for the wireless uplink.
3. **USB Enumeration**: `usb1`–`usb4` root hubs exist, but physical USB pen-drive insertion did not enumerate (`/proc/realtek/usbport=0`, likely VBUS 5V disabled in hardware/board config).
4. **Protected Bootloader (`mtd0`)**: Kernel/driver blocks reads on `mtd0` (`uboot`, 768 KiB) from Linux userspace.
5. **24-Hour Soak Test Pending**: Tagged `v1.0.0-rc`; a 24-hour continuous stability soak is required before promoting to `v1.0.0`.
