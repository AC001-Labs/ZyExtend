#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth

PROF_FILE="/var/app/zyextend/etc/profiles.conf"
STATE_FILE="/var/app/zyextend/etc/uplink.state"

if [ "$REQUEST_METHOD" = "GET" ]; then
    uif=$(get_active_uplink)
    uband="5"; [ "$uif" = "wlan1-vxd" ] && uband="24"
    ap24_ssid=$(awk -F'\\) ' '/dot11DesiredSSID:/{gsub(/\r/,"",$2); print $2; exit}' /proc/wlan1/mib_all 2>/dev/null | sed 's/\\/\\\\/g; s/"/\\"/g')
    ap24_ch=$(awk -F': ' '/dot11channel:/{gsub(/[^0-9]/,"",$2); print $2; exit}' /proc/wlan1/mib_all 2>/dev/null || echo 0)
    ap24_en=$(ifconfig wlan1 2>/dev/null | grep -q 'UP ' && echo true || echo false)
    ap24_sta=$(awk '/-- STA info table --/{gsub(/[^0-9]/,"",$NF); print $NF; exit}' /proc/wlan1/sta_info 2>/dev/null || echo 0)
    ap24_bw=$(awk -F': ' '/use40M:/{print $2; exit}' /proc/wlan1/mib_all 2>/dev/null | tr -cd '0-9')
    [ "$ap24_bw" = "1" ] && ap24_w="20/40MHz" || ap24_w="20MHz"
    ap5_ssid=$(awk -F'\\) ' '/dot11DesiredSSID:/{gsub(/\r/,"",$2); print $2; exit}' /proc/wlan0/mib_all 2>/dev/null | sed 's/\\/\\\\/g; s/"/\\"/g')
    ap5_ch=$(awk -F': ' '/dot11channel:/{gsub(/[^0-9]/,"",$2); print $2; exit}' /proc/wlan0/mib_all 2>/dev/null || echo 0)
    ap5_en=$(ifconfig wlan0 2>/dev/null | grep -q 'UP ' && echo true || echo false)
    ap5_sta=$(awk '/-- STA info table --/{gsub(/[^0-9]/,"",$NF); print $NF; exit}' /proc/wlan0/sta_info 2>/dev/null || echo 0)
    ap5_w="80MHz"
    vxd_ssid=$(awk -F'\\) ' '/dot11DesiredSSID:/{gsub(/\r/,"",$2); print $2; exit}' "/proc/${uif}/mib_all" 2>/dev/null | sed 's/\\/\\\\/g; s/"/\\"/g')
    vxd_ch=$(awk -F': ' '/dot11channel:/{gsub(/[^0-9]/,"",$2); print $2; exit}' "/proc/${uif}/mib_all" 2>/dev/null || echo 0)
    vxd_active=$(awk '/-- STA info table --/{gsub(/[^0-9]/,"",$NF); print $NF; exit}' "/proc/${uif}/sta_info" 2>/dev/null || echo 0)
    vxd_rssi=$(awk -F': ' '/rssi:/{print $2; exit}' "/proc/${uif}/sta_info" 2>/dev/null | awk '{print $1}')
    fo_en=$(awk -F= '/^FAILOVER_ENABLED=/{print $2; exit}' "$STATE_FILE" 2>/dev/null)
    [ "$fo_en" = "1" ] && fo_json="true" || fo_json="false"
    g_ssid=$(awk -F'\\) ' '/dot11DesiredSSID:/{gsub(/\r/,"",$2); print $2; exit}' /proc/wlan1-vap1/mib_all 2>/dev/null | sed 's/\\/\\\\/g; s/"/\\"/g')
    g_en=$(ifconfig wlan1-vap1 2>/dev/null | grep -q 'UP ' && echo true || echo false)

    prof_json=$(awk -F'|' 'NF>=4 {
        if(n>0) printf ",";
        printf "{\"name\":\"%s\",\"band\":\"%s\",\"ssid\":\"%s\",\"channel\":%s,\"dhcp_mode\":\"%s\",\"ip\":\"%s\",\"gw\":\"%s\",\"priority\":%s,\"autoconnect\":%s,\"bssid\":\"%s\",\"security\":\"%s\"}",
            $1, $2, $3, $4, ($6?$6:"static"), $7, $8, ($9?$9:10), ($10=="0"?"false":"true"), $11, ($12?$12:"WPA2");
        n++
    }' "$PROF_FILE" 2>/dev/null)

    json_hdr
    printf '\r\n{"ap24":{"ssid":"%s","channel":%s,"enabled":%s,"clients":%s,"width":"%s","security":"WPA2-PSK"},"ap5":{"ssid":"%s","channel":%s,"enabled":%s,"clients":%s,"width":"%s","security":"WPA2-PSK"},"guest":{"ssid":"%s","enabled":%s},"repeater":{"iface":"%s","band":"%s","ssid":"%s","channel":%s,"active":%s,"rssi":%s},"failover_enabled":%s,"profiles":[%s]}\n' \
        "$ap24_ssid" "${ap24_ch:-0}" "$ap24_en" "${ap24_sta:-0}" "$ap24_w" \
        "$ap5_ssid" "${ap5_ch:-0}" "$ap5_en" "${ap5_sta:-0}" "$ap5_w" \
        "${g_ssid:-ZyExtend-Guest}" "$g_en" \
        "$uif" "$uband" "$vxd_ssid" "${vxd_ch:-0}" "${vxd_active:-0}" "${vxd_rssi:-0}" "$fo_json" "$prof_json"
    exit 0
