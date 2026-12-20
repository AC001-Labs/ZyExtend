#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth

if [ "$REQUEST_METHOD" = "GET" ]; then
    svc_json=""
    for s in dropbear mini_httpd dnsmasq udhcpd crond ztr69; do
        cnt=$(ps w | grep -c "[/ ]${s}" || echo 0)
        [ -n "$svc_json" ] && svc_json="${svc_json},"
        svc_json="${svc_json}{\"name\":\"${s}\",\"running\":$([ "$cnt" -gt 0 ] && echo true || echo false)}"
    done
    uif=$(get_active_uplink)
    qos_out=$(tc qdisc show dev "$uif" 2>/dev/null | awk '{gsub(/\r/,""); gsub(/"/,"\\\""); if(n>0) printf "\\n"; printf "%s",$0; n++}')
    adb_en=$(awk -F= '/^ADBLOCK_ENABLED=/{print $2; exit}' /var/app/zyextend/etc/adblock.conf 2>/dev/null)
    adb_cnt=$(wc -l < /var/app/zyextend/etc/adblock.hosts 2>/dev/null | tr -cd '0-9')
    [ "$adb_en" = "1" ] && adb_json="true" || adb_json="false"
    json_hdr
    printf '\r\n{"services":[%s],"qos_vxd":"%s","adblock_enabled":%s,"adblock_count":%s}\n' "$svc_json" "$qos_out" "$adb_json" "${adb_cnt:-0}"
    exit 0
fi

body=$(read_body)
require_csrf "$body"
action=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="action"{print $2; exit}')

case "$action" in
    qos_set)
        rate=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="rate_kbps"{print $2; exit}')
        echo "$rate" | grep -Eq '^[0-9]+$' && [ "$rate" -ge 256 ] && [ "$rate" -le 100000 ] || bad_400 "invalid_rate"
        /var/app/zyextend/bin/zyextend_ctl.sh qos_set "$rate" >/dev/null 2>&1 || bad_400 "qos_failed"
        json_hdr
        printf '\r\n{"qos_set":true,"rate_kbps":%s}\n' "$rate"
        ;;
    qos_clear)
        /var/app/zyextend/bin/zyextend_ctl.sh qos_clear >/dev/null 2>&1
        json_hdr
        printf '\r\n{"qos_cleared":true}\n'
        ;;
    adblock_set)
        en=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="enabled"{print $2; exit}')
        doms=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="domains"{print $2; exit}' | urldecode)
        [ "$en" = "1" ] || [ "$en" = "0" ] || bad_400 "invalid_enabled"
        /var/app/zyextend/bin/zyextend_ctl.sh adblock_set "$en" "$doms" >/dev/null 2>&1 || bad_400 "adblock_failed"
        json_hdr
        printf '\r\n{"adblock_enabled":%s}\n' "$([ "$en" = "1" ] && echo true || echo false)"
        ;;
    *)
        bad_400 "unknown_action"
        ;;
esac
