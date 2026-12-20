#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth
json_hdr
printf '\r\n'

# System info
uptime_s=$(awk '{printf "%d", $1}' /proc/uptime 2>/dev/null || echo 0)
loadavg=$(awk '{print $1" "$2" "$3}' /proc/loadavg 2>/dev/null || echo "0 0 0")
mem_total=$(awk '/^MemTotal:/{print $2}' /proc/meminfo 2>/dev/null || echo 0)
mem_free=$(awk '/^MemFree:/{print $2}' /proc/meminfo 2>/dev/null || echo 0)
mem_avail=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo 2>/dev/null || echo 0)
cores=$(grep -c '^processor' /proc/cpuinfo 2>/dev/null || echo 0)
kernel=$(uname -sr 2>/dev/null | sed 's/"/\\"/g')

# LAN (br0) dynamic detection
lan_ip=$(ifconfig br0 2>/dev/null | awk '/inet addr:/{split($2,a,":"); print a[2]}')
lan_mask=$(ifconfig br0 2>/dev/null | awk '/Mask:/{split($4,a,":"); print a[2]}')
lan_net=$(echo "$lan_ip" | awk -F. '{if(NF==4) printf "%s.%s.%s",$1,$2,$3}')

# Dynamic active uplink (wlan0-vxd or wlan1-vxd)
uif=$(get_active_uplink)
uband="5GHz"; [ "$uif" = "wlan1-vxd" ] && uband="2.4GHz"
vxd_ip=$(ifconfig "$uif" 2>/dev/null | awk '/inet addr:/{split($2,a,":"); print a[2]}')
vxd_net=$(echo "$vxd_ip" | awk -F. '{if(NF==4) printf "%s.%s.%s",$1,$2,$3}')
vxd_gw=$(route -n 2>/dev/null | awk -v u="$uif" '$1=="0.0.0.0" && $8==u{print $2; exit}')
vxd_active=$(awk '/-- STA info table --/{gsub(/[^0-9]/,"",$NF); print $NF; exit}' "/proc/${uif}/sta_info" 2>/dev/null || echo 0)
vxd_auth=$(awk -F': ' '/ieee8021x_ctrlport:/{gsub(/[^0-9]/,"",$2); print $2; exit}' "/proc/${uif}/sta_info" 2>/dev/null || echo 0)
vxd_rssi=$(awk -F': ' '/rssi:/{print $2; exit}' "/proc/${uif}/sta_info" 2>/dev/null | awk '{print $1}' | tr -cd '0-9-')
vxd_snr=$(awk -F': ' '/snr:/{print $2; exit}' "/proc/${uif}/sta_info" 2>/dev/null | awk '{print $1}' | tr -cd '0-9-')
vxd_tx=$(awk -F': ' '/current_tx_rate:/{n=split($2,a," "); print a[n]; exit}' "/proc/${uif}/sta_info" 2>/dev/null | tr -cd '0-9')
vxd_rx=$(awk -F': ' '/current_rx_rate:/{n=split($2,a," "); print a[n]; exit}' "/proc/${uif}/sta_info" 2>/dev/null | tr -cd '0-9')
vxd_time=$(awk -F': ' '/link_time:/{gsub(/\r/,"",$2); print $2; exit}' "/proc/${uif}/sta_info" 2>/dev/null)
vxd_bssid=$(awk -F': ' '/hwaddr:/{gsub(/\r/,"",$2); print $2; exit}' "/proc/${uif}/sta_info" 2>/dev/null)
vxd_ssid=$(awk -F'\\) ' '/dot11DesiredSSID:/{gsub(/\r/,"",$2); print $2; exit}' "/proc/${uif}/mib_all" 2>/dev/null | sed 's/\\/\\\\/g; s/"/\\"/g')
vxd_ch=$(awk -F': ' '/dot11channel:/{gsub(/[^0-9]/,"",$2); print $2; exit}' "/proc/${uif}/mib_all" 2>/dev/null || echo 0)

# Check actual internet reachability (cached 15s to avoid blocking polls)
inet_ok="false"
if [ "${vxd_auth:-0}" = "1" ]; then
    now_s=$(date +%s)
    cache_ts=0; cache_val="0"
    if [ -f /tmp/zyextend_inet_state ]; then
        cache_ts=$(awk -F: '{print $1}' /tmp/zyextend_inet_state 2>/dev/null)
        cache_val=$(awk -F: '{print $2}' /tmp/zyextend_inet_state 2>/dev/null)
    fi
    if [ $((now_s - ${cache_ts:-0})) -ge 15 ]; then
        if ping -c 1 -W 1 1.1.1.1 >/dev/null 2>&1; then cache_val="1"; else cache_val="0"; fi
        printf '%s:%s\n' "$now_s" "$cache_val" > /tmp/zyextend_inet_state
    fi
    [ "$cache_val" = "1" ] && inet_ok="true"
