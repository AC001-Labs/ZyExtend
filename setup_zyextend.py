"""ZyExtend One-Shot Installer & Setup Wizard for Zyxel PMG5617-R20B.

Handles:
  1. Prerequisite checks (Python 3.8+, OpenSSH, OpenSSL)
  2. Ethernet adapter source-IP binding & MAC verification (safe when Wi-Fi also uses 192.168.1.1)
  3. Timestamped stock encrypted + decrypted router backup
  4. Persistent LAN SSH + Web UI unlock (DebugVersionFlag=1) + optional LAN IP/DHCP change
  5. ZyExtend deployment (/var/app/zyextend/), salted HMAC-SHA256 password setup
  6. Optional HTTPS port 443 Primary migration (with Legacy Zyxel UI on :8444)
  7. Optional wireless repeater scan/configuration + LED preset + live verification
"""

from __future__ import annotations

import argparse
from datetime import datetime
import getpass
import http.client
import ipaddress
import json
from pathlib import Path
import platform
import shlex
import shutil
import ssl
import subprocess
import sys
import time
from typing import Optional
import urllib.error
import urllib.parse
import urllib.request

from deploy import SSHRunner, deploy_zyextend
from unlock_lib import (
    ZyxelStockClient,
    connect_bound,
    find_if_index_for_ip,
    find_openssl,
    find_source_ip_for_subnet,
    inspect_xml_device_info,
    list_local_ipv4_adapters,
    patch_xml_unlock_and_lan,
    probe_tcp,
    verify_target_mac,
)

REPO_DIR = Path(__file__).resolve().parent


class _BoundHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host, context=None, source_ip=None, if_index=None, **kwargs):
        super().__init__(host, context=context, **kwargs)
        self._source_ip = source_ip
        self._if_index = if_index

    def connect(self):
        t = self.timeout if isinstance(self.timeout, (int, float)) else 15.0
        raw_sock = connect_bound(
            self.host,
            self.port,
            timeout=t,
            source_ip=self._source_ip,
            if_index=self._if_index,
        )
        self.sock = self._context.wrap_socket(raw_sock, server_hostname=self.host)


class _BoundHTTPSHandler(urllib.request.HTTPSHandler):
    def __init__(self, context: ssl.SSLContext, source_ip: Optional[str] = None):
        super().__init__(context=context)
        self._source_ip = source_ip
        self._if_index = find_if_index_for_ip(source_ip)

    def https_open(self, req: urllib.request.Request):
        src = self._source_ip
        idx = self._if_index
        ctx = self._context
        return self.do_open(
            lambda host, **kw: _BoundHTTPSConnection(host, context=ctx, source_ip=src, if_index=idx, **kw),
            req,
        )


def prompt_str(label: str, default: Optional[str] = None) -> str:
    suffix = f" [{default}]" if default is not None else ""
    val = input(f"{label}{suffix}: ").strip()
    return val if val else (default or "")


def prompt_yes_no(label: str, default_yes: bool = True) -> bool:
    hint = "[Y/n]" if default_yes else "[y/N]"
    val = input(f"{label} {hint}: ").strip().lower()
    if not val:
        return default_yes
    return val in ("y", "yes")


def check_prerequisites() -> None:
    if sys.version_info < (3, 8):
        raise SystemExit("Python 3.8 or newer is required.")
    if not shutil.which("ssh"):
        raise SystemExit("OpenSSH client (`ssh`) not found in PATH.")
    openssl_bin = find_openssl()
    print(f"[OK] Prerequisites verified (Python {sys.version.split()[0]}, ssh, {openssl_bin})")


def choose_source_ip(current_ip: str, provided_source_ip: Optional[str]) -> Optional[str]:
    if provided_source_ip:
        return provided_source_ip
    adapters = list_local_ipv4_adapters()
    if not adapters:
        return None
    print("\nActive local network adapters:")
    for idx, a in enumerate(adapters, start=1):
        print(f"  {idx}) {a['ip']:<15}  {a['name']} ({a['desc']})")
    suggested = find_source_ip_for_subnet(current_ip)
    print("\nIf you have BOTH Wi-Fi and Ethernet active on 192.168.1.x, bind to Ethernet IP.")
    choice = prompt_str("Bind outgoing traffic to local IP (or adapter #; blank = auto)", suggested or "")
    if not choice:
        return None
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(adapters):
            return adapters[idx]["ip"]
        raise SystemExit("Invalid adapter selection.")
    ipaddress.IPv4Address(choice)
    return choice


