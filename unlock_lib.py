"""Stock Zyxel PMG5617-R20B backup, decrypt/encrypt, XML unlock, and Ethernet-binding helpers.

Builds upon open-source backup crypto research from sanidhyy/unlock-airtel-router
with added source-IP + Windows IP_UNICAST_IF Ethernet binding, ARP MAC verification,
auto-detected OpenSSL paths, and one-reboot LAN subnet + SSH + UI unlock support.
"""

from __future__ import annotations

import hashlib
import http.client
import http.cookiejar
import ipaddress
import os
from pathlib import Path
import platform
import re
import select
import shutil
import socket
import subprocess
import sys
import threading
import time
from typing import Optional
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

STOCK_CFG_KEY = "EwhJaD44DfprDOs7OXx9jzAtLg5PKtD8"
WIN_IP_UNICAST_IF = 31


def find_openssl() -> str:
    """Locate openssl executable across PATH and common Windows install locations."""
    found = shutil.which("openssl")
    if found:
        return found
    candidates = [
        r"C:\Program Files\Git\usr\bin\openssl.exe",
        r"C:\Program Files\Git\mingw64\bin\openssl.exe",
        r"C:\Program Files (x86)\Git\usr\bin\openssl.exe",
        r"C:\Program Files\OpenSSL-Win64\bin\openssl.exe",
        r"C:\Program Files\OpenSSL\bin\openssl.exe",
        "/usr/bin/openssl",
        "/usr/local/bin/openssl",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    raise FileNotFoundError(
        "OpenSSL binary not found. Install Git for Windows or OpenSSL and retry."
    )


def normalize_mac(mac: str) -> str:
    """Normalize MAC address to uppercase colon-separated AA:BB:CC:DD:EE:FF."""
    cleaned = re.sub(r"[^0-9a-fA-F]", "", mac or "")
    if len(cleaned) != 12:
        return ""
    return ":".join(cleaned[i : i + 2].upper() for i in range(0, 12, 2))


def list_local_ipv4_adapters() -> list[dict[str, str]]:
    """Return local active non-loopback IPv4 interface details including if_index."""
    adapters: list[dict[str, str]] = []
    if platform.system() == "Windows":
        ps_cmd = (
            "Get-NetIPAddress -AddressFamily IPv4 | "
            "Where-Object { $_.IPAddress -ne '127.0.0.1' -and $_.PrefixOrigin -ne 'WellKnown' } | "
            "ForEach-Object { $a = Get-NetAdapter -InterfaceIndex $_.InterfaceIndex -ErrorAction SilentlyContinue; "
            "if ($a -and $a.Status -eq 'Up') { Write-Output ($_.IPAddress + '|' + $_.PrefixLength + '|' + $_.InterfaceIndex + '|' + $a.Name + '|' + $a.InterfaceDescription) } }"
        )
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                parts = line.strip().split("|")
                if len(parts) >= 5:
                    adapters.append(
                        {
                            "ip": parts[0],
                            "prefix": parts[1],
                            "if_index": parts[2],
                            "name": parts[3],
                            "desc": parts[4],
                        }
                    )
            return adapters
    else:
        res = subprocess.run(["ip", "-o", "-4", "addr", "show", "up"], capture_output=True, text=True)
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                m = re.search(r"^(\d+):\s+(\S+)\s+inet\s+(\d+\.\d+\.\d+\.\d+)/(\d+)", line)
                if m and m.group(3) != "127.0.0.1":
                    adapters.append(
                        {"ip": m.group(3), "prefix": m.group(4), "if_index": m.group(1), "name": m.group(2), "desc": m.group(2)}
                    )
    return adapters


def find_if_index_for_ip(source_ip: Optional[str]) -> Optional[int]:
    """Resolve OS interface index matching local source_ip."""
    if not source_ip:
        return None
    for a in list_local_ipv4_adapters():
        if a["ip"] == source_ip and a.get("if_index", "").isdigit():
            return int(a["if_index"])
    return None


def find_source_ip_for_subnet(target_ip: str, preferred_adapter: Optional[str] = None) -> Optional[str]:
    """Find a local adapter IPv4 in the same /24 subnet as target_ip (preferring Ethernet)."""
    target_net = ipaddress.IPv4Network(f"{target_ip}/24", strict=False)
    adapters = list_local_ipv4_adapters()
    matches = [a for a in adapters if ipaddress.IPv4Address(a["ip"]) in target_net]
    if not matches:
        return None
    if preferred_adapter:
        for a in matches:
            if preferred_adapter.lower() in (a["name"] + " " + a["desc"]).lower():
                return a["ip"]
    for a in matches:
        if "ethernet" in (a["name"] + " " + a["desc"]).lower() or a["name"].startswith(("eth", "en")):
            return a["ip"]
    return matches[0]["ip"]


def connect_bound(
    host: str,
    port: int,
    timeout: float = 10.0,
    source_ip: Optional[str] = None,
    if_index: Optional[int] = None,
) -> socket.socket:
    """Create TCP socket bound strictly to source_ip (and Windows IP_UNICAST_IF)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if platform.system() == "Windows" and source_ip:
            idx = if_index if if_index is not None else find_if_index_for_ip(source_ip)
            if idx is not None:
                sock.setsockopt(socket.IPPROTO_IP, WIN_IP_UNICAST_IF, socket.htonl(idx))
        if source_ip:
            sock.bind((source_ip, 0))
        sock.settimeout(timeout)
        sock.connect((host, port))
        sock.settimeout(None)
        return sock
    except Exception:
        sock.close()
        raise


def probe_tcp(host: str, port: int, timeout: float = 2.0, source_ip: Optional[str] = None) -> bool:
    """Check whether host:port accepts TCP connections on the bound interface."""
    try:
        with connect_bound(host, port, timeout=timeout, source_ip=source_ip):
            return True
    except OSError:
        return False


def get_arp_mac(target_ip: str, source_ip: Optional[str] = None) -> str:
    """Trigger ARP resolution and return normalized MAC for target_ip scoped to source_ip."""
    probe_tcp(target_ip, 80, timeout=1.5, source_ip=source_ip)
    if platform.system() == "Windows":
        if source_ip:
            cmd = ["arp", "-a", "-N", source_ip]
        else:
            cmd = ["arp", "-a", target_ip]
        res = subprocess.run(cmd, capture_output=True, text=True)
        for line in res.stdout.splitlines():
            parts = line.split()
            if parts and parts[0] == target_ip:
                m = re.search(r"([0-9a-fA-F]{2}(?:-[0-9a-fA-F]{2}){5})", line)
                if m:
                    return normalize_mac(m.group(1))
    else:
        res = subprocess.run(["ip", "neigh", "show", target_ip], capture_output=True, text=True)
        m = re.search(r"lladdr\s+([0-9a-fA-F:]{17})", res.stdout)
        if m:
            return normalize_mac(m.group(1))
        res2 = subprocess.run(["arp", "-n", target_ip], capture_output=True, text=True)
        m2 = re.search(r"([0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5})", res2.stdout)
        if m2:
            return normalize_mac(m2.group(1))
    return ""


def verify_target_mac(
    target_ip: str,
    expected_mac: Optional[str] = None,
    source_ip: Optional[str] = None,
) -> str:
    """Verify router ARP MAC matches expected_mac if provided; returns observed MAC."""
    mac = get_arp_mac(target_ip, source_ip=source_ip)
    if expected_mac:
        exp = normalize_mac(expected_mac)
        if not mac:
            raise RuntimeError(
                f"Could not resolve MAC address for {target_ip}"
                + (f" on interface {source_ip}" if source_ip else "")
            )
        if mac != exp:
            raise RuntimeError(
                f"Target MAC mismatch for {target_ip}: expected {exp}, observed {mac}. "
                "Aborting to prevent modifying the wrong router."
            )
    return mac


class _BoundHTTPConnection(http.client.HTTPConnection):
    def __init__(self, host, source_ip=None, if_index=None, **kwargs):
        super().__init__(host, **kwargs)
        self._source_ip = source_ip
        self._if_index = if_index

    def connect(self):
        t = self.timeout if isinstance(self.timeout, (int, float)) else 15.0
        self.sock = connect_bound(
            self.host,
            self.port,
            timeout=t,
            source_ip=self._source_ip,
            if_index=self._if_index,
        )


class BoundHTTPHandler(urllib.request.HTTPHandler):
    """HTTPHandler binding sockets strictly to source_ip + IP_UNICAST_IF."""

    def __init__(self, source_ip: Optional[str] = None):
        super().__init__()
        self._source_ip = source_ip
        self._if_index = find_if_index_for_ip(source_ip)

    def http_open(self, req: urllib.request.Request):
        src = self._source_ip
        idx = self._if_index
        return self.do_open(
            lambda host, **kw: _BoundHTTPConnection(host, source_ip=src, if_index=idx, **kw),
            req,
        )


class ZyxelStockClient:
    """Authenticated HTTP client for stock Zyxel PMG5617-R20B backup/restore CGI."""

    def __init__(self, router_ip: str = "192.168.1.1", source_ip: Optional[str] = None):
        self.router_ip = router_ip.strip()
        self.base_url = f"http://{self.router_ip}"
        self.source_ip = source_ip
        self.openssl = find_openssl()
        self.cookie_jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            BoundHTTPHandler(source_ip),
            urllib.request.HTTPCookieProcessor(self.cookie_jar),
        )

    def _request(self, path: str, data: Optional[dict | bytes] = None, headers: Optional[dict] = None, timeout: int = 20) -> bytes:
        hdrs = dict(headers or {})
        payload = urllib.parse.urlencode(data).encode("utf-8") if isinstance(data, dict) else data
        req = urllib.request.Request(f"{self.base_url}{path}", data=payload, headers=hdrs)
        with self.opener.open(req, timeout=timeout) as resp:
            return resp.read()

    def login(self, username: str, password: str) -> bool:
        self.cookie_jar.clear()
        page = self._request("/cgi-bin/login_advance.cgi").decode("utf-8", errors="ignore")
        m = re.search(r"var sid = '([^']+)'", page)
        if not m:
            raise RuntimeError("Could not extract login SID from /cgi-bin/login_advance.cgi")
        sid = m.group(1)
        encoded_pw = urllib.parse.quote(password, safe="!'()*")
        encoded_pw = re.sub(r"%[0-9A-F]{2}", lambda x: x.group(0).lower(), encoded_pw)
        pw_hash = hashlib.md5(f"{encoded_pw}:{sid}".encode("latin-1")).hexdigest()
        self._request(
            "/cgi-bin/login_advance.cgi",
            data={
                "Loginuser": username,
                "LoginPasswordValue": pw_hash,
                "LoginSidValue": sid,
                "submitValue": "1",
            },
        )
        return any(c.name == "COOKIE_SESSION_KEY" and c.value for c in self.cookie_jar)

    def download_backup(self, output_cfg: Path) -> None:
        hdrs = {"Referer": f"{self.base_url}/cgi-bin/backupRestore.cgi"}
        self._request("/cgi-bin/backupRestore.cgi", data={"configFilter": "1"}, headers=hdrs)
        data = self._request("/romfile.cfg", headers=hdrs)
        if not data.startswith(b"Salted__"):
            raise RuntimeError("Downloaded /romfile.cfg is not encrypted ('Salted__' missing).")
        output_cfg.write_bytes(data)

    def decrypt_backup(self, input_cfg: Path, output_xml: Path) -> None:
        res = subprocess.run(
            [
                self.openssl, "aes-256-cbc", "-md", "MD5", "-k", STOCK_CFG_KEY,
                "-d", "-in", str(input_cfg), "-out", str(output_xml),
            ],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0 and "bad decrypt" in res.stderr:
            raise RuntimeError("OpenSSL decryption failed (bad decrypt).")
        text = output_xml.read_text(encoding="utf-8", errors="replace")
        if not text.lstrip().startswith("<?xml"):
            raise RuntimeError("Decrypted backup is not valid XML.")

    def encrypt_config(self, input_xml: Path, output_cfg: Path) -> None:
        res = subprocess.run(
            [
                self.openssl, "aes-256-cbc", "-md", "MD5", "-k", STOCK_CFG_KEY,
                "-e", "-in", str(input_xml), "-out", str(output_cfg),
            ],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"OpenSSL encryption failed: {res.stderr.strip()}")
        if not output_cfg.read_bytes().startswith(b"Salted__"):
            raise RuntimeError("Encrypted config file invalid.")

    def restore_backup(self, config_cfg: Path) -> None:
        file_data = config_cfg.read_bytes()
        if not file_data.startswith(b"Salted__"):
            raise RuntimeError("Refusing to restore unencrypted configuration file.")
        boundary = "----ZyExtendBoundary" + os.urandom(12).hex()
        body = b"\r\n".join([
            f"--{boundary}".encode(),
            b'Content-Disposition: form-data; name="tools_FW_UploadFile"; filename="config.cfg"',
            b"Content-Type: application/octet-stream",
            b"",
            file_data,
            f"--{boundary}".encode(),
            b'Content-Disposition: form-data; name="postflag"',
            b"",
            b"1",
            f"--{boundary}--".encode(),
            b"",
        ])
        headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Referer": f"{self.base_url}/cgi-bin/backupRestore.cgi",
        }
        try:
            self._request("/cgi-bin/backupRestore.cgi", data=body, headers=headers, timeout=30)
        except (urllib.error.URLError, ConnectionResetError, OSError):
            pass


def _set_xml_value(parent: ET.Element, name: str, value: str, **attrs: str) -> None:
    node = parent.find(name)
    if node is None:
        node = ET.SubElement(parent, name, PARAMETER="configured", **attrs)
    node.text = value


def inspect_xml_device_info(xml_path: Path) -> dict[str, str]:
    """Read ModelName and SoftwareVersion from decrypted TR-069 XML."""
    root = ET.parse(xml_path).getroot()
    di = root.find("DeviceInfo")
    model = (di.findtext("ModelName", "") if di is not None else "").strip()
    if not model:
        model = (root.findtext("X_5067F0_UPnP/Name", "") or "").strip()
    sw = (di.findtext("SoftwareVersion", "") if di is not None else "").strip()
    return {
        "model": model or "Zyxel PMG5617-R20B",
        "software": sw or "TR-069 XML",
        "lan_ip": (root.findtext("LANDevice/i1/LANHostConfigManagement/IPInterface/i1/IPInterfaceIPAddress", "") or "").strip(),
    }


def patch_xml_unlock_and_lan(
    xml_in: Path,
    xml_out: Path,
    username: str,
    new_lan_ip: Optional[str] = None,
    dhcp_start: Optional[str] = None,
    dhcp_end: Optional[str] = None,
    ssh_port: int = 22,
) -> None:
    """Enable Level-0 LAN SSH and optionally renumber LAN IP & DHCP pool in TR-069 XML."""
    tree = ET.parse(xml_in)
    root = tree.getroot()

    account = next(
        (
            entry
            for entry in root.findall("X_5067F0_Ext/LoginPrivilegeMgmt/*")
            if entry.findtext("UserName") == username
        ),
        None,
    )
    remote = root.find("X_5067F0_RemoteMGMT")
    ssh = root.find("X_5067F0_RemoteMGMT/SSH")
    if account is None or remote is None or ssh is None:
        raise RuntimeError("Expected Zyxel LoginPrivilegeMgmt or X_5067F0_RemoteMGMT/SSH XML nodes missing.")

    _set_xml_value(account, "UserLevel", "0", TYPE="uint8", MIN="0", MAX="2")
    _set_xml_value(remote, "Enable", "1", TYPE="boolean")
    _set_xml_value(ssh, "Interface", "LAN", TYPE="string", LENGTH="64")
    _set_xml_value(ssh, "Port", str(ssh_port), TYPE="uint32", MIN="0", MAX="4294967295")

    if new_lan_ip:
        ipaddress.IPv4Address(new_lan_ip)
        lan = root.find("LANDevice/i1/LANHostConfigManagement")
        br0 = root.find("LANDevice/i1/LANHostConfigManagement/IPInterface/i1")
        if lan is None or br0 is None:
            raise RuntimeError("Expected LANHostConfigManagement/IPInterface/i1 XML node missing.")
        _set_xml_value(lan, "IPRouters", new_lan_ip, EXTATTR="0x0800", TYPE="string", LENGTH="64")
        _set_xml_value(lan, "DNSServers", new_lan_ip, EXTATTR="0x0800", TYPE="string", LENGTH="64")
        _set_xml_value(lan, "SubnetMask", "255.255.255.0", EXTATTR="0x0800", TYPE="string", LENGTH="16")
        _set_xml_value(br0, "IPInterfaceIPAddress", new_lan_ip, TYPE="string", LENGTH="16")
        _set_xml_value(br0, "IPInterfaceSubnetMask", "255.255.255.0", TYPE="string", LENGTH="16")
        if dhcp_start:
            ipaddress.IPv4Address(dhcp_start)
            _set_xml_value(lan, "MinAddress", dhcp_start, EXTATTR="0x0800", TYPE="string", LENGTH="16")
        if dhcp_end:
            ipaddress.IPv4Address(dhcp_end)
            _set_xml_value(lan, "MaxAddress", dhcp_end, EXTATTR="0x0800", TYPE="string", LENGTH="16")

    tree.write(xml_out, encoding="UTF-8", xml_declaration=True, short_empty_elements=False)


def wait_for_port_down_then_up(
    host: str,
    port: int,
    new_host: Optional[str] = None,
    source_ip: Optional[str] = None,
    new_source_ip_fn=None,
    timeout: int = 150,
) -> Optional[str]:
    """Wait for router reboot: short grace pause, then poll target IP:port until reachable."""
    time.sleep(20)
    deadline = time.time() + timeout
    check_host = new_host or host
    while time.time() < deadline:
        cur_src = new_source_ip_fn() if new_source_ip_fn else source_ip
        if probe_tcp(check_host, port, timeout=2.0, source_ip=cur_src):
            return cur_src
        time.sleep(3)
    raise TimeoutError(f"Timed out waiting for {check_host}:{port} after router reboot.")


def run_ssh_stdio_proxy(source_ip: str, host: str, port: int) -> None:
    """Bidirectional stdin/stdout TCP relay bound strictly to source_ip for SSH ProxyCommand."""
    if platform.system() == "Windows":
        import msvcrt
        msvcrt.setmode(sys.stdin.fileno(), os.O_BINARY)
        msvcrt.setmode(sys.stdout.fileno(), os.O_BINARY)

    sock = connect_bound(host, port, timeout=10.0, source_ip=source_ip)

    def sock_to_stdout():
        try:
            while True:
                data = sock.recv(65536)
                if not data:
                    break
                os.write(sys.stdout.fileno(), data)
        except OSError:
            pass
        finally:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    t = threading.Thread(target=sock_to_stdout, daemon=True)
    t.start()
    try:
        while True:
            data = os.read(sys.stdin.fileno(), 65536)
            if not data:
                break
            sock.sendall(data)
    except OSError:
        pass
    finally:
        sock.close()


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "proxy":
        run_ssh_stdio_proxy(sys.argv[2], sys.argv[3], int(sys.argv[4]))
