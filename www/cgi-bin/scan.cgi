#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth

iwpriv wlan0 at_ss >/dev/null 2>&1
iwpriv wlan1 at_ss >/dev/null 2>&1
sleep 2

parse_ss() {
    band="$1"
    file="$2"
    awk -v band="$band" '
    function flush() {
        if (ssid != "" || bssid != "") {
            gsub(/\\/, "\\\\", ssid)
            gsub(/"/, "\\\"", ssid)
            if (cnt > 0) printf ","
            printf "{\"band\":\"%s\",\"bssid\":\"%s\",\"channel\":%s,\"ssid\":\"%s\",\"rssi\":%s,\"encryption\":\"%s\",\"bandwidth\":\"%s\"}", band, bssid, (ch+0), ssid, (rssi+0), enc, bw
            cnt++
        }
        bssid=""; ch=0; ssid=""; rssi=0; enc=""; bw=""
    }
    /=====/ { flush(); next }
    /HwAddr:/ { bssid=$2 }
    /Channel:/ { ch=$2 }
    /SSID:/ { sub(/^.*SSID:[[:space:]]*/, ""); gsub(/\r/, ""); ssid=$0 }
    /RSSI:/ { rssi=$2 }
    /Encryption:/ { enc=$2 }
    /Bandwidth:/ { bw=$2 }
    END { flush() }
    ' "$file" 2>/dev/null
}

r5=$(parse_ss "5GHz" /proc/wlan0/SS_Result)
r24=$(parse_ss "2.4GHz" /proc/wlan1/SS_Result)

json_hdr
printf '\r\n{"networks":[%s%s%s]}\n' "$r5" "${r5:+${r24:+,}}" "$r24"