def choose_lan_ip(current_ip: str) -> tuple[str, str, str]:
    print("\n--- Step 2: New Router LAN Gateway IP ---")
    print("Tip: Avoid 192.168.1.1 if your primary Airtel/ISP router or mobile hotspot uses it.")
    print("  1) 192.168.10.1  (Recommended — conflict-free private LAN)")
    print("  2) 192.168.2.1")
    print("  3) Custom IPv4 (e.g. 192.168.50.1)")
    print(f"  4) Keep current ({current_ip})")
    sel = prompt_str("Select option", "1")
    if sel == "1":
        new_ip = "192.168.10.1"
    elif sel == "2":
        new_ip = "192.168.2.1"
    elif sel == "3":
        raw = prompt_str("Enter new gateway IPv4 (or third octet 2-254 for 192.168.X.1)", "192.168.10.1")
        new_ip = f"192.168.{raw}.1" if raw.isdigit() and 2 <= int(raw) <= 254 else raw
    elif sel == "4":
        new_ip = current_ip
    else:
        raise SystemExit("Invalid LAN option.")
    ipaddress.IPv4Address(new_ip)
    prefix = ".".join(new_ip.split(".")[:3])
    dhcp_start = prompt_str("DHCP Pool Start", f"{prefix}.100")
    dhcp_end = prompt_str("DHCP Pool End", f"{prefix}.200")
    ipaddress.IPv4Address(dhcp_start)
    ipaddress.IPv4Address(dhcp_end)
    return new_ip, dhcp_start, dhcp_end


def prompt_new_ui_password() -> str:
    print("\n--- Step 3: Set ZyExtend Web Dashboard Password ---")
    print("Required: 8-64 characters (stored hashed on router with salted 25-round HMAC-SHA256).")
    while True:
        pw1 = getpass.getpass("New ZyExtend Dashboard Password: ")
        if not (8 <= len(pw1) <= 64):
            print("Password must be 8 to 64 characters.")
            continue
        pw2 = getpass.getpass("Confirm Password: ")
        if pw1 != pw2:
            print("Passwords do not match. Try again.")
            continue
        if pw1.lower() in ("admin", "password", "12345678"):
            if not prompt_yes_no("That password is weak. Use anyway?", default_yes=False):
                continue
        return pw1


def renew_windows_dhcp(adapter_name: Optional[str] = None) -> None:
    if platform.system() != "Windows":
        return
    cmd = ["ipconfig", "/renew"]
    if adapter_name:
        cmd.append(adapter_name)
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12)
    except subprocess.TimeoutExpired:
        pass


def wait_for_new_subnet_connectivity(
    old_ip: str,
    new_ip: str,
    port: int,
    initial_source_ip: Optional[str],
    adapter_name: Optional[str],
    non_interactive: bool,
) -> Optional[str]:
    print(f"\nWaiting for router reboot and {new_ip}:{port} availability...")
    time.sleep(22)
    renewed = False
    deadline = time.time() + 160
    while time.time() < deadline:
        if new_ip != old_ip and not renewed and platform.system() == "Windows":
            renew_windows_dhcp(adapter_name)
            renewed = True
        src = find_source_ip_for_subnet(new_ip, preferred_adapter=adapter_name) if initial_source_ip else None
        if (new_ip == old_ip or src is not None) and probe_tcp(new_ip, port, timeout=2.0, source_ip=src):
            return src
        if new_ip != old_ip and platform.system() == "Windows":
            renew_windows_dhcp(adapter_name)
        time.sleep(4)
    if not non_interactive:
        print(f"\nCould not automatically reach {new_ip}:{port} yet.")
        input("Ensure your Ethernet adapter renewed DHCP (ipconfig /renew) on the new subnet, then press Enter...")
        src = find_source_ip_for_subnet(new_ip, preferred_adapter=adapter_name) if initial_source_ip else None
        if probe_tcp(new_ip, port, timeout=3.0, source_ip=src):
            return src
    raise TimeoutError(f"Router {new_ip}:{port} did not become reachable after reboot.")


