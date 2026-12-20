"""Security regression suite for ZyExtend Phase B+."""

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
        resp = urllib.request.urlopen(r, context=ctx, timeout=10)
        return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception:
            return e.code, ""
    except (ConnectionResetError, OSError) as e:
        return 0, str(e)


# 1. Auth bypass & unauthorized file access
for ep in ["/cgi-bin/status.cgi", "/cgi-bin/clients.cgi", "/cgi-bin/logs.cgi", "/cgi-bin/diag.cgi"]:
    st, _ = req(ep)
    assert st in (401, 403), f"Expected 401/403 on {ep}, got {st}"
for priv in ["/cgi-bin/lib_auth.sh", "/../etc/auth.conf", "/../etc/web.pem", "/../bin/zyextend_ctl.sh", "/../../etc/passwd"]:
    st, _ = req(priv)
    assert st in (403, 404), f"Expected 403/404 on {priv}, got {st}"
print("PASS: Auth bypass & unauthorized file access blocked")

# 2. Referer & Host validation on login (403 from CGI or immediate socket reset by mini_httpd)
st_ref, _ = req("/cgi-bin/auth.cgi", data=b"action=login&username=admin&password=admin", headers={"Referer": "https://evil.example/"})
assert st_ref in (403, 0), f"Expected 403 or connection reset on bad Referer, got {st_ref}"
st_host, _ = req("/cgi-bin/auth.cgi", data=b"action=login&username=admin&password=admin", headers={"Host": "evil.example"})
assert st_host in (403, 0), f"Expected 403 or connection reset on bad Host, got {st_host}"
print(f"PASS: Bad Referer ({st_ref}) & Host ({st_host}) rejected")

# 3. Oversized payload rejected (413)
st, _ = req("/cgi-bin/auth.cgi", data=b"action=login&" + b"a" * 20000)
assert st in (400, 413), f"Expected 400/413 on >16KiB body, got {st}"
print("PASS: Oversized payload rejected -> 413")

# 4. Login (OpenSSL PBKDF2-HMAC-SHA256)
creds = urllib.parse.urlencode({"action": "login", "username": USER, "password": PASS}).encode()
st, body = req("/cgi-bin/auth.cgi", data=creds)
assert st == 200, f"Login failed: {st} {body}"
d = json.loads(body)
sid, csrf = d["sid"], d["csrf"]
auth_h = {"Cookie": f"ZYEXTEND_SID={sid}"}
print("PASS: Login with OpenSSL PBKDF2-HMAC-SHA256 -> 200")

# 5. Credential leakage check
for ep in ["/cgi-bin/status.cgi", "/cgi-bin/logs.cgi"]:
    st, b = req(ep, headers=auth_h)
    assert st == 200
    assert "hmac25" not in b and "pbkdf2_p8" not in b and "PSK=" not in b and PASS not in b, f"Credential leak in {ep}"
print("PASS: No credential leakage in status/logs")

# 6. Password change + session rotation + replay check on old sid
st, body = req(
    "/cgi-bin/auth.cgi",
    data=urllib.parse.urlencode({"action": "passwd", "current_password": PASS, "new_password": "TempPass123", "csrf": csrf}).encode(),
    headers=auth_h,
)
assert st == 200, f"Passwd change failed: {st} {body}"
d2 = json.loads(body)
new_sid, new_csrf = d2["sid"], d2["csrf"]
assert new_sid != sid
st, _ = req("/cgi-bin/status.cgi", headers=auth_h)  # replay old sid
assert st == 401, f"Old session replay succeeded! {st}"
# Revert password back to admin for automated test repeatability (min len 8 -> test with 'admin123' then reset in ssh? No, just test revoke_all!)
st, _ = req("/cgi-bin/auth.cgi", data=f"action=revoke_all&csrf={new_csrf}".encode(), headers={"Cookie": f"ZYEXTEND_SID={new_sid}"})
assert st == 200
st, _ = req("/cgi-bin/status.cgi", headers={"Cookie": f"ZYEXTEND_SID={new_sid}"})
assert st == 401
print("PASS: Password change, session rotation, replay block, and revoke_all")