fi

overlap="false"
if [ -n "$lan_net" ] && [ -n "$vxd_net" ] && [ "$lan_net" = "$vxd_net" ]; then
    overlap="true"
fi

# Downstream APs
ap24_ssid=$(awk -F'\\) ' '/dot11DesiredSSID:/{gsub(/\r/,"",$2); print $2; exit}' /proc/wlan1/mib_all 2>/dev/null | sed 's/\\/\\\\/g; s/"/\\"/g')
ap24_ch=$(awk -F': ' '/dot11channel:/{gsub(/[^0-9]/,"",$2); print $2; exit}' /proc/wlan1/mib_all 2>/dev/null || echo 0)
ap24_sta=$(awk '/-- STA info table --/{gsub(/[^0-9]/,"",$NF); print $NF; exit}' /proc/wlan1/sta_info 2>/dev/null || echo 0)

ap5_ssid=$(awk -F'\\) ' '/dot11DesiredSSID:/{gsub(/\r/,"",$2); print $2; exit}' /proc/wlan0/mib_all 2>/dev/null | sed 's/\\/\\\\/g; s/"/\\"/g')
ap5_ch=$(awk -F': ' '/dot11channel:/{gsub(/[^0-9]/,"",$2); print $2; exit}' /proc/wlan0/mib_all 2>/dev/null || echo 0)
ap5_sta=$(awk '/-- STA info table --/{gsub(/[^0-9]/,"",$NF); print $NF; exit}' /proc/wlan0/sta_info 2>/dev/null || echo 0)

ui_unlocked=$(grep -q 'Value=1' /tmp/unlock-ui.log 2>/dev/null && echo "true" || echo "false")

# Traffic JSON array from /proc/net/dev
traffic_json=$(awk '
NR>2 {
    gsub(/:/,"",$1)
    iface=$1
    if (iface=="br0" || iface=="wlan0-vxd" || iface=="wlan1-vxd" || iface=="wlan0" || iface=="wlan1" || iface=="eth0.2.0" || iface=="eth0.3.0" || iface=="eth0.4.0" || iface=="eth0.5.0") {
        if (n>0) printf ","
        printf "{\"iface\":\"%s\",\"rx_bytes\":%s,\"rx_packets\":%s,\"rx_errs\":%s,\"tx_bytes\":%s,\"tx_packets\":%s,\"tx_errs\":%s}", iface, $2, $3, $4, $10, $11, $12
        n++
    }
}' /proc/net/dev 2>/dev/null)

printf '{"model":"Zyxel PMG5617-R20B","firmware":"V100ACCU0b9_RC","kernel":"%s","uptime_sec":%s,"loadavg":"%s","cpu_vpes":%s,"mem_total_kb":%s,"mem_free_kb":%s,"mem_avail_kb":%s,"ui_unlocked":%s,"lan":{"ip":"%s","mask":"%s","subnet_overlap":%s},"uplink":{"iface":"%s","band":"%s","active":%s,"auth":%s,"internet_ok":%s,"ssid":"%s","bssid":"%s","channel":%s,"rssi":%s,"snr":%s,"tx_rate_mbps":%s,"rx_rate_mbps":%s,"link_time":"%s","ip":"%s","gateway":"%s"},"radios":[{"band":"2.4GHz","iface":"wlan1","ssid":"%s","channel":%s,"clients":%s},{"band":"5GHz","iface":"wlan0","ssid":"%s","channel":%s,"clients":%s}],"traffic":[%s]}\n' \
    "$kernel" "${uptime_s:-0}" "$loadavg" "${cores:-0}" "${mem_total:-0}" "${mem_free:-0}" "${mem_avail:-0}" "$ui_unlocked" \
    "$lan_ip" "$lan_mask" "$overlap" \
    "$uif" "$uband" "${vxd_active:-0}" "${vxd_auth:-0}" "$inet_ok" "$vxd_ssid" "$vxd_bssid" "${vxd_ch:-0}" "${vxd_rssi:-0}" "${vxd_snr:-0}" "${vxd_tx:-0}" "${vxd_rx:-0}" "$vxd_time" "$vxd_ip" "$vxd_gw" \
    "$ap24_ssid" "${ap24_ch:-0}" "${ap24_sta:-0}" \
    "$ap5_ssid" "${ap5_ch:-0}" "${ap5_sta:-0}" \
    "$traffic_json"
