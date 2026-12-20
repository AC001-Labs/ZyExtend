#!/bin/sh
# Transactional Primary UI Migration Script (Ports 80/443 <-> 8444)
# Note: hachi supervises /etc/mini_httpd1.conf and /etc/mini_httpd2.conf.
# Bind-mounting relocated configs prevents hachi from reclaiming 80/443.

set -e
APP_DIR="/var/app/zyextend"
MODE="${1:---validate}"

validate_prereqs() {
    sh -n "$APP_DIR/install.sh"
    sh -n "$APP_DIR/uninstall.sh"
    sh -n "$APP_DIR/bin/zyextend_healthcheck.sh"
    sh -n "$APP_DIR/bin/zyextend_watchdog.sh"
    for f in "$APP_DIR/www/app.html" "$APP_DIR/www/cgi-bin/indexmain.cgi" "$APP_DIR/etc/web.pem" "$APP_DIR/etc/auth.conf" /etc/mini_httpd1.conf /etc/mini_httpd2.conf; do
        [ -s "$f" ] || { echo "MISSING: $f" >&2; exit 1; }
    done
    /usr/sbin/openssl x509 -in "$APP_DIR/etc/web.pem" -noout >/dev/null 2>&1 || {
        echo "INVALID_CERT" >&2; exit 1
    }
    echo "VALIDATE_OK: all scripts, assets, and TLS cert verified."
}

rollback() {
    echo "[migrate] rolling back to stock 80/443..."
    rm -f "$APP_DIR/etc/primary_mode"
    [ -f /tmp/zyextend_httpd.pid ] && kill "$(cat /tmp/zyextend_httpd.pid)" 2>/dev/null || true
    [ -f /tmp/zyextend_redir.pid ] && kill "$(cat /tmp/zyextend_redir.pid)" 2>/dev/null || true
    umount /etc/mini_httpd1.conf 2>/dev/null || true
    umount /etc/mini_httpd2.conf 2>/dev/null || true
    [ -f /tmp/mini_httpd1.pid ] && kill "$(cat /tmp/mini_httpd1.pid)" 2>/dev/null || true
    [ -f /tmp/mini_httpd2.pid ] && kill "$(cat /tmp/mini_httpd2.pid)" 2>/dev/null || true
    sleep 1
    /usr/bin/mini_httpd -C /etc/mini_httpd1.conf &
    /usr/bin/mini_httpd -C /etc/mini_httpd2.conf &
    echo "[migrate] stock 80/443 restored."
}

case "$MODE" in
    --validate)
        validate_prereqs
        ;;
    --rollback)
        rollback
        ;;
    --apply)
        validate_prereqs
        lan_ip=$(ifconfig br0 2>/dev/null | awk '/inet addr:/{split($2,a,":"); print a[2]}')
        [ -n "$lan_ip" ] || { echo "NO_LAN_IP" >&2; exit 1; }
        # Prepare relocated legacy configs (hachi-safe via bind mount, idempotent)
        umount /etc/mini_httpd1.conf 2>/dev/null || true
        umount /etc/mini_httpd2.conf 2>/dev/null || true
        sed -e 's/^port=.*/port=8081/' /etc/mini_httpd1.conf > /tmp/legacy_httpd1.conf
        printf 'host=%s\n' "$lan_ip" >> /tmp/legacy_httpd1.conf
        sed -e 's/^port=.*/port=8444/' /etc/mini_httpd2.conf > /tmp/legacy_httpd2.conf
        printf 'host=%s\n' "$lan_ip" >> /tmp/legacy_httpd2.conf
        mount -o bind /tmp/legacy_httpd1.conf /etc/mini_httpd1.conf
        mount -o bind /tmp/legacy_httpd2.conf /etc/mini_httpd2.conf
        [ -f /tmp/mini_httpd1.pid ] && kill "$(cat /tmp/mini_httpd1.pid)" 2>/dev/null || true
        [ -f /tmp/mini_httpd2.pid ] && kill "$(cat /tmp/mini_httpd2.pid)" 2>/dev/null || true
        for p in $(ps | awk '/mini_httpd1\.conf|mini_httpd2\.conf/{print $1}'); do kill "$p" 2>/dev/null || true; done
        [ -f /tmp/zyextend_httpd.pid ] && kill "$(cat /tmp/zyextend_httpd.pid)" 2>/dev/null || true
        [ -f /tmp/zyextend_redir.pid ] && kill "$(cat /tmp/zyextend_redir.pid)" 2>/dev/null || true
        sleep 1
        /usr/bin/mini_httpd -C /etc/mini_httpd2.conf &
        sed -e 's/^port=.*/port=443/' "$APP_DIR/etc/httpd.conf" > /tmp/zyextend_443.conf
        /usr/bin/mini_httpd -C /tmp/zyextend_443.conf &
        rm -rf /tmp/zyextend_redir_www
        mkdir -p /tmp/zyextend_redir_www/cgi-bin
        cat > /tmp/zyextend_redir_www/cgi-bin/indexmain.cgi <<REDIR_EOF
#!/bin/sh
printf 'Status: 302 Found\r\nLocation: https://${lan_ip}/\r\nContent-Type: text/html\r\n\r\n<a href="https://${lan_ip}/">HTTPS</a>\n'
REDIR_EOF
        chmod 755 /tmp/zyextend_redir_www /tmp/zyextend_redir_www/cgi-bin /tmp/zyextend_redir_www/cgi-bin/indexmain.cgi
        chown -R 65534:65534 /tmp/zyextend_redir_www
        cat > /tmp/zyextend_redir.conf <<REDIR_CONF
port=80
host=$lan_ip
dir=/tmp/zyextend_redir_www
cgipat=cgi-bin/*
user=zyextend
pidfile=/tmp/zyextend_redir.pid
REDIR_CONF
        /usr/bin/mini_httpd -C /tmp/zyextend_redir.conf &
        sleep 2
        if ! "$APP_DIR/bin/zyextend_healthcheck.sh" 443 8444; then
            echo "[migrate] healthcheck failed; executing automatic rollback!" >&2
            rollback
            exit 1
        fi
        touch "$APP_DIR/etc/primary_mode"
        echo "[migrate] primary UI active on https://${lan_ip}/ (legacy on 8444, HTTP 80 redirecting)."
        ;;
    *)
        echo "Usage: $0 [--validate|--apply|--rollback]" >&2
        exit 1
        ;;
esac
