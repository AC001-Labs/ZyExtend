#!/bin/sh
set -e

APP_DIR="/var/app/zyextend"
WWW_DIR="$APP_DIR/www"
PORT="8443"

# Detect br0 LAN IP dynamically (never hardcode)
lan_ip=$(ifconfig br0 2>/dev/null | awk '/inet addr:/{split($2,a,":"); print a[2]}')
if [ -z "$lan_ip" ]; then
    echo "ERROR: Could not detect br0 IPv4 address" >&2
    exit 1
fi

# Ensure unprivileged zyextend user (UID/GID 65534) exists in ramfs /etc/passwd
if ! grep -q '^zyextend:' /etc/passwd 2>/dev/null; then
    echo 'zyextend:*:65534:65534:zyextend:/var/app/zyextend/www:/bin/false' >> /etc/passwd
fi

# Lock down IPv6 on wlan0-vxd (IPv4 is already locked down by # BEGIN_REPEATER)
ip6tables -D INPUT -i wlan0-vxd -m state --state RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || true
ip6tables -D INPUT -i wlan0-vxd -j DROP 2>/dev/null || true
ip6tables -I INPUT 1 -i wlan0-vxd -m state --state RELATED,ESTABLISHED -j ACCEPT
ip6tables -I INPUT 2 -i wlan0-vxd -j DROP

ip6tables -D FORWARD -i wlan0-vxd -m state --state RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || true
ip6tables -D FORWARD -i wlan0-vxd -j DROP 2>/dev/null || true
ip6tables -I FORWARD 1 -i wlan0-vxd -m state --state RELATED,ESTABLISHED -j ACCEPT
ip6tables -I FORWARD 2 -i wlan0-vxd -j DROP

# Initialize auth.conf (25-round iterated HMAC-SHA256, chmod 600) if missing or legacy
if [ ! -f "$APP_DIR/etc/auth.conf" ] || ! grep -q ':hmac25:' "$APP_DIR/etc/auth.conf" 2>/dev/null; then
    salt=$(/usr/sbin/openssl rand -hex 16)
    h=$(printf '%s:%s' "$salt" "admin" | /usr/sbin/openssl dgst -sha256 -hmac "$salt" | awk '{print $NF}')
    i=1
    while [ "$i" -lt 25 ]; do
        h=$(printf '%s' "$h" | /usr/sbin/openssl dgst -sha256 -hmac "$salt" | awk '{print $NF}')
        i=$((i + 1))
    done
    printf 'admin:hmac25:%s:%s\n' "$salt" "$h" > "$APP_DIR/etc/auth.conf"
    chmod 600 "$APP_DIR/etc/auth.conf"
    chown 65534:65534 "$APP_DIR/etc/auth.conf" 2>/dev/null || true
fi

# Reversible bind mount in stock Zyxel menu.json (preserve original)
STOCK_MENU="/usr/shared/web/cgi-bin/menu.json"
ZYEXTEND_MENU="$APP_DIR/etc/menu.json.zyextend"
if [ -f "$STOCK_MENU" ] && ! grep -q "zyextendManager" "$STOCK_MENU" 2>/dev/null; then
    awk -v url="https://${lan_ip}:${PORT}/" '
        /"disagnostic":/ { in_diag=1 }
        in_diag && /},/ {
            print
            print "            \"zyextendManager\": {"
            print "                \"title\": \"ZyExtend Router Manager\","
            print "                \"url\": \"" url "\""
            print "            },"
            in_diag=0
            next
        }
        { print }
    ' "$STOCK_MENU" > "$ZYEXTEND_MENU"
    mount -o bind "$ZYEXTEND_MENU" "$STOCK_MENU" 2>/dev/null || true
fi

# Permissions (read/exec for ac001, no world-writable; etc & bin outside www)
chown -R 65534:65534 "$APP_DIR/www"
chmod 700 "$APP_DIR/etc"
chmod 755 "$APP_DIR" "$APP_DIR/bin" "$WWW_DIR" "$WWW_DIR/cgi-bin"
chmod 755 "$APP_DIR/bin/zyextend_ctl.sh" "$APP_DIR/bin/udhcpc.sh" "$APP_DIR/bin/lib_auth.sh" "$APP_DIR/bin/zyextend_healthcheck.sh" "$APP_DIR/bin/zyextend_watchdog.sh" "$APP_DIR/bin/zyextend_migrate.sh"
rm -f "$WWW_DIR/index.html"
chmod 755 "$WWW_DIR/app.html"
chmod 755 "$WWW_DIR/cgi-bin/"*.cgi

# Copy TLS cert readable by ac001
cp -f /etc/mycert/web.pem "$APP_DIR/etc/web.pem"
chown 65534:65534 "$APP_DIR/etc/web.pem" 2>/dev/null || chmod 644 "$APP_DIR/etc/web.pem"
chmod 600 "$APP_DIR/etc/web.pem" 2>/dev/null || true

# Write mini_httpd config (no vhost -> mitigates CVE-2018-18778)
cat > "$APP_DIR/etc/httpd.conf" <<EOF
port=$PORT
host=$lan_ip
dir=$WWW_DIR
cgipat=cgi-bin/*
user=zyextend
pidfile=/tmp/zyextend_httpd.pid
logfile=/tmp/zyextend_httpd.log
ssl
certfile=$APP_DIR/etc/web.pem
EOF

# Stop any prior instance
if [ -f /tmp/zyextend_httpd.pid ]; then
    kill "$(cat /tmp/zyextend_httpd.pid)" 2>/dev/null || true
    rm -f /tmp/zyextend_httpd.pid
fi

# Start isolated HTTPS mini_httpd using configfile
/usr/bin/mini_httpd -C "$APP_DIR/etc/httpd.conf" &
sleep 1

if [ -f "$APP_DIR/etc/primary_mode" ]; then
    "$APP_DIR/bin/zyextend_migrate.sh" --apply
else
    echo "ZyExtend listening on https://${lan_ip}:${PORT}/"
fi
"$APP_DIR/bin/zyextend_ctl.sh" vxd_restore >/dev/null 2>&1 || true
"$APP_DIR/bin/zyextend_ctl.sh" led_apply_saved >/dev/null 2>&1 || true
if grep -q '^ADBLOCK_ENABLED=1' "$APP_DIR/etc/adblock.conf" 2>/dev/null; then
    cust=$(awk -F= '/^CUSTOM=/{print $2; exit}' "$APP_DIR/etc/adblock.conf" 2>/dev/null)
    "$APP_DIR/bin/zyextend_ctl.sh" adblock_set 1 "$cust" >/dev/null 2>&1 || true
fi

# Start bounded watchdog (healthcheck + uplink auto-reconnect & band failover)
if [ -f /tmp/zyextend_watchdog.pid ]; then
    kill "$(cat /tmp/zyextend_watchdog.pid)" 2>/dev/null || true
    rm -f /tmp/zyextend_watchdog.pid
fi
if [ -f "$APP_DIR/etc/primary_mode" ]; then
    "$APP_DIR/bin/zyextend_watchdog.sh" 443 8444 </dev/null >/dev/null 2>&1 &
else
    "$APP_DIR/bin/zyextend_watchdog.sh" 8443 443 </dev/null >/dev/null 2>&1 &
fi
echo $! > /tmp/zyextend_watchdog.pid
