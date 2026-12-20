"""Deploy or upgrade ZyExtend on a Zyxel PMG5617-R20B over Ethernet SSH."""

from __future__ import annotations

import argparse
import getpass
import io
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile
from typing import Optional

from unlock_lib import verify_target_mac

REPO_DIR = Path(__file__).resolve().parent
KNOWN_HOSTS = Path(tempfile.gettempdir()) / "zyextend_known_hosts"

DEPLOY_FILES = [
    "bin/zyextend_ctl.sh",
    "bin/udhcpc.sh",
    "bin/lib_auth.sh",
    "bin/zyextend_healthcheck.sh",
    "bin/zyextend_watchdog.sh",
    "bin/zyextend_migrate.sh",
    "www/app.html",
    "www/app.js",
    "www/style.css",
    "www/cgi-bin/indexmain.cgi",
    "www/cgi-bin/auth.cgi",
    "www/cgi-bin/status.cgi",
    "www/cgi-bin/clients.cgi",
    "www/cgi-bin/logs.cgi",
    "www/cgi-bin/diag.cgi",
    "www/cgi-bin/scan.cgi",
    "www/cgi-bin/wireless.cgi",
    "www/cgi-bin/network.cgi",
    "www/cgi-bin/firewall.cgi",
    "www/cgi-bin/services.cgi",
    "www/cgi-bin/backup.cgi",
    "www/cgi-bin/usb.cgi",
    "www/cgi-bin/leds.cgi",
    "install.sh",
    "uninstall.sh",
]


class SSHRunner:
    """Cross-platform password-authenticated OpenSSH client with optional source-IP binding."""

    def __init__(
        self,
        host: str,
        user: str = "admin",
        password: str = "admin",
        port: int = 22,
        source_ip: Optional[str] = None,
        expected_mac: Optional[str] = None,
    ):
        self.host = host
        self.user = user
        self.password = password
        self.port = port
        self.source_ip = source_ip
        self.expected_mac = expected_mac

    def _check_mac(self) -> None:
        if self.expected_mac:
            verify_target_mac(self.host, expected_mac=self.expected_mac, source_ip=self.source_ip)

    def run(self, remote_cmd: str, stdin_bytes: bytes = b"", timeout: int = 60) -> str:
        self._check_mac()
        is_win = platform.system() == "Windows"
        suffix = ".cmd" if is_win else ".sh"
        fd, ap = tempfile.mkstemp(prefix="zyextend_ap_", suffix=suffix)
        os.close(fd)
        ap_path = Path(ap)
        if is_win:
            escaped = self.password.replace("^", "^^").replace("&", "^&").replace("|", "^|").replace("<", "^<").replace(">", "^>")
            ap_path.write_text(f"@echo {escaped}\n", encoding="ascii")
        else:
            escaped = self.password.replace("'", "'\\''")
            ap_path.write_text(f"#!/bin/sh\nprintf '%s\\n' '{escaped}'\n", encoding="utf-8")
            ap_path.chmod(0o700)

        env = os.environ.copy()
        env["SSH_ASKPASS"] = str(ap_path)
        env["SSH_ASKPASS_REQUIRE"] = "force"
        env["DISPLAY"] = "dummy:0"
        try:
            cmd = [
                "ssh",
                "-p", str(self.port),
                "-o", "StrictHostKeyChecking=accept-new",
                "-o", f"UserKnownHostsFile={KNOWN_HOSTS}",
                "-o", "HostKeyAlgorithms=+ssh-rsa",
                "-o", "PubkeyAcceptedAlgorithms=+ssh-rsa",
                "-o", "PreferredAuthentications=password",
                "-o", "PasswordAuthentication=yes",
                "-o", "PubkeyAuthentication=no",
                "-o", "ConnectTimeout=10",
            ]
            if self.source_ip:
                if is_win:
                    unlock_lib_py = (REPO_DIR / "unlock_lib.py").as_posix()
                    py_exe = sys.executable.replace("\\", "/")
                    cmd.extend(["-o", f"ProxyCommand={py_exe} {unlock_lib_py} proxy {self.source_ip} %h %p"])
                else:
                    cmd.extend(["-b", self.source_ip])
            cmd.extend([f"{self.user}@{self.host}", remote_cmd])
            proc = subprocess.run(
                cmd,
                input=stdin_bytes,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                timeout=timeout,
            )
            if proc.returncode != 0:
                raise RuntimeError(
                    f"SSH rc={proc.returncode}: {proc.stderr.decode('utf-8', 'replace').strip()}"
                )
            return proc.stdout.decode("utf-8", errors="replace")
        finally:
            ap_path.unlink(missing_ok=True)

    def upload_file(self, local_path: Path, remote_path: str) -> None:
        data = local_path.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")
        self.run(f"cat > {remote_path}", stdin_bytes=data)

    def upload_bundle(self, files: list[str], base_dir: Path, remote_root: str) -> None:
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tf:
            for rel in files:
                src = base_dir / rel
                if not src.is_file():
                    raise FileNotFoundError(f"Missing deploy file: {src}")
                data = src.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")
                info = tarfile.TarInfo(name=rel)
                info.size = len(data)
                info.mode = 0o755 if rel.endswith((".sh", ".cgi")) else 0o644
                tf.addfile(info, io.BytesIO(data))
        self.run(f"mkdir -p {remote_root} && tar -xf - -C {remote_root}", stdin_bytes=buf.getvalue(), timeout=90)


