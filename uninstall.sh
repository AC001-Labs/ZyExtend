#!/bin/sh
set -e

[ -f /tmp/zyextend_watchdog.pid ] && kill "$(cat /tmp/zyextend_watchdog.pid)" 2>/dev/null || true
[ -f /tmp/zyextend_udhcpc.pid ] && kill "$(cat /tmp/zyextend_udhcpc.pid)" 2>/dev/null || true
[ -f /tmp/zyextend_httpd.pid ] && kill "$(cat /tmp/zyextend_httpd.pid)" 2>/dev/null || true
[ -f /tmp/zyextend_httpd80.pid ] && kill "$(cat /tmp/zyextend_httpd80.pid)" 2>/dev/null || true
rm -f /tmp/zyextend_watchdog.pid /tmp/zyextend_udhcpc.pid /tmp/zyextend_httpd.pid /tmp/zyextend_httpd80.pid

if [ -x /var/app/zyextend/bin/zyextend_migrate.sh ]; then
    /var/app/zyextend/bin/zyextend_migrate.sh --rollback >/dev/null 2>&1 || true
fi

umount /usr/shared/web/cgi-bin/menu.json 2>/dev/null || true

startup="/var/config/run_test.sh"
if [ -f "$startup" ] && grep -q '# BEGIN_ZYEXTEND_UI' "$startup"; then
    awk '
        /# BEGIN_ZYEXTEND_UI/ { skip=1; next }
        /# END_ZYEXTEND_UI/   { skip=0; next }
        !skip { print }
    ' "$startup" > /tmp/run_test.clean
    sh -n /tmp/run_test.clean
    chmod 700 /tmp/run_test.clean
    mv -f /tmp/run_test.clean "$startup"
fi

rm -rf /var/app/zyextend
echo "ZyExtend uninstalled cleanly."
