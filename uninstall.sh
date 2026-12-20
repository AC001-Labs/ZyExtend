#!/bin/sh
set -e

if [ -f /tmp/zyextend_httpd.pid ]; then
    kill "$(cat /tmp/zyextend_httpd.pid)" 2>/dev/null || true
    rm -f /tmp/zyextend_httpd.pid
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
echo "AC001 Router Manager uninstalled."