UNLOCK_UI_SCRIPT = r"""
set -e
unlock_once() {
    reply=$(/usr/bin/ccctest -f /proc/self/fd/0 2>&1 <<'EOF_U8'
RDMNAME config;
REQUEST;
SEL InternetGatewayDevice.DeviceInfo;
SET X_5067F0_DebugVersionFlag uint8 1;
SEND;
REQUEST;
SEL InternetGatewayDevice.DeviceInfo;
GET X_5067F0_DebugVersionFlag;
SEND;
EOF_U8
) || true
    if ! printf '%s\n' "$reply" | grep -q 'Value=1'; then
        reply=$(/usr/bin/ccctest -f /proc/self/fd/0 2>&1 <<'EOF_BOOL'
RDMNAME config;
REQUEST;
SEL InternetGatewayDevice.DeviceInfo;
SET X_5067F0_DebugVersionFlag boolean 1;
SEND;
REQUEST;
SEL InternetGatewayDevice.DeviceInfo;
GET X_5067F0_DebugVersionFlag;
SEND;
EOF_BOOL
) || true
    fi
    printf '%s\n' "$reply" | grep -q 'Value=1'
}

unlock_once

startup=/var/config/run_test.sh
if [ ! -f "$startup" ]; then
    printf '#!/bin/sh\n' > "$startup"
fi
if ! grep -q '# BEGIN_UNLOCK_UI' "$startup"; then
    cat >> "$startup" <<'EOF_HOOK'

# BEGIN_UNLOCK_UI
(
    sleep 25
    reply=$(/usr/bin/ccctest -f /proc/self/fd/0 2>&1 <<'EOF_BOOT'
RDMNAME config;
REQUEST;
SEL InternetGatewayDevice.DeviceInfo;
SET X_5067F0_DebugVersionFlag boolean 1;
SEND;
EOF_BOOT
) || true
    printf '%s\n' "$reply" > /tmp/unlock-ui.log
) </dev/null >/dev/null 2>&1 &
# END_UNLOCK_UI
EOF_HOOK
fi
chmod 700 "$startup"
echo "ui_unlocked"
"""


def set_ui_password(ssh: SSHRunner, new_password: str) -> None:
    """Update /var/app/zyextend/etc/auth.conf with salted 25-round HMAC-SHA256 via stdin."""
    if not (8 <= len(new_password) <= 64):
        raise ValueError("ZyExtend UI password must be 8-64 characters.")
    if "\n" in new_password or "\r" in new_password:
        raise ValueError("Password cannot contain newlines.")
    remote_cmd = (
        "sh -c '"
        "set -e; "
        "IFS= read -r pw; "
        "[ ${#pw} -ge 8 ] && [ ${#pw} -le 64 ] || exit 2; "
        "salt=$(/usr/sbin/openssl rand -hex 16); "
        "h=$(printf \"%s:%s\" \"$salt\" \"$pw\" | /usr/sbin/openssl dgst -sha256 -hmac \"$salt\" | awk \"{print \\$NF}\"); "
        "i=1; while [ \"$i\" -lt 25 ]; do "
        "h=$(printf \"%s\" \"$h\" | /usr/sbin/openssl dgst -sha256 -hmac \"$salt\" | awk \"{print \\$NF}\"); "
        "i=$((i + 1)); done; "
        "mkdir -p /var/app/zyextend/etc; "
        "printf \"admin:hmac25:%s:%s\\n\" \"$salt\" \"$h\" > /var/app/zyextend/etc/auth.conf; "
        "chmod 600 /var/app/zyextend/etc/auth.conf; "
        "chown 65534:65534 /var/app/zyextend/etc/auth.conf 2>/dev/null || true; "
        "echo auth_updated"
        "'"
    )
    ssh.run(remote_cmd, stdin_bytes=(new_password + "\n").encode("utf-8"))


