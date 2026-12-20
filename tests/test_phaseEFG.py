"""Automated tests for Phase E/F/G (Firewall, Port Forwarding, QoS tc HTB+SFQ, Services)."""

import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("ZYEXTEND_BASE", "https://192.168.10.1")
USER = os.environ.get("ZYEXTEND_USER", "admin")
PASS = os.environ.get("ZYEXTEND_PASS", "admin")
CLIENT_IP = os.environ.get("ZYEXTEND_CLIENT_IP", "192.168.10.100")
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
ctx.set_ciphers("DEFAULT@SECLEVEL=0")


def req(path, data=None, headers=None):
    r = urllib.request.Request(BASE + path, data=data, headers=headers or {})
    try:
        resp = urllib.request.urlopen(r, context=ctx, timeout=10)
        return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception:
            return e.code, ""


st, body = req("/cgi-bin/auth.cgi", data=urllib.parse.urlencode({"action": "login", "username": USER, "password": PASS}).encode())
assert st == 200
d = json.loads(body)
sid, csrf = d["sid"], d["csrf"]
auth_h = {"Cookie": f"ZYEXTEND_SID={sid}"}

# 1. Firewall GET & Port Forward add/clear
st, body = req("/cgi-bin/firewall.cgi", headers=auth_h)
assert st == 200
fw = json.loads(body)
assert fw["ip_forward"] == 1 and fw["uplink_rules"] >= 2
print("PASS: GET firewall.cgi ->", fw)

st, _ = req("/cgi-bin/firewall.cgi", data=f"action=portfwd_add&proto=tcp&ext_port=9090&int_ip={CLIENT_IP}&int_port=80&csrf={csrf}".encode(), headers=auth_h)
assert st == 200
st, body = req("/cgi-bin/firewall.cgi", headers=auth_h)
assert "9090" in json.dumps(json.loads(body)["port_forwards"])
st, _ = req("/cgi-bin/firewall.cgi", data=f"action=portfwd_clear&csrf={csrf}".encode(), headers=auth_h)
assert st == 200
print("PASS: Port forward add/verify/clear -> 200")

# 2. QoS HTB+SFQ set/verify/clear
st, body = req("/cgi-bin/services.cgi", headers=auth_h)
assert st == 200 and len(json.loads(body)["services"]) >= 5
st, _ = req("/cgi-bin/services.cgi", data=f"action=qos_set&rate_kbps=10000&csrf={csrf}".encode(), headers=auth_h)
assert st == 200
st, body = req("/cgi-bin/services.cgi", headers=auth_h)
assert "htb" in json.loads(body)["qos_vxd"].lower()
st, _ = req("/cgi-bin/services.cgi", data=f"action=qos_clear&csrf={csrf}".encode(), headers=auth_h)
assert st == 200
print("PASS: QoS HTB+SFQ set/verify/clear & services status -> 200")