def parse_scan_lines(raw_5g: str, raw_24g: str) -> list[dict[str, str]]:
    """Parse Realtek /proc/wlanX/SS_Result text into compact sorted entries."""
    results: list[dict[str, str]] = []
    for band, raw in (("5", raw_5g), ("24", raw_24g)):
        cur: dict[str, str] = {}
        for line in raw.splitlines():
            s = line.strip()
            if s.startswith("====="):
                if cur.get("ssid"):
                    results.append(cur)
                cur = {"band": band}
            elif s.startswith("HwAddr:"):
                cur["bssid"] = s.split(":", 1)[1].strip()
            elif s.startswith("Channel:"):
                cur["ch"] = s.split(":", 1)[1].strip()
            elif s.startswith("SSID:"):
                cur["ssid"] = s.split(":", 1)[1].strip()
            elif s.startswith("RSSI:"):
                cur["rssi"] = s.split(":", 1)[1].strip()
            elif s.startswith("Encryption:"):
                cur["enc"] = s.split(":", 1)[1].strip()
        if cur.get("ssid"):
            results.append(cur)
    results.sort(key=lambda x: int(x.get("rssi", "0") or "0"), reverse=True)
    return results


def configure_repeater(
    ssh: SSHRunner,
    band: Optional[str],
    ssid: Optional[str],
    channel: Optional[int],
    passphrase: Optional[str],
    ip_mode: str,
    static_ip: Optional[str],
    static_gw: Optional[str],
    lan_ip: str,
    interactive: bool,
) -> None:
    if interactive and not ssid:
        print("\nScanning nearby 5 GHz and 2.4 GHz networks from router...")
        scan_out = ssh.run(
            "iwpriv wlan0 at_ss >/dev/null 2>&1; iwpriv wlan1 at_ss >/dev/null 2>&1; sleep 3; "
            "echo '---5G---'; cat /proc/wlan0/SS_Result 2>/dev/null; "
            "echo '---24G---'; cat /proc/wlan1/SS_Result 2>/dev/null",
            timeout=30,
        )
        p5, _, p24 = scan_out.partition("---24G---")
        p5 = p5.replace("---5G---", "")
        nets = parse_scan_lines(p5, p24)[:15]
        if nets:
            print("\n  #   Band   Ch   RSSI  Security  SSID")
            for i, n in enumerate(nets, start=1):
                blabel = "5 GHz " if n.get("band") == "5" else "2.4GHz"
                print(f"  {i:<2}) {blabel} {n.get('ch','?'):<4} {n.get('rssi','?'):<5} {n.get('enc','?'):<9} {n.get('ssid','')}")
            pick = prompt_str("Select network # (or leave blank to enter manually)", "")
            if pick.isdigit() and 1 <= int(pick) <= len(nets):
                chosen = nets[int(pick) - 1]
                ssid = chosen["ssid"]
                band = chosen["band"]
                channel = int(chosen["ch"])
        if not ssid:
            ssid = prompt_str("Upstream Wi-Fi SSID")
            band = prompt_str("Band (5 or 24)", band or "5")
            ch_default = "48" if band == "5" else "6"
            channel = int(prompt_str("Upstream Wi-Fi Channel", ch_default))
        if not passphrase:
            passphrase = getpass.getpass(f"Wi-Fi Password for '{ssid}' (8-63 chars): ")
        ip_mode = prompt_str("Upstream IP Mode (dhcp or static)", ip_mode or "dhcp").lower()

    if not ssid or not passphrase:
        raise RuntimeError("Upstream SSID and passphrase are required for repeater setup.")

    if channel is None:
        print(f"Looking up channel for '{ssid}' via router scan...")
        scan_out = ssh.run(
            "iwpriv wlan0 at_ss >/dev/null 2>&1; iwpriv wlan1 at_ss >/dev/null 2>&1; sleep 3; "
            "echo '---5G---'; cat /proc/wlan0/SS_Result 2>/dev/null; "
            "echo '---24G---'; cat /proc/wlan1/SS_Result 2>/dev/null",
            timeout=30,
        )
        p5, _, p24 = scan_out.partition("---24G---")
        p5 = p5.replace("---5G---", "")
        for n in parse_scan_lines(p5, p24):
            if n.get("ssid") == ssid and (band in (None, "auto") or n.get("band") == band):
                band = n["band"]
                channel = int(n["ch"])
                break
        if channel is None:
            raise RuntimeError(f"Could not detect channel for SSID '{ssid}'. Specify --uplink-channel explicitly.")

    if band in (None, "auto"):
        band = "24" if int(channel) <= 14 else "5"

    # Guard against same-/24 subnet collision between LAN br0 and upstream static fallback
    lan_prefix = ".".join(lan_ip.split(".")[:3])
    fallback_gw = static_gw or ("192.168.1.1" if lan_prefix != "192.168.1" else "192.168.0.1")
    fallback_ip = static_ip or f"{'.'.join(fallback_gw.split('.')[:3])}.250"

    print(f"Connecting repeater ({'5 GHz' if band == '5' else '2.4 GHz'}, ch {channel}, mode={ip_mode}) to '{ssid}'...")
    cmd = " ".join([
        "/var/app/zyextend/bin/zyextend_ctl.sh",
        "vxd_set",
        shlex.quote(str(band)),
        shlex.quote(ssid),
        shlex.quote(str(channel)),
        shlex.quote(passphrase),
        shlex.quote(ip_mode),
        shlex.quote(fallback_ip),
        shlex.quote(fallback_gw),
    ])
    out = ssh.run(cmd, timeout=45).strip()
    print(f"  Repeater result: {out}")

    prof_cmd = " ".join([
        "/var/app/zyextend/bin/zyextend_ctl.sh",
        "profile_save",
        "primary",
        shlex.quote(str(band)),
        shlex.quote(ssid),
        shlex.quote(str(channel)),
        shlex.quote(passphrase),
        shlex.quote(ip_mode),
        shlex.quote(fallback_ip),
        shlex.quote(fallback_gw),
        "10",
        "1",
    ])
    ssh.run(prof_cmd, timeout=20)