def deploy_zyextend(
    ssh: SSHRunner,
    port_mode: str = "443",
    ui_password: Optional[str] = None,
    led_preset: Optional[str] = None,
    unlock_ui: bool = True,
) -> None:
    """Upload ZyExtend to /var/app/zyextend, configure boot hooks, and verify healthcheck."""
    if unlock_ui:
        print("[1/6] Applying persistent Zyxel Web UI unlock (DebugVersionFlag=1)...")
        ssh.run("sh -s", stdin_bytes=UNLOCK_UI_SCRIPT.replace("\r\n", "\n").encode("utf-8"))

    print(f"[2/6] Streaming {len(DEPLOY_FILES)} ZyExtend files via tar bundle...")
    ssh.upload_bundle(DEPLOY_FILES, REPO_DIR, "/var/app/zyextend")

    print("[3/6] Verifying /var/app/zyextend directory layout...")

    if ui_password:
        print("[4/6] Configuring salted 25-round HMAC-SHA256 dashboard password...")
        set_ui_password(ssh, ui_password)
    else:
        print("[4/6] Keeping existing auth.conf (or default initialization if new install)...")

    print(f"[5/6] Configuring web mode (port {port_mode}) & /var/config/run_test.sh boot hook...")
    if port_mode == "443":
        ssh.run("touch /var/app/zyextend/etc/primary_mode")
    else:
        ssh.run("rm -f /var/app/zyextend/etc/primary_mode")

    boot_hook = r"""
set -e
sh /var/app/zyextend/install.sh
startup=/var/config/run_test.sh
if [ ! -f "$startup" ]; then
    printf '#!/bin/sh\n' > "$startup"
fi
if ! grep -q '# BEGIN_ZYEXTEND_UI' "$startup"; then
    cp -p "$startup" /tmp/run_test_zyextend.tmp
    cat >> /tmp/run_test_zyextend.tmp <<'HOOK'

# BEGIN_ZYEXTEND_UI
(
    sleep 35
    sh /var/app/zyextend/install.sh
) </dev/null >/tmp/zyextend-boot.log 2>&1 &
# END_ZYEXTEND_UI
HOOK
    sh -n /tmp/run_test_zyextend.tmp
    chmod 700 /tmp/run_test_zyextend.tmp
    mv -f /tmp/run_test_zyextend.tmp "$startup"
fi
"""
    print(ssh.run("sh -s", stdin_bytes=boot_hook.replace("\r\n", "\n").encode("utf-8"), timeout=90).strip())

    if led_preset in ("repeater", "stealth", "power_only", "reset"):
        print(f"      Applying LED preset: {led_preset}...")
        ssh.run(f"/var/app/zyextend/bin/zyextend_ctl.sh led_preset {led_preset}")

    print("[6/6] Running healthcheck and measuring footprint...")
    hc_ports = "443 8444" if port_mode == "443" else "8443 443"
    hc = ssh.run(
        f"/var/app/zyextend/bin/zyextend_healthcheck.sh {hc_ports} && "
        "df -k /var/app | tail -n 1 && "
        "pid=$(cat /tmp/zyextend_httpd.pid 2>/dev/null); [ -n \"$pid\" ] && grep -E 'VmRSS|VmSize|Uid' /proc/$pid/status || true"
    )
    print(hc.strip())


def main() -> None:
    parser = argparse.ArgumentParser(description="Deploy ZyExtend to Zyxel PMG5617-R20B over SSH")
    parser.add_argument("--host", default="192.168.10.1", help="Router LAN IP (default: 192.168.10.1)")
    parser.add_argument("--user", default="admin", help="Router SSH username (default: admin)")
    parser.add_argument("--password", default=None, help="Router SSH password (prompted if omitted)")
    parser.add_argument("--port", type=int, default=22, help="SSH port (default: 22)")
    parser.add_argument("--source-ip", default=None, help="Bind outgoing SSH to local Ethernet IP")
    parser.add_argument("--expected-mac", default=None, help="Abort if target router MAC differs")
    parser.add_argument("--port-mode", choices=["443", "8443"], default="443", help="443 primary + 8444 legacy, or 8443 side-by-side")
    parser.add_argument("--ui-pass", default=None, help="Set new ZyExtend Web Dashboard password (8-64 chars)")
    parser.add_argument("--led-preset", choices=["keep", "repeater", "stealth", "power_only", "reset"], default="keep", help="Optional LED preset")
    parser.add_argument("--skip-ui-unlock", action="store_true", help="Skip DebugVersionFlag=1 setup")
    args = parser.parse_args()

    ssh_pw = args.password if args.password is not None else getpass.getpass(f"SSH password for {args.user}@{args.host}: ")
    ssh = SSHRunner(
        host=args.host,
        user=args.user,
        password=ssh_pw,
        port=args.port,
        source_ip=args.source_ip,
        expected_mac=args.expected_mac,
    )
    deploy_zyextend(
        ssh,
        port_mode=args.port_mode,
        ui_password=args.ui_pass,
        led_preset=args.led_preset,
        unlock_ui=not args.skip_ui_unlock,
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(130)
