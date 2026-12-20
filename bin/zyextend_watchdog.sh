#!/bin/sh
# Lightweight watchdog for AC001 Router Manager with bounded restarts & stock fallback
# Usage: zyextend_watchdog.sh <zyextend_port> <legacy_port>

. /var/app/zyextend/bin/lib_auth.sh

AC_PORT="${1:-443}"
LEG_PORT="${2:-8444}"
MAX_RESTARTS=3
LOG="/tmp/zyextend_watchdog.log"
STATE_FILE="/var/app/zyextend/etc/uplink.state"
PROF_FILE="/var/app/zyextend/etc/profiles.conf"

restarts=0
vxd_fails=0
last_failover=0
COOLDOWN_SEC=180
while true; do
    sleep 60
    if /var/app/zyextend/bin/zyextend_healthcheck.sh "$AC_PORT" "$LEG_PORT" >/dev/null 2>&1; then
        restarts=0
    else
        restarts=$((restarts + 1))
        echo "[watchdog] healthcheck failed (attempt $restarts/$MAX_RESTARTS)" >> "$LOG"
        if [ "$restarts" -le "$MAX_RESTARTS" ]; then
            if [ -f /var/app/zyextend/etc/primary_mode ]; then
                sh /var/app/zyextend/bin/zyextend_migrate.sh --apply >> "$LOG" 2>&1 || true
            else
                /usr/bin/mini_httpd -C /var/app/zyextend/etc/httpd.conf >> "$LOG" 2>&1 &
            fi
        else
            echo "[watchdog] max restarts exceeded; rolling back to stock 80/443" >> "$LOG"
            /var/app/zyextend/bin/zyextend_migrate.sh --rollback >> "$LOG" 2>&1 || true
            exit 1
        fi
    fi

    # Uplink auto-reconnect & optional band failover
    uif=$(get_active_uplink)
    if grep -q "ieee8021x_ctrlport: 1" "/proc/${uif}/sta_info" 2>/dev/null; then
        vxd_fails=0
    else
        vxd_fails=$((vxd_fails + 1))
        echo "[watchdog] uplink $uif disconnected (count=$vxd_fails); reconnecting" >> "$LOG"
        /var/app/zyextend/bin/zyextend_ctl.sh vxd_reconnect >/dev/null 2>&1 || true
        fo=$(awk -F= '/^FAILOVER_ENABLED=/{print $2; exit}' "$STATE_FILE" 2>/dev/null)
        now_w=$(date +%s)
        if [ "$fo" = "1" ] && [ "$vxd_fails" -ge 2 ] && [ $((now_w - last_failover)) -ge "$COOLDOWN_SEC" ] && [ -f "$PROF_FILE" ]; then
            cur_band="5"; [ "$uif" = "wlan1-vxd" ] && cur_band="24"
            alt_prof=$(sort -t'|' -k9,9n "$PROF_FILE" | awk -F'|' -v cb="$cur_band" '$2 != cb && $10 != "0" {print $1; exit}')
            if [ -n "$alt_prof" ]; then
                echo "[watchdog] failing over to alternate band profile: $alt_prof" >> "$LOG"
                /var/app/zyextend/bin/zyextend_ctl.sh profile_connect "$alt_prof" >> "$LOG" 2>&1 || true
                last_failover="$now_w"
                vxd_fails=0
            fi
        fi
    fi
done