def verify_https_dashboard(
    lan_ip: str,
    port_mode: str,
    ui_pass: str,
    source_ip: Optional[str],
) -> None:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ctx.set_ciphers("DEFAULT@SECLEVEL=0")
    opener = urllib.request.build_opener(_BoundHTTPSHandler(ctx, source_ip=source_ip))

    base = f"https://{lan_ip}" if port_mode == "443" else f"https://{lan_ip}:8443"
    with opener.open(urllib.request.Request(base + "/"), timeout=10) as r:
        body = r.read().decode("utf-8", "replace")
        if r.status != 200 or "ZyExtend" not in body:
            raise RuntimeError(f"Dashboard check failed at {base}/ (status={r.status})")

    login_data = urllib.parse.urlencode({"action": "login", "username": "admin", "password": ui_pass}).encode()
    with opener.open(urllib.request.Request(base + "/cgi-bin/auth.cgi", data=login_data), timeout=10) as r:
        auth_res = json.loads(r.read().decode("utf-8"))
        if not auth_res.get("authenticated") or not auth_res.get("sid"):
            raise RuntimeError(f"HTTPS login verification failed: {auth_res}")

    if port_mode == "443":
        leg_url = f"https://{lan_ip}:8444/cgi-bin/login_advance.cgi"
        with opener.open(urllib.request.Request(leg_url), timeout=10) as r:
            if r.status != 200:
                raise RuntimeError(f"Legacy Zyxel UI check on :8444 returned {r.status}")

    print(f"[OK] Verified HTTPS dashboard ({base}/), authentication, and Legacy Zyxel UI.")


