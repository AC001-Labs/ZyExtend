#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth

if [ "$REQUEST_METHOD" = "GET" ]; then
    # Export non-secret configuration snapshot (never auth.conf, web.pem, or Wi-Fi passwords)
    lan_ip=$(ifconfig br0 2>/dev/null | awk '/inet addr:/{split($2,a,":"); print a[2]}')
    ap24=$(awk -F'\\) ' '/dot11DesiredSSID:/{gsub(/\r/,"",$2); print $2; exit}' /proc/wlan1/mib_all 2>/dev/null | sed 's/"/\\"/g')
    ap5=$(awk -F'\\) ' '/dot11DesiredSSID:/{gsub(/\r/,"",$2); print $2; exit}' /proc/wlan0/mib_all 2>/dev/null | sed 's/"/\\"/g')
    uif=$(get_active_uplink)
    vxd_ssid=$(awk -F'\\) ' '/dot11DesiredSSID:/{gsub(/\r/,"",$2); print $2; exit}' "/proc/${uif}/mib_all" 2>/dev/null | sed 's/"/\\"/g')
    dns_list=$(awk '$1=="nameserver"{if(n>0) printf ","; printf "\"%s\"",$2; n++}' /etc/resolv.conf 2>/dev/null)
    has_hook=$(grep -q '# BEGIN_ZYEXTEND_UI' /var/config/run_test.sh 2>/dev/null && echo true || echo false)
    menu_bound=$(mount 2>/dev/null | grep -q 'menu.json' && echo true || echo false)
    adb_en=$(awk -F= '/^ADBLOCK_ENABLED=/{print $2; exit}' /var/app/zyextend/etc/adblock.conf 2>/dev/null)
    [ "$adb_en" = "1" ] && adb_json="true" || adb_json="false"
    leds_json=$(awk -F'|' 'NF>=2 {if(n>0) printf ","; printf "{\"led\":\"%s\",\"mode\":\"%s\",\"arg1\":\"%s\",\"arg2\":\"%s\"}",$1,$2,$3,$4; n++}' /var/app/zyextend/etc/leds.conf 2>/dev/null)
    pf_json=$(iptables -t nat -S ZYEXTEND_PFWD 2>/dev/null | awk '
        /^-A ZYEXTEND_PFWD/ {
            proto=""; ep=""; dest="";
            for(i=1;i<=NF;i++){
                if($i=="-p") proto=$(i+1);
                if($i=="--dport") ep=$(i+1);
                if($i=="--to-destination") dest=$(i+1);
            }
            split(dest,a,":");
            if(proto!="" && ep!="" && a[1]!="" && a[2]!=""){
                if(n>0) printf ",";
                printf "{\"proto\":\"%s\",\"ext_port\":%s,\"int_ip\":\"%s\",\"int_port\":%s}", proto, ep, a[1], a[2];
                n++;
            }
        }')

    json_hdr
    printf '\r\n{"schema":"zyextend-config-v2","model":"PMG5617-R20B","lan_ip":"%s","ap24_ssid":"%s","ap5_ssid":"%s","uplink_ssid":"%s","dns":[%s],"adblock_enabled":%s,"leds":[%s],"port_forwards":[%s],"boot_hook":%s,"stock_menu_bound":%s}\n' \
        "$lan_ip" "$ap24" "$ap5" "$vxd_ssid" "$dns_list" "$adb_json" "$leds_json" "$pf_json" "$has_hook" "$menu_bound"
    exit 0
fi

[ "$REQUEST_METHOD" = "POST" ] || bad_400 "method_not_allowed"
body=$(read_body)
require_csrf "$body"
action=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="action"{print $2; exit}')
[ "$action" = "restore" ] || bad_400 "unknown_action"

# Strictly validated, non-executable parameter restore (never evals uploaded data)
dns1=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="dns1"{print $2; exit}' | urldecode)
dns2=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="dns2"{print $2; exit}' | urldecode)
adb=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="adblock"{print $2; exit}')
leds=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="leds"{print $2; exit}' | urldecode)
pfwds=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="pfwds"{print $2; exit}' | urldecode)

if [ -n "$dns1" ]; then
    validate_ipv4 "$dns1" || bad_400 "invalid_dns1"
    if [ -n "$dns2" ]; then validate_ipv4 "$dns2" || bad_400 "invalid_dns2"; fi
    /var/app/zyextend/bin/zyextend_ctl.sh set_dns "$dns1" "$dns2" >/dev/null 2>&1 || bad_400 "dns_restore_failed"
fi
if [ "$adb" = "1" ] || [ "$adb" = "0" ]; then
    /var/app/zyextend/bin/zyextend_ctl.sh adblock_set "$adb" "" >/dev/null 2>&1 || true
fi
if [ -n "$leds" ]; then
    echo "$leds" | tr ';' '\n' | while IFS='|' read -r l m a1 a2; do
        [ -n "$l" ] && /var/app/zyextend/bin/zyextend_ctl.sh led_set "$l" "$m" "$a1" "$a2" >/dev/null 2>&1 || true
    done
fi
if [ -n "$pfwds" ]; then
    /var/app/zyextend/bin/zyextend_ctl.sh portfwd_clear >/dev/null 2>&1 || true
    echo "$pfwds" | tr ';' '\n' | while IFS='|' read -r pr ep ip ip_p; do
        [ -n "$pr" ] && /var/app/zyextend/bin/zyextend_ctl.sh portfwd_add "$pr" "$ep" "$ip" "$ip_p" >/dev/null 2>&1 || true
    done
fi

json_hdr
printf '\r\n{"restored":true}\n'
