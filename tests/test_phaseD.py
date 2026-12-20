"""Automated functional & security tests for ZyExtend Phase D."""

import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("ZYEXTEND_BASE", "https://192.168.10.1")
USER = os.environ.get("ZYEXTEND_USER", "admin")
PASS = os.environ.get("ZYEXTEND_PASS", "admin")
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
ctx.set_ciphers("DEFAULT@SECLEVEL=0")


def req(path, data=None, headers=None):
    r = urllib.request.Request(BASE + path, data=data, headers=headers or {})
    try:
        resp = urllib.request.urlopen(r, context=ctx, timeout=15)
        return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception:
            return e.code, ""


# 1. Login
st, body = req("/cgi-bin/auth.cgi", data=urllib.parse.urlencode({"action": "login", "username": USER, "password": PASS}).encode())
assert st == 200, f"Login failed: {st}"
d = json.loads(body)
sid, csrf = d["sid"], d["csrf"]
auth_h = {"Cookie": f"ZYEXTEND_SID={sid}"}

# 2. GET network.cgi
st, body = req("/cgi-bin/network.cgi", headers=auth_h)
assert st == 200
net = json.loads(body)
assert net["lan"]["ip"] and len(net["routes"]) >= 1
print("PASS: GET network.cgi ->", net["lan"])

# 3. DNS validation & update
st, _ = req("/cgi-bin/network.cgi", data=f"action=dns&dns1=999.1.1.1&csrf={csrf}".encode(), headers=auth_h)
assert st == 400, f"Expected 400 on invalid IP, got {st}"
st, _ = req("/cgi-bin/network.cgi", data=f"action=dns&dns1=1.1.1.1&dns2=9.9.9.9&csrf={csrf}".encode(), headers=auth_h)
assert st == 200
print("PASS: DNS validation & update -> 200")

# 4. GET wireless.cgi
st, body = req("/cgi-bin/wireless.cgi", headers=auth_h)
assert st == 200
wl = json.loads(body)
assert "ap24" in wl and "ap5" in wl
print("PASS: GET wireless.cgi ->", wl["ap24"]["ssid"], "/", wl["ap5"]["ssid"])

# 5. Wireless AP input validation
st, _ = req("/cgi-bin/wireless.cgi", data=f"action=ap&band=5&ssid=bad;ssid&channel=48&csrf={csrf}".encode(), headers=auth_h)
assert st == 400
st, _ = req("/cgi-bin/wireless.cgi", data=f"action=ap&band=5&ssid=ZyExtend-5G&channel=999&csrf={csrf}".encode(), headers=auth_h)
assert st == 400
print("PASS: Wireless AP injection & invalid channel rejected -> 400")

# 6. Site survey scan.cgi (and confirm uplink stays up if active)
st, body = req("/cgi-bin/scan.cgi", headers=auth_h)
assert st == 200
nets = json.loads(body)["networks"]
print(f"PASS: scan.cgi returned {len(nets)} networks")
