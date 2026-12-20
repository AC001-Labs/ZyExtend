"""Automated security & functional tests for ZyExtend Phase B."""

import http.cookiejar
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

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(
    urllib.request.HTTPSHandler(context=ctx),
    urllib.request.HTTPCookieProcessor(cj),
)


def req(path, data=None, headers=None):
    r = urllib.request.Request(BASE + path, data=data, headers=headers or {})
    try:
        resp = opener.open(r, timeout=10)
        return resp.status, resp.read().decode("utf-8", "replace"), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), dict(e.headers)


# 1. Index page loads (HTTP 200)
st, body, _ = req("/")
assert st == 200 and "ZyExtend" in body, f"root / failed: {st}"
print("PASS: GET / -> 200")

# 2. Unauthenticated API access blocked (HTTP 401)
for ep in ["/cgi-bin/status.cgi", "/cgi-bin/clients.cgi", "/cgi-bin/logs.cgi"]:
    st, _, _ = req(ep)
    assert st == 401, f"Expected 401 on {ep}, got {st}"
print("PASS: Unauthenticated endpoints -> 401")

# 3. Valid login
creds = urllib.parse.urlencode({"action": "login", "username": USER, "password": PASS}).encode()
st, body, hdrs = req("/cgi-bin/auth.cgi", data=creds)
assert st == 200, f"Login failed: {st} {body}"
d = json.loads(body)
assert d["authenticated"] is True and len(d["csrf"]) == 32 and len(d["sid"]) == 64
sid = d["sid"]
csrf = d["csrf"]
auth_h = {"Cookie": f"ZYEXTEND_SID={sid}"}
print("PASS: Login -> 200, 256-bit session token + CSRF")

# 4. Authenticated endpoints return real JSON
for ep in ["/cgi-bin/status.cgi", "/cgi-bin/clients.cgi", "/cgi-bin/logs.cgi"]:
    st, body, _ = req(ep, headers=auth_h)
    assert st == 200, f"{ep} failed: {st}"
    json.loads(body)
print("PASS: Authenticated status/clients/logs -> 200 JSON")

# 5. CSRF enforcement on diag.cgi
st, _, _ = req("/cgi-bin/diag.cgi", data=b"tool=ping&target=1.1.1.1", headers=auth_h)
assert st == 403, f"Expected 403 without CSRF, got {st}"
print("PASS: POST diag.cgi without CSRF -> 403")

# 6. Command injection prevention on diag.cgi
st, body, _ = req("/cgi-bin/diag.cgi", data=f"tool=ping&target=1.1.1.1%3Bid&csrf={csrf}".encode(), headers=auth_h)
assert st == 400, f"Expected 400 on injection, got {st} {body}"
print("PASS: Command injection rejected -> 400")

# 7. Valid diagnostic ping
st, body, _ = req("/cgi-bin/diag.cgi", data=f"tool=ping&target=1.1.1.1&csrf={csrf}".encode(), headers=auth_h)
assert st == 200 and "1.1.1.1" in json.loads(body)["output"], f"diag ping failed: {st} {body}"
print("PASS: Valid diag ping -> 200")

# 8. Logout invalidates session
st, _, _ = req("/cgi-bin/auth.cgi", data=f"action=logout&csrf={csrf}".encode(), headers=auth_h)
assert st == 200
st, _, _ = req("/cgi-bin/status.cgi", headers=auth_h)
assert st == 401, f"Expected 401 after logout, got {st}"
print("PASS: Logout invalidates session -> 401")

# 9. Rate limiting (5 bad logins -> 6th returns 429)
for i in range(5):
    st, _, _ = req("/cgi-bin/auth.cgi", data=b"action=login&username=admin&password=wrong")
    assert st == 401, f"Attempt {i+1} expected 401, got {st}"
st, _, _ = req("/cgi-bin/auth.cgi", data=b"action=login&username=admin&password=wrong")
assert st == 429, f"Expected 429 on 6th attempt, got {st}"
print("PASS: Rate limiting -> 429 after 5 failed attempts")
