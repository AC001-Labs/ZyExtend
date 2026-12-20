#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth

if [ "$REQUEST_METHOD" = "GET" ]; then
    leds_json=$(for d in /sys/class/leds/led_*; do
        [ -d "$d" ] || continue
        name="${d##*/}"
        br=$(cat "$d/brightness" 2>/dev/null | tr -cd '0-9')
        trig=$(awk '{for(i=1;i<=NF;i++) if($i ~ /^\[.*\]$/){gsub(/\[|\]/,"",$i); print $i; exit}}' "$d/trigger" 2>/dev/null)
        devn=$(cat "$d/device_name" 2>/dev/null | tr -cd 'a-zA-Z0-9._-')
        don=$(cat "$d/delay_on" 2>/dev/null | tr -cd '0-9')
        doff=$(cat "$d/delay_off" 2>/dev/null | tr -cd '0-9')
        printf '{"name":"%s","brightness":%s,"trigger":"%s","device":"%s","delay_on":%s,"delay_off":%s}\n' \
            "$name" "${br:-0}" "${trig:-none}" "$devn" "${don:-0}" "${doff:-0}"
    done | awk '{if(n>0) printf ","; printf "%s",$0; n++}')

    json_hdr
    printf '\r\n{"leds":[%s]}\n' "$leds_json"
    exit 0
fi

body=$(read_body)
require_csrf "$body"
action=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="action"{print $2; exit}')

if [ "$action" = "preset" ]; then
    preset=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="preset"{print $2; exit}')
    case "$preset" in
        repeater|stealth|power_only|reset) ;;
        *) bad_400 "invalid_preset" ;;
    esac
    /var/app/zyextend/bin/zyextend_ctl.sh led_preset "$preset" >/dev/null 2>&1 || bad_400 "preset_failed"
    json_hdr
    printf '\r\n{"preset_applied":"%s"}\n' "$preset"
    exit 0
fi

if [ "$action" = "set" ]; then
    led=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="led"{print $2; exit}')
    mode=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="mode"{print $2; exit}')
    arg1=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="arg1"{print $2; exit}' | urldecode)
    arg2=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="arg2"{print $2; exit}' | urldecode)
    echo "$led" | grep -Eq '^led_[a-z0-9_]+$' || bad_400 "invalid_led"
    [ -d "/sys/class/leds/$led" ] || bad_400 "unknown_led"
    /var/app/zyextend/bin/zyextend_ctl.sh led_set "$led" "$mode" "$arg1" "$arg2" >/dev/null 2>&1 || bad_400 "led_set_failed"
    json_hdr
    printf '\r\n{"led_updated":"%s","mode":"%s"}\n' "$led" "$mode"
    exit 0
fi

bad_400 "unknown_action"
