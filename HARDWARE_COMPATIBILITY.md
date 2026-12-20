# Hardware & Ecosystem Compatibility — Zyxel PMG5617-R20B

- **SoC**: Realtek RTL9607C (`rtk,9607c`, `Formosa`), MIPS32r2 **big-endian** (`mips`), 2 cores / 4 VPEs (`MIPS interAptiv V2.0`).
- **ABI & C Library**: O32 big-endian MIPS ELF, dynamic loader `/lib/ld-2.23.so` (`/lib/ld.so.1`), `glibc 2.23` (`/lib/libc-2.23.so`), `OpenSSL 1.0.2n` (`/lib/libcrypto.so.1.0.0`).
- **Entware / Cross-Compilation**: Compatible with **big-endian MIPS32 (`mips-k3.4` / `mips-linux-musl` static)** binaries installed under `/var/app/` or `/opt` (never overwriting `/lib/` or `/usr/lib/`). `mipsel` (little-endian) binaries will **not** run.
- **VPN Kernel Support**: `CONFIG_TUN=y`, `CONFIG_PPP=y`, `CONFIG_L2TP=y`, `CONFIG_XFRM=y` are built into Linux `4.4.140` (`/dev/net/tun` node requires `mknod /dev/net/tun c 10 200` if used). Kernel WireGuard (`wireguard.ko`) is unsupported without vendor kernel headers.
- **USB**: `usb1`–`usb4` (`EHCI 2.0`/`OHCI 1.1`), `CONFIG_USB_STORAGE=y` (`VFAT`, `EXFAT`, `EXT4`), and `CONFIG_USB_NET_DRIVERS=y` are built into the kernel. Verified with a `SanDisk Cruzer Blade` (`0781:5567`, `480 Mbps`) enumerating `/dev/sda` & `/dev/sda1` (`FAT32` auto-mounted under `/var/mnt/` via `/sbin/zhotplugd`; `/proc/realtek/usbport` reports `1` when attached and `0` when idle/empty).