def main() -> None:
    parser = argparse.ArgumentParser(description="ZyExtend One-Shot Setup Wizard for Zyxel PMG5617-R20B")
    parser.add_argument("--non-interactive", action="store_true", help="Run without interactive prompts")
    parser.add_argument("--current-ip", default="192.168.1.1", help="Current Zyxel IP (default: 192.168.1.1)")
    parser.add_argument("--source-ip", default=None, help="Bind Ethernet adapter IP for all traffic")
    parser.add_argument("--expected-mac", default=None, help="Expected router MAC address safety guard")
    parser.add_argument("--stock-user", default="admin", help="Stock web/SSH username (default: admin)")
    parser.add_argument("--stock-pass", default=None, help="Stock web/SSH password")
    parser.add_argument("--new-lan-ip", default=None, help="New LAN IPv4 (e.g. 192.168.10.1)")
    parser.add_argument("--dhcp-start", default=None, help="New DHCP pool start")
    parser.add_argument("--dhcp-end", default=None, help="New DHCP pool end")
    parser.add_argument("--ui-pass", default=None, help="New ZyExtend web password (8-64 chars)")
    parser.add_argument("--port-mode", choices=["443", "8443"], default="443", help="443 primary + 8444 legacy, or 8443 side-by-side")
    parser.add_argument("--led-preset", choices=["keep", "repeater", "stealth", "power_only", "reset"], default="repeater", help="LED preset (default: repeater)")
    parser.add_argument("--uplink-ssid", default=None, help="Optional upstream repeater SSID")
    parser.add_argument("--uplink-pass", default=None, help="Optional upstream repeater password")
    parser.add_argument("--uplink-band", choices=["5", "24", "auto"], default="auto", help="Upstream band")
    parser.add_argument("--uplink-channel", type=int, default=None, help="Optional upstream channel")
    parser.add_argument("--uplink-ip-mode", choices=["dhcp", "static"], default="dhcp", help="Upstream IP mode")
    parser.add_argument("--uplink-static-ip", default=None, help="Fallback static IP on uplink")
    parser.add_argument("--uplink-static-gw", default=None, help="Fallback static gateway on uplink")
    args = parser.parse_args()

    interactive = not args.non_interactive
    print("=== ZyExtend One-Shot Setup Wizard (AC001 Labs) ===")
    check_prerequisites()

    current_ip = args.current_ip if not interactive else prompt_str("\n--- Step 1: Stock Router Connection ---\nCurrent Zyxel Router IP", args.current_ip)
    ipaddress.IPv4Address(current_ip)
    source_ip = choose_source_ip(current_ip, args.source_ip) if interactive else args.source_ip

    adapter_name = None
    if source_ip:
        for a in list_local_ipv4_adapters():
            if a["ip"] == source_ip:
                adapter_name = a["name"]
                break

    observed_mac = verify_target_mac(current_ip, expected_mac=args.expected_mac, source_ip=source_ip)
    if observed_mac:
        print(f"[OK] Target {current_ip} resolved MAC: {observed_mac}" + (f" (via {source_ip})" if source_ip else ""))
        if interactive and not args.expected_mac:
            if not prompt_yes_no("Confirm this MAC matches your Zyxel router?", default_yes=True):
                raise SystemExit("Aborted by user.")
    elif not probe_tcp(current_ip, 80, timeout=2.5, source_ip=source_ip) and not probe_tcp(current_ip, 22, timeout=2.5, source_ip=source_ip):
        raise SystemExit(f"Router {current_ip} is not reachable. Check Ethernet cable & adapter IP.")

    stock_user = args.stock_user if not interactive else prompt_str("Stock Web/SSH Username", args.stock_user)
    stock_pass = args.stock_pass if args.stock_pass is not None else (
        "admin" if not interactive else (getpass.getpass(f"Stock Web Password for '{stock_user}' [blank = admin]: ") or "admin")
    )

    if interactive:
        new_lan_ip, dhcp_start, dhcp_end = choose_lan_ip(current_ip)
        ui_pass = prompt_new_ui_password()
        port_mode = prompt_str("\n--- Step 4: Web Port Mode ---\nUse Port 443 Primary + Legacy 8444 (443) or Side-by-Side (8443)", args.port_mode)
        if port_mode not in ("443", "8443"):
            raise SystemExit("Port mode must be 443 or 8443.")
        led_preset = prompt_str("LED Preset (repeater / stealth / power_only / keep)", args.led_preset).lower()
        if led_preset not in ("keep", "repeater", "stealth", "power_only", "reset"):
            led_preset = "repeater"
        want_repeater = prompt_yes_no("\nConfigure wireless repeater uplink after ZyExtend deploys?", default_yes=True)
    else:
        new_lan_ip = args.new_lan_ip or current_ip
        prefix = ".".join(new_lan_ip.split(".")[:3])
        dhcp_start = args.dhcp_start or f"{prefix}.100"
        dhcp_end = args.dhcp_end or f"{prefix}.200"
        if not args.ui_pass:
            raise SystemExit("--ui-pass is required in --non-interactive mode.")
        ui_pass = args.ui_pass
        port_mode = args.port_mode
        led_preset = args.led_preset
        want_repeater = bool(args.uplink_ssid)

    # Backup & unlock XML / LAN IP if SSH is closed or LAN IP needs changing
    ssh_already_open = probe_tcp(current_ip, 22, timeout=1.5, source_ip=source_ip)
    legacy_already_moved = probe_tcp(current_ip, 8444, timeout=1.5, source_ip=source_ip)
    backup_dir = REPO_DIR / "backups" / datetime.now().strftime("backup-%Y%m%d-%H%M%S")

    if ssh_already_open and new_lan_ip == current_ip and legacy_already_moved:
        print("\n[Stage 1-2/5] Router already unlocked & migrated on target LAN IP; skipping stock XML restore.")
        active_src = source_ip
        observed_mac = observed_mac or verify_target_mac(current_ip, source_ip=source_ip)
    else:
        backup_dir.mkdir(parents=True, exist_ok=True)
        orig_cfg = backup_dir / "config-original.cfg"
        orig_xml = backup_dir / "config-original.xml"

        print(f"\n[Stage 1/5] Downloading stock backup to {backup_dir}...")
        stock = ZyxelStockClient(router_ip=current_ip, source_ip=source_ip)
        if not stock.login(stock_user, stock_pass):
            raise SystemExit("Stock web login failed. Check username/password.")
        stock.download_backup(orig_cfg)
        stock.decrypt_backup(orig_cfg, orig_xml)
        info = inspect_xml_device_info(orig_xml)
        print(f"[OK] Device: {info['model']} | Firmware: {info['software']} | Current LAN IP: {info['lan_ip']}")
        if info["model"] and "PMG5617-R20B" not in info["model"]:
            print(f"WARNING: Unexpected model '{info['model']}' (tested on PMG5617-R20B).")
            if interactive and not prompt_yes_no("Continue anyway?", default_yes=False):
                raise SystemExit("Aborted.")

        if not ssh_already_open or new_lan_ip != current_ip:
            print(f"\n[Stage 2/5] Patching LAN SSH + LAN IP ({new_lan_ip}, DHCP {dhcp_start}-{dhcp_end}) and rebooting...")
            edited_xml = backup_dir / "config-zyextend-unlock.xml"
            edited_cfg = backup_dir / "config-zyextend-unlock.cfg"
            patch_xml_unlock_and_lan(
                orig_xml,
                edited_xml,
                username=stock_user,
                new_lan_ip=new_lan_ip,
                dhcp_start=dhcp_start,
                dhcp_end=dhcp_end,
            )
            stock.encrypt_config(edited_xml, edited_cfg)
            stock.login(stock_user, stock_pass)
            stock.restore_backup(edited_cfg)
            active_src = wait_for_new_subnet_connectivity(
                old_ip=current_ip,
                new_ip=new_lan_ip,
                port=22,
                initial_source_ip=source_ip,
                adapter_name=adapter_name,
                non_interactive=not interactive,
            )
        else:
            print("\n[Stage 2/5] SSH already open and LAN IP unchanged; proceeding directly.")
            active_src = source_ip

    target_ip = new_lan_ip
    ssh = SSHRunner(
        host=target_ip,
        user=stock_user,
        password=stock_pass,
        source_ip=active_src,
        expected_mac=observed_mac or args.expected_mac,
    )

    print(f"\n[Stage 3/5] Unlocking UI persistently & deploying ZyExtend to {target_ip}...")
    deploy_zyextend(
        ssh,
        port_mode=port_mode,
        ui_password=ui_pass,
        led_preset=None if want_repeater else led_preset,
        unlock_ui=True,
    )

    if want_repeater:
        print("\n[Stage 4/5] Configuring Wireless Repeater Uplink...")
        configure_repeater(
            ssh=ssh,
            band=args.uplink_band,
            ssid=args.uplink_ssid,
            channel=args.uplink_channel,
            passphrase=args.uplink_pass,
            ip_mode=args.uplink_ip_mode,
            static_ip=args.uplink_static_ip,
            static_gw=args.uplink_static_gw,
            lan_ip=target_ip,
            interactive=interactive,
        )
        if led_preset in ("repeater", "stealth", "power_only", "reset"):
            print(f"      Applying LED preset: {led_preset}...")
            ssh.run(f"/var/app/zyextend/bin/zyextend_ctl.sh led_preset {led_preset}")
    else:
        print("\n[Stage 4/5] Skipping wireless repeater setup (configure anytime in ZyExtend -> Wireless).")

    print("\n[Stage 5/5] Verifying live HTTPS dashboard & authentication...")
    verify_https_dashboard(target_ip, port_mode, ui_pass, source_ip=active_src)

    url = f"https://{target_ip}/" if port_mode == "443" else f"https://{target_ip}:8443/"
    print("\n" + "=" * 60)
    print("ZyExtend Setup Complete!")
    print(f"  ZyExtend Dashboard : {url}")
    if port_mode == "443":
        print(f"  Legacy Zyxel UI    : https://{target_ip}:8444/")
    print(f"  Dashboard Login    : admin / <your chosen ZyExtend password>")
    print(f"  Root SSH Access    : ssh -o HostKeyAlgorithms=+ssh-rsa {stock_user}@{target_ip}")
    print(f"  Stock Backup Saved : {backup_dir}")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSetup cancelled.")
        sys.exit(130)
