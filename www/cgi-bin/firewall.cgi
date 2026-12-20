#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth

if [ "$REQUEST_METHOD" = "GET" ]; then
    ip_fwd=$(cat /proc/sys/net/ipv4/ip_forward 2>/dev/null | tr -cd '0-9')
    hwnat_cnt=$(cat /proc/fc/ctrl/shortcut_flow_count 2>/dev/null | tr -cd '0-9')
    uif=$(get_active_uplink)
    vxd_drop=$(iptables -L INPUT -n -v 2>/dev/null | grep -c "$uif" | tr -cd '0-9')
    pfwd_json=$(iptables -t nat -S ZYEXTEND_PFWD 2>/dev/null | awk '
        /^-A ZYEXTEND_PFWD/ {
            if(n>0) printf ","
            gsub(/"/,"\\\"")
            printf "\"%s\"", $0
            n++
        }')
    json_hdr
    printf '\r\n{"ip_forward":%s,"uplink_rules":%s,"hw_shortcut_flows":%s,"port_forwards":[%s]}\n' \
        "${ip_fwd:-0}" "${vxd_drop:-0}" "${hwnat_cnt:-0}" "$pfwd_json"
    exit 0
fi

body=$(read_body)
require_csrf "$body"
action=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="action"{print $2; exit}')

case "$action" in
    portfwd_add)
        proto=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="proto"{print $2; exit}')
        ep=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="ext_port"{print $2; exit}')
        ip=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="int_ip"{print $2; exit}' | urldecode)
        ip_port=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="int_port"{print $2; exit}')
        [ "$proto" = "tcp" ] || [ "$proto" = "udp" ] || bad_400 "invalid_proto"
        validate_ipv4 "$ip" || bad_400 "invalid_ip"
        echo "$ep" | grep -Eq '^[0-9]{1,5}$' && [ "$ep" -ge 1 ] && [ "$ep" -le 65535 ] || bad_400 "invalid_ext_port"
        echo "$ip_port" | grep -Eq '^[0-9]{1,5}$' && [ "$ip_port" -ge 1 ] && [ "$ip_port" -le 65535 ] || bad_400 "invalid_int_port"
        /var/app/zyextend/bin/zyextend_ctl.sh portfwd_add "$proto" "$ep" "$ip" "$ip_port" >/dev/null 2>&1 || bad_400 "apply_failed"
        json_hdr
        printf '\r\n{"portfwd_added":true}\n'
        ;;
    portfwd_clear)
        /var/app/zyextend/bin/zyextend_ctl.sh portfwd_clear >/dev/null 2>&1
        json_hdr
        printf '\r\n{"portfwd_cleared":true}\n'
        ;;
    *)
        bad_400 "unknown_action"
        ;;
esac
