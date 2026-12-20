#!/bin/sh
# Health check for AC001 Router Manager & Legacy Zyxel UI
# Usage: zyextend_healthcheck.sh <zyextend_port> <legacy_port>

AC_PORT="${1:-8443}"
LEG_PORT="${2:-443}"
lan_ip=$(ifconfig br0 2>/dev/null | awk '/inet addr:/{split($2,a,":"); print a[2]}')
[ -n "$lan_ip" ] || { echo "FAIL: no br0 IP"; exit 1; }

# 1. Check AC001 PID alive
[ -f /tmp/zyextend_httpd.pid ] && kill -0 "$(cat /tmp/zyextend_httpd.pid)" 2>/dev/null || {
    echo "FAIL: zyextend_httpd not running"
    exit 2
}

# 2. Check AC001 HTTPS response & app identity via openssl s_client
out=$(printf 'GET /app.html HTTP/1.0\r\nHost: %s:%s\r\n\r\n' "$lan_ip" "$AC_PORT" | \
    /usr/sbin/openssl s_client -quiet -connect "${lan_ip}:${AC_PORT}" 2>/dev/null | head -n 40)
echo "$out" | grep -qE 'ZyExtend|AC001 Router Manager' || {
    echo "FAIL: AC001 identity missing on ${lan_ip}:${AC_PORT}"
    exit 3
}

# 3. Check auth.cgi responds
auth_out=$(printf 'GET /cgi-bin/auth.cgi HTTP/1.0\r\nHost: %s:%s\r\n\r\n' "$lan_ip" "$AC_PORT" | \
    /usr/sbin/openssl s_client -quiet -connect "${lan_ip}:${AC_PORT}" 2>/dev/null)
echo "$auth_out" | grep -q '"authenticated":' || {
    echo "FAIL: auth.cgi unhealthy"
    exit 4
}

# 4. Check legacy Zyxel UI availability
leg_pid="/tmp/mini_httpd2.pid"
[ -f "$leg_pid" ] && kill -0 "$(cat "$leg_pid")" 2>/dev/null || {
    echo "WARN: legacy mini_httpd2 PID missing on port $LEG_PORT"
    exit 5
}

echo "OK: AC001 (${lan_ip}:${AC_PORT}) and Legacy (${lan_ip}:${LEG_PORT}) healthy"
exit 0