fi

body=$(read_body)
require_csrf "$body"
action=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="action"{print $2; exit}')

if [ "$action" = "reconnect" ]; then
    /var/app/zyextend/bin/zyextend_ctl.sh vxd_reconnect >/dev/null 2>&1
    json_hdr
    printf '\r\n{"reconnecting":true}\n'
    exit 0
fi

if [ "$action" = "disconnect" ]; then
    /var/app/zyextend/bin/zyextend_ctl.sh vxd_disconnect >/dev/null 2>&1
    json_hdr
    printf '\r\n{"disconnected":true}\n'
    exit 0
fi

if [ "$action" = "uplink" ]; then
    band=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="band"{print $2; exit}')
    [ -z "$band" ] && band="5"
    ssid=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="ssid"{print $2; exit}' | urldecode)
    ch=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="channel"{print $2; exit}')
    psk=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="psk"{print $2; exit}' | urldecode)
    dmode=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="dhcp_mode"{print $2; exit}')
    [ -z "$dmode" ] && dmode="static"
    ip=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="ip"{print $2; exit}' | urldecode)
    gw=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="gw"{print $2; exit}' | urldecode)

    [ "$band" = "5" ] || [ "$band" = "24" ] || bad_400 "invalid_band"
    validate_ssid "$ssid" || bad_400 "invalid_ssid"
    if [ "$band" = "5" ]; then
        case "$ch" in 36|40|44|48|149|153|157|161) ;; *) bad_400 "invalid_5g_channel" ;; esac
    else
        echo "$ch" | grep -Eq '^([1-9]|1[0-3])$' || bad_400 "invalid_24g_channel"
    fi
    [ ${#psk} -ge 8 ] && [ ${#psk} -le 63 ] || bad_400 "invalid_psk"
    if [ -n "$ip" ]; then validate_ipv4 "$ip" || bad_400 "invalid_ip"; fi
    if [ -n "$gw" ]; then validate_ipv4 "$gw" || bad_400 "invalid_gw"; fi

    /var/app/zyextend/bin/zyextend_ctl.sh vxd_set "$band" "$ssid" "$ch" "$psk" "$dmode" "$ip" "$gw" >/dev/null 2>&1 || bad_400 "uplink_apply_failed"
    json_hdr
    printf '\r\n{"uplink_updated":true,"band":"%s","ssid":"%s","channel":%s}\n' "$band" "$ssid" "$ch"
    exit 0
fi

if [ "$action" = "ap" ]; then
    band=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="band"{print $2; exit}')
    ssid=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="ssid"{print $2; exit}' | urldecode)
    ch=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="channel"{print $2; exit}')
    psk=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="psk"{print $2; exit}' | urldecode)

    [ "$band" = "24" ] || [ "$band" = "5" ] || bad_400 "invalid_band"
    validate_ssid "$ssid" || bad_400 "invalid_ssid"
    validate_channel "$ch" || bad_400 "invalid_channel"
    if [ -n "$psk" ]; then
        [ ${#psk} -ge 8 ] && [ ${#psk} -le 63 ] || bad_400 "invalid_psk"
    fi

    /var/app/zyextend/bin/zyextend_ctl.sh ap_set "$band" "$ssid" "$ch" "$psk" >/dev/null 2>&1
    json_hdr
    printf '\r\n{"updated":true,"band":"%s"}\n' "$band"
    exit 0
fi

if [ "$action" = "ap_toggle" ]; then
    band=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="band"{print $2; exit}')
    en=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="enabled"{print $2; exit}')
    [ "$band" = "24" ] || [ "$band" = "5" ] || bad_400 "invalid_band"
    [ "$en" = "1" ] || [ "$en" = "0" ] || bad_400 "invalid_enabled"
    /var/app/zyextend/bin/zyextend_ctl.sh ap_toggle "$band" "$en" >/dev/null 2>&1 || bad_400 "toggle_failed"
    json_hdr
    printf '\r\n{"ap_toggled":true,"band":"%s","enabled":%s}\n' "$band" "$en"
    exit 0
fi

if [ "$action" = "profile_save" ]; then
    name=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="name"{print $2; exit}' | urldecode)
    band=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="band"{print $2; exit}')
    ssid=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="ssid"{print $2; exit}' | urldecode)
    ch=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="channel"{print $2; exit}')
    psk=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="psk"{print $2; exit}' | urldecode)
    dmode=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="dhcp_mode"{print $2; exit}')
    ip=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="ip"{print $2; exit}' | urldecode)
    gw=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="gw"{print $2; exit}' | urldecode)
    prio=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="priority"{print $2; exit}')
    ac=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="autoconnect"{print $2; exit}')
    bssid=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="bssid"{print $2; exit}' | urldecode)
    sec=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="security"{print $2; exit}' | urldecode)
    echo "$name" | grep -Eq '^[a-zA-Z0-9_-]{1,24}$' || bad_400 "invalid_profile_name"
    [ "$band" = "5" ] || [ "$band" = "24" ] || bad_400 "invalid_band"
    validate_ssid "$ssid" || bad_400 "invalid_ssid"
    validate_channel "$ch" || bad_400 "invalid_channel"
    [ -z "$psk" ] && psk="__KEEP__"
    if [ "$psk" != "__KEEP__" ]; then
        [ ${#psk} -ge 8 ] && [ ${#psk} -le 63 ] || bad_400 "invalid_psk"
    fi
    /var/app/zyextend/bin/zyextend_ctl.sh profile_save "$name" "$band" "$ssid" "$ch" "$psk" "${dmode:-static}" "$ip" "$gw" "${prio:-10}" "${ac:-1}" "$bssid" "${sec:-WPA2}" >/dev/null 2>&1 || bad_400 "save_failed"
    json_hdr
    printf '\r\n{"profile_saved":true,"name":"%s"}\n' "$name"
    exit 0
fi

if [ "$action" = "profile_priority" ]; then
    name=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="name"{print $2; exit}' | urldecode)
    prio=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="priority"{print $2; exit}')
    echo "$name" | grep -Eq '^[a-zA-Z0-9_-]{1,24}$' || bad_400 "invalid_profile_name"
    echo "$prio" | grep -Eq '^[0-9]{1,3}$' || bad_400 "invalid_priority"
    /var/app/zyextend/bin/zyextend_ctl.sh profile_priority "$name" "$prio" >/dev/null 2>&1 || bad_400 "priority_failed"
    json_hdr
    printf '\r\n{"priority_updated":true,"name":"%s","priority":%s}\n' "$name" "$prio"
    exit 0
fi

if [ "$action" = "profile_connect" ]; then
    name=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="name"{print $2; exit}' | urldecode)
    echo "$name" | grep -Eq '^[a-zA-Z0-9_-]{1,24}$' || bad_400 "invalid_profile_name"
    /var/app/zyextend/bin/zyextend_ctl.sh profile_connect "$name" >/dev/null 2>&1 || bad_400 "profile_connect_failed"
    json_hdr
    printf '\r\n{"profile_connected":true,"name":"%s"}\n' "$name"
    exit 0
fi

if [ "$action" = "profile_delete" ]; then
    name=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="name"{print $2; exit}' | urldecode)
    echo "$name" | grep -Eq '^[a-zA-Z0-9_-]{1,24}$' || bad_400 "invalid_profile_name"
    /var/app/zyextend/bin/zyextend_ctl.sh profile_delete "$name" >/dev/null 2>&1 || bad_400 "delete_failed"
    json_hdr
    printf '\r\n{"profile_deleted":true,"name":"%s"}\n' "$name"
    exit 0
fi

if [ "$action" = "failover" ]; then
    en=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="enabled"{print $2; exit}')
    [ "$en" = "1" ] || [ "$en" = "0" ] || bad_400 "invalid_enabled"
    /var/app/zyextend/bin/zyextend_ctl.sh failover_set "$en" >/dev/null 2>&1 || bad_400 "failover_failed"
    json_hdr
    printf '\r\n{"failover_enabled":%s}\n' "$([ "$en" = "1" ] && echo true || echo false)"
    exit 0
fi

if [ "$action" = "guest_set" ]; then
    en=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="enabled"{print $2; exit}')
    ssid=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="ssid"{print $2; exit}' | urldecode)
    psk=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="psk"{print $2; exit}' | urldecode)
    [ "$en" = "1" ] || [ "$en" = "0" ] || bad_400 "invalid_enabled"
    [ -z "$ssid" ] && ssid="ZyExtend-Guest"
    validate_ssid "$ssid" || bad_400 "invalid_ssid"
    if [ -n "$psk" ]; then
        [ ${#psk} -ge 8 ] && [ ${#psk} -le 63 ] || bad_400 "invalid_psk"
    fi
    /var/app/zyextend/bin/zyextend_ctl.sh guest_set "$en" "$ssid" "$psk" >/dev/null 2>&1 || bad_400 "guest_failed"
    json_hdr
    printf '\r\n{"guest_enabled":%s,"ssid":"%s"}\n' "$([ "$en" = "1" ] && echo true || echo false)" "$ssid"
    exit 0
fi

bad_400 "unknown_action"
