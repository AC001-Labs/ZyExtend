#!/bin/sh
# Narrowly scoped, allowlist-validated control dispatcher for AC001 Router Manager

. /var/app/zyextend/bin/lib_auth.sh

STATE_FILE="/var/app/zyextend/etc/uplink.state"
PREV_FILE="/var/app/zyextend/etc/uplink.prev"
PROF_FILE="/var/app/zyextend/etc/profiles.conf"

apply_uplink_fw_nat() {
    uif="$1"
    oif="wlan1-vxd"; [ "$uif" = "wlan1-vxd" ] && oif="wlan0-vxd"
    echo 1 > /proc/sys/net/ipv4/ip_forward
    for fam in iptables ip6tables; do
        for chn in INPUT FORWARD; do
            "$fam" -D "$chn" -i "$oif" -m state --state RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || true
            "$fam" -D "$chn" -i "$oif" -j DROP 2>/dev/null || true
            "$fam" -D "$chn" -i "$uif" -m state --state RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || true
            "$fam" -D "$chn" -i "$uif" -j DROP 2>/dev/null || true
            "$fam" -I "$chn" 1 -i "$uif" -m state --state RELATED,ESTABLISHED -j ACCEPT
            "$fam" -I "$chn" 2 -i "$uif" -j DROP
        done
    done
    iptables -t nat -D NAT_POSTROUTING -o "$oif" -j MASQUERADE 2>/dev/null || true
    iptables -t nat -D NAT_POSTROUTING -o "$uif" -j MASQUERADE 2>/dev/null || true
    iptables -t nat -A NAT_POSTROUTING -o "$uif" -j MASQUERADE
}

cmd="$1"
shift

case "$cmd" in
    ping)
        echo "$1" | grep -Eq '^[a-zA-Z0-9]([a-zA-Z0-9.-]{0,61}[a-zA-Z0-9])?$' || exit 2
        exec ping -c 3 -W 2 "$1" 2>&1
        ;;
    nslookup)
        echo "$1" | grep -Eq '^[a-zA-Z0-9]([a-zA-Z0-9.-]{0,61}[a-zA-Z0-9])?$' || exit 2
        exec nslookup "$1" 2>&1
        ;;
    vxd_reconnect)
        uif=$(get_active_uplink)
        ap_if="wlan0"; [ "$uif" = "wlan1-vxd" ] && ap_if="wlan1"
        exec iwpriv "$ap_if" vxd_disassoc 1 2>&1
        ;;
    vxd_disconnect)
        uif=$(get_active_uplink)
        [ -f /tmp/zyextend_udhcpc.pid ] && kill "$(cat /tmp/zyextend_udhcpc.pid)" 2>/dev/null || true
        rm -f /tmp/zyextend_udhcpc.pid
        ifconfig "$uif" down 2>/dev/null || true
        while route del default gw 0.0.0.0 2>/dev/null; do :; done
        rm -f /tmp/zyextend_inet_state
        echo "vxd_disconnected"
        ;;
    vxd_set)
        # $1=band(5|24|auto), $2=ssid, $3=channel, $4=psk, $5=dhcp_mode(dhcp|static), $6=ip, $7=gw, $8=bssid(optional)
        band="$1"; ssid="$2"; ch="$3"; psk="$4"; dmode="${5:-static}"; ip="$6"; gw="$7"; bssid="$8"
        if [ "$band" = "auto" ]; then
            [ "$ch" -le 14 ] 2>/dev/null && band="24" || band="5"
        fi
        if [ "$band" = "5" ]; then
            uif="wlan0-vxd"; oif="wlan1-vxd"; ap_idx=5
            echo "$ch" | grep -Eq '^(36|40|44|48|149|153|157|161)$' || exit 2
        elif [ "$band" = "24" ]; then
            uif="wlan1-vxd"; oif="wlan0-vxd"; ap_idx=1
            echo "$ch" | grep -Eq '^([1-9]|1[0-3])$' || exit 2
        else
            exit 2
        fi
        [ -n "$ssid" ] && [ ${#ssid} -le 32 ] || exit 2
        [ ${#psk} -ge 8 ] && [ ${#psk} -le 63 ] || exit 2
        [ -z "$ip" ] && ip="192.168.1.250"
        [ -z "$gw" ] && gw="192.168.1.1"
        echo "$ip" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$' || exit 2
        echo "$gw" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$' || exit 2

        # Save current state for rollback if available
        [ -f "$STATE_FILE" ] && cp -f "$STATE_FILE" "$PREV_FILE" 2>/dev/null || true

        # Sync same-radio AP channel so AP/STA never mismatch
        /usr/bin/ccctest -f /proc/self/fd/0 >/dev/null 2>&1 <<EOF
RDMNAME config;
REQUEST;
SEL InternetGatewayDevice.LANDevice.1.WLANConfiguration.${ap_idx};
SET Channel uint8 ${ch};
SET AutoChannelEnable boolean 0;
SEND;
EOF

        # Single primary wireless uplink: bring down alternate vxd interface
        ifconfig "$oif" down 2>/dev/null || true
        ifconfig "$uif" down 2>/dev/null || true
        iwpriv "$uif" set_mib opmode=8
        if [ "$band" = "5" ]; then
            iwpriv "$uif" set_mib band=76
            iwpriv "$uif" set_mib use40M=2
        else
            iwpriv "$uif" set_mib band=11
            iwpriv "$uif" set_mib use40M=1
        fi
        iwpriv "$uif" set_mib ampdu=1
        iwpriv "$uif" set_mib authtype=0
        iwpriv "$uif" set_mib encmode=2
        iwpriv "$uif" set_mib psk_enable=2
        iwpriv "$uif" set_mib wpa2_cipher=8
        iwpriv "$uif" set_mib "passphrase=${psk}"
        iwpriv "$uif" set_mib "ssid=${ssid}"
        iwpriv "$uif" set_mib "channel=${ch}"
        ifconfig "$uif" up

        ok=0; t=0
        while [ "$t" -lt 6 ]; do
            sleep 2
            if grep -q "ieee8021x_ctrlport: 1" "/proc/${uif}/sta_info" 2>/dev/null; then
                ok=1; break
            fi
            t=$((t + 1))
        done

        if [ "$ok" -ne 1 ] && [ -f "$PREV_FILE" ]; then
            # Automatic rollback to previous working uplink
            p_band=$(awk -F= '/^ACTIVE_BAND=/{print $2; exit}' "$PREV_FILE")
            p_ssid=$(awk -F= '/^ACTIVE_SSID=/{print $2; exit}' "$PREV_FILE")
            p_ch=$(awk -F= '/^ACTIVE_CH=/{print $2; exit}' "$PREV_FILE")
            p_psk=$(awk -F= '/^ACTIVE_PSK=/{print $2; exit}' "$PREV_FILE")
            p_ip=$(awk -F= '/^ACTIVE_IP=/{print $2; exit}' "$PREV_FILE")
            p_gw=$(awk -F= '/^ACTIVE_GW=/{print $2; exit}' "$PREV_FILE")
            if [ -n "$p_ssid" ] && [ -n "$p_psk" ]; then
                "$0" vxd_set "${p_band:-5}" "$p_ssid" "${p_ch:-48}" "$p_psk" "static" "${p_ip:-192.168.1.250}" "${p_gw:-192.168.1.1}" >/dev/null 2>&1 || true
                echo "vxd_rolled_back" >&2
                exit 1
            fi
        fi

        # Attempt dynamic DHCP if requested (-p pidfile avoids Zyxel BusyBox NULL deref; -b keeps lease renewal daemon)
        [ -f /tmp/zyextend_udhcpc.pid ] && kill "$(cat /tmp/zyextend_udhcpc.pid)" 2>/dev/null || true
        rm -f /tmp/zyextend_udhcpc.pid
        dhcp_ok=0
        if [ "$dmode" = "dhcp" ] && [ -x /var/app/zyextend/bin/udhcpc.sh ]; then
            /bin/udhcpc -i "$uif" -p /tmp/zyextend_udhcpc.pid -b -t 3 -T 2 -s /var/app/zyextend/bin/udhcpc.sh >/tmp/zyextend_udhcpc.log 2>&1 || true
            w=0
            while [ "$w" -lt 8 ]; do
                sleep 1
                cur_ip=$(ifconfig "$uif" 2>/dev/null | awk '/inet addr:/{split($2,a,":"); print a[2]}')
                if [ -n "$cur_ip" ]; then
                    cur_gw=$(route -n 2>/dev/null | awk -v i="$uif" '$1=="0.0.0.0" && $8==i{print $2; exit}')
                    [ -n "$cur_gw" ] && gw="$cur_gw"
                    ip="$cur_ip"
                    dhcp_ok=1
                    break
                fi
                w=$((w + 1))
            done
        fi
        if [ "$dhcp_ok" -ne 1 ]; then
            [ -f /tmp/zyextend_udhcpc.pid ] && kill "$(cat /tmp/zyextend_udhcpc.pid)" 2>/dev/null || true
            rm -f /tmp/zyextend_udhcpc.pid
            ifconfig "$uif" "$ip" netmask 255.255.255.0 up
            while route del default gw 0.0.0.0 2>/dev/null; do :; done
            route add default gw "$gw" dev "$uif" 2>/dev/null || true
        fi

        apply_uplink_fw_nat "$uif"
        fo=$(awk -F= '/^FAILOVER_ENABLED=/{print $2; exit}' "$STATE_FILE" 2>/dev/null)
        printf 'ACTIVE_IFACE=%s\nACTIVE_BAND=%s\nACTIVE_SSID=%s\nACTIVE_CH=%s\nACTIVE_PSK=%s\nACTIVE_DMODE=%s\nACTIVE_IP=%s\nACTIVE_GW=%s\nFAILOVER_ENABLED=%s\n' \
            "$uif" "$band" "$ssid" "$ch" "$psk" "$dmode" "$ip" "$gw" "${fo:-0}" > "$STATE_FILE"
        chmod 600 "$STATE_FILE"
        rm -f /tmp/zyextend_inet_state
        echo "vxd_updated"
        ;;
    ap_toggle)
        # $1=band(24|5), $2=enable(1|0)
        band="$1"; en="$2"
        if [ "$band" = "24" ]; then idx=1; ap_if="wlan1"
        elif [ "$band" = "5" ]; then idx=5; ap_if="wlan0"
        else exit 2; fi
        [ "$en" = "1" ] || [ "$en" = "0" ] || exit 2
        /usr/bin/ccctest -f /proc/self/fd/0 >/dev/null 2>&1 <<EOF
RDMNAME config;
REQUEST;
SEL InternetGatewayDevice.LANDevice.1.WLANConfiguration.${idx};
SET Enable boolean ${en};
SEND;
EOF
        if [ "$en" = "1" ]; then ifconfig "$ap_if" up 2>/dev/null || true
        else ifconfig "$ap_if" down 2>/dev/null || true; fi
        echo "ap_toggled"
        ;;
    profile_save)
        # $1=name, $2=band, $3=ssid, $4=ch, $5=psk(or __KEEP__), $6=dmode, $7=ip, $8=gw, $9=prio, $10=autoconnect, $11=bssid, $12=sec
        name="$1"; band="$2"; ssid="$3"; ch="$4"; psk="$5"; dmode="${6:-static}"; ip="${7:-192.168.1.250}"; gw="${8:-192.168.1.1}"
        prio="${9:-10}"; ac="${10:-1}"; bssid="$11"; sec="${12:-WPA2}"
        echo "$name" | grep -Eq '^[a-zA-Z0-9_-]{1,24}$' || exit 2
        [ "$band" = "5" ] || [ "$band" = "24" ] || exit 2
        touch "$PROF_FILE" && chmod 600 "$PROF_FILE"
        if [ "$psk" = "__KEEP__" ]; then
            psk=$(awk -F'|' -v n="$name" '$1==n{print $5; exit}' "$PROF_FILE")
        fi
        [ ${#psk} -ge 8 ] && [ ${#psk} -le 63 ] || exit 2
        awk -F'|' -v n="$name" '$1!=n' "$PROF_FILE" > "${PROF_FILE}.tmp"
        printf '%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s\n' "$name" "$band" "$ssid" "$ch" "$psk" "$dmode" "$ip" "$gw" "$prio" "$ac" "$bssid" "$sec" >> "${PROF_FILE}.tmp"
        mv -f "${PROF_FILE}.tmp" "$PROF_FILE" && chmod 600 "$PROF_FILE"
        echo "profile_saved"
        ;;
    profile_priority)
        name="$1"; prio="$2"
        echo "$name" | grep -Eq '^[a-zA-Z0-9_-]{1,24}$' || exit 2
        echo "$prio" | grep -Eq '^[0-9]{1,3}$' || exit 2
        [ -f "$PROF_FILE" ] || exit 0
        awk -F'|' -v OFS='|' -v n="$name" -v p="$prio" '$1==n{$9=p} {print}' "$PROF_FILE" > "${PROF_FILE}.tmp"
        mv -f "${PROF_FILE}.tmp" "$PROF_FILE" && chmod 600 "$PROF_FILE"
        echo "profile_priority_updated"
        ;;
    profile_delete)
        name="$1"
        echo "$name" | grep -Eq '^[a-zA-Z0-9_-]{1,24}$' || exit 2
        [ -f "$PROF_FILE" ] || exit 0
        awk -F'|' -v n="$name" '$1!=n' "$PROF_FILE" > "${PROF_FILE}.tmp"
        mv -f "${PROF_FILE}.tmp" "$PROF_FILE" && chmod 600 "$PROF_FILE"
        echo "profile_deleted"
        ;;
    profile_connect)
        name="$1"
        echo "$name" | grep -Eq '^[a-zA-Z0-9_-]{1,24}$' || exit 2
        line=$(awk -F'|' -v n="$name" '$1==n{print; exit}' "$PROF_FILE" 2>/dev/null)
        [ -n "$line" ] || exit 2
        IFS='|' read -r _ band ssid ch psk dmode ip gw _prio _ac _bssid _sec _rest <<EOF
$line
EOF
        exec "$0" vxd_set "$band" "$ssid" "$ch" "$psk" "$dmode" "$ip" "$gw" "$_bssid"
        ;;
    failover_set)
        en="$1"; [ "$en" = "1" ] || [ "$en" = "0" ] || exit 2
        touch "$STATE_FILE" && chmod 600 "$STATE_FILE"
        if grep -q '^FAILOVER_ENABLED=' "$STATE_FILE" 2>/dev/null; then
            sed -i "s/^FAILOVER_ENABLED=.*/FAILOVER_ENABLED=${en}/" "$STATE_FILE"
        else
            printf 'FAILOVER_ENABLED=%s\n' "$en" >> "$STATE_FILE"
        fi
        echo "failover_updated"
        ;;
    led_set)
        # $1=led_name, $2=mode(off|on|timer|netdev|nand|usbdev), $3=arg1, $4=arg2
        led="$1"; mode="$2"; a1="$3"; a2="$4"
        echo "$led" | grep -Eq '^led_[a-z0-9_]+$' || exit 2
        ldir="/sys/class/leds/$led"
        [ -d "$ldir" ] || exit 2
        LED_FILE="/var/app/zyextend/etc/leds.conf"
        case "$mode" in
            off)
                echo none > "$ldir/trigger"
                echo 0 > "$ldir/brightness"
                ;;
            on)
                echo default-on > "$ldir/trigger"
                ;;
            timer)
                echo "$a1" | grep -Eq '^[0-9]+$' && [ "$a1" -ge 50 ] && [ "$a1" -le 5000 ] || a1=500
                echo "$a2" | grep -Eq '^[0-9]+$' && [ "$a2" -ge 50 ] && [ "$a2" -le 5000 ] || a2=500
                echo timer > "$ldir/trigger"
                echo "$a1" > "$ldir/delay_on" 2>/dev/null || true
                echo "$a2" > "$ldir/delay_off" 2>/dev/null || true
                ;;
            netdev)
                case "$a1" in
                    active) a1=$(get_active_uplink) ;;
                    br0|wlan0|wlan1|wlan0-vxd|wlan1-vxd|eth0.2.0|eth0.3.0|eth0.4.0|eth0.5.0) ;;
                    *) exit 2 ;;
                esac
                echo netdev > "$ldir/trigger"
                echo "$a1" > "$ldir/device_name" 2>/dev/null || true
                echo 1 > "$ldir/link" 2>/dev/null || true
                echo 1 > "$ldir/rx" 2>/dev/null || true
                echo 1 > "$ldir/tx" 2>/dev/null || true
                ;;
            nand)
                echo nand-disk > "$ldir/trigger"
                ;;
            usbdev)
                echo usbdev > "$ldir/trigger"
                ;;
            *)
                exit 2
                ;;
        esac
        if [ "${ZYEXTEND_NO_SAVE:-0}" != "1" ]; then
            touch "$LED_FILE" && chmod 600 "$LED_FILE"
            awk -F'|' -v l="$led" '$1!=l' "$LED_FILE" > "${LED_FILE}.tmp"
            printf '%s|%s|%s|%s\n' "$led" "$mode" "$a1" "$a2" >> "${LED_FILE}.tmp"
            mv -f "${LED_FILE}.tmp" "$LED_FILE" && chmod 600 "$LED_FILE"
        fi
        echo "led_updated"
        ;;
    led_preset)
        preset="$1"
        LED_FILE="/var/app/zyextend/etc/leds.conf"
        case "$preset" in
            repeater)
                uif=$(get_active_uplink)
                "$0" led_set led_power_green on
                "$0" led_set led_internet_green netdev "$uif"
                "$0" led_set led_internet_red off
                "$0" led_set led_wifi_24g_orange netdev wlan1
                "$0" led_set led_wifi_5g_orange netdev wlan0
                "$0" led_set led_usb_green usbdev
                "$0" led_set led_xpon_green off
                "$0" led_set led_xpon_red off
                "$0" led_set led_fxs_green off
                "$0" led_set led_fxs_orange off
                ;;
            stealth)
                for d in /sys/class/leds/led_*; do
                    [ -d "$d" ] && "$0" led_set "${d##*/}" off
                done
                ;;
            power_only)
                for d in /sys/class/leds/led_*; do
                    [ -d "$d" ] || continue
                    if [ "${d##*/}" = "led_power_green" ]; then "$0" led_set "${d##*/}" on
                    else "$0" led_set "${d##*/}" off; fi
                done
                ;;
            reset)
                rm -f "$LED_FILE"
                for d in /sys/class/leds/led_*; do
                    [ -d "$d" ] || continue
                    ZYEXTEND_NO_SAVE=1 "$0" led_set "${d##*/}" $([ "${d##*/}" = "led_power_green" ] && echo on || echo off)
                done
                ;;
            *)
                exit 2
                ;;
        esac
        echo "led_preset_applied"
        ;;
    led_apply_saved)
        LED_FILE="/var/app/zyextend/etc/leds.conf"
        [ -f "$LED_FILE" ] || exit 0
        while IFS='|' read -r l m a1 a2; do
            [ -n "$l" ] && ZYEXTEND_NO_SAVE=1 "$0" led_set "$l" "$m" "$a1" "$a2" >/dev/null 2>&1 || true
        done < "$LED_FILE"
        echo "leds_restored"
        ;;
    adblock_set)
        # $1=enable(1|0), $2=comma_sep_custom_domains(optional)
        en="$1"; custom="$2"
        [ "$en" = "1" ] || [ "$en" = "0" ] || exit 2
        ADB_CONF="/var/app/zyextend/etc/adblock.conf"
        ADB_HOSTS="/var/app/zyextend/etc/adblock.hosts"
        if [ "$en" = "1" ]; then
            cat > "$ADB_HOSTS" <<'ADB_EOF'
0.0.0.0 doubleclick.net
0.0.0.0 ad.doubleclick.net
0.0.0.0 pagead2.googlesyndication.com
0.0.0.0 googleadservices.com
0.0.0.0 adservice.google.com
0.0.0.0 analytics.google.com
0.0.0.0 ads.facebook.com
0.0.0.0 ads.tiktok.com
0.0.0.0 telemetry.microsoft.com
0.0.0.0 vortex.data.microsoft.com
0.0.0.0 ads.yahoo.com
0.0.0.0 taboola.com
0.0.0.0 outbrain.com
0.0.0.0 scorecardresearch.com
0.0.0.0 criteo.com
0.0.0.0 pubmatic.com
0.0.0.0 rubiconproject.com
0.0.0.0 openx.net
0.0.0.0 adnxs.com
ADB_EOF
            if [ -n "$custom" ]; then
                echo "$custom" | tr ',' '\n' | while read -r dom; do
                    echo "$dom" | grep -Eq '^[a-zA-Z0-9]([a-zA-Z0-9.-]{0,61}[a-zA-Z0-9])?$' && printf '0.0.0.0 %s\n' "$dom" >> "$ADB_HOSTS"
                done
            fi
            killall dnsmasq 2>/dev/null || true
            sleep 1
            dnsmasq --interface=br0 --addn-hosts="$ADB_HOSTS"
            printf 'ADBLOCK_ENABLED=1\nCUSTOM=%s\n' "$custom" > "$ADB_CONF"
        else
            killall dnsmasq 2>/dev/null || true
            sleep 1
            dnsmasq --interface=br0
            printf 'ADBLOCK_ENABLED=0\nCUSTOM=%s\n' "$custom" > "$ADB_CONF"
        fi
        chmod 600 "$ADB_CONF"
        echo "adblock_updated"
        ;;
    guest_set)
        # $1=enable(1|0), $2=ssid(optional), $3=psk(optional)
        en="$1"; ssid="${2:-AC001-Guest}"; psk="$3"
        [ "$en" = "1" ] || [ "$en" = "0" ] || exit 2
        [ -n "$ssid" ] && [ ${#ssid} -le 32 ] || exit 2
        if [ -n "$psk" ]; then
            [ ${#psk} -ge 8 ] && [ ${#psk} -le 63 ] || exit 2
        fi
        /usr/bin/ccctest -f /proc/self/fd/0 >/dev/null 2>&1 <<EOF
RDMNAME config;
REQUEST;
SEL InternetGatewayDevice.LANDevice.1.WLANConfiguration.3;
SET Enable boolean ${en};
SET SSID string ${ssid};
SET BeaconType string 11i;
SET IEEE11iAuthenticationMode string PSKAuthentication;
SET IEEE11iEncryptionModes string AESEncryption;
SEND;
EOF
        if [ -n "$psk" ]; then
            /usr/bin/ccctest -f /proc/self/fd/0 >/dev/null 2>&1 <<EOF
RDMNAME config;
REQUEST;
SEL InternetGatewayDevice.LANDevice.1.WLANConfiguration.3.PreSharedKey.1;
SET KeyPassphrase string ${psk};
SEND;
EOF
        fi
        if [ "$en" = "1" ]; then
            iwpriv wlan1-vap1 set_mib "ssid=${ssid}" 2>/dev/null || true
            [ -n "$psk" ] && iwpriv wlan1-vap1 set_mib "passphrase=${psk}" 2>/dev/null || true
            brctl addif br0 wlan1-vap1 2>/dev/null || true
            ifconfig wlan1-vap1 up 2>/dev/null || true
            ebtables -D FORWARD -i wlan1-vap1 -o wlan1 -j DROP 2>/dev/null || true
            ebtables -D FORWARD -i wlan1-vap1 -o wlan0 -j DROP 2>/dev/null || true
            ebtables -D FORWARD -i wlan1-vap1 -o eth0+ -j DROP 2>/dev/null || true
            ebtables -A FORWARD -i wlan1-vap1 -o wlan1 -j DROP 2>/dev/null || true
            ebtables -A FORWARD -i wlan1-vap1 -o wlan0 -j DROP 2>/dev/null || true
            ebtables -A FORWARD -i wlan1-vap1 -o eth0+ -j DROP 2>/dev/null || true
        else
            ifconfig wlan1-vap1 down 2>/dev/null || true
            ebtables -D FORWARD -i wlan1-vap1 -o wlan1 -j DROP 2>/dev/null || true
            ebtables -D FORWARD -i wlan1-vap1 -o wlan0 -j DROP 2>/dev/null || true
            ebtables -D FORWARD -i wlan1-vap1 -o eth0+ -j DROP 2>/dev/null || true
        fi
        printf 'GUEST_ENABLED=%s\nGUEST_SSID=%s\n' "$en" "$ssid" > /var/app/zyextend/etc/guest.conf
        chmod 600 /var/app/zyextend/etc/guest.conf
        echo "guest_updated"
        ;;
    usb_ftp)
        en="$1"
        fpass="$2"
        [ "$en" = "1" ] || [ "$en" = "0" ] || exit 2
        killall vsftpd 2>/dev/null || true
        rm -f /tmp/zyextend_ftp_users.db /tmp/zyextend_ftp_pass
        if [ "$en" = "1" ]; then
            lan_ip=$(ifconfig br0 2>/dev/null | awk '/inet addr:/{split($2,a,":"); print a[2]}')
            [ -n "$fpass" ] || fpass=$(/usr/sbin/openssl rand -hex 8)
            mkdir -p /etc/pam.d /tmp/vsftpd_empty && chmod 555 /tmp/vsftpd_empty
            cat > /etc/pam.d/vsftpd <<'PAM_EOF'
auth required /lib/pam_userdb.so db=/tmp/zyextend_ftp_users
account required /lib/pam_userdb.so db=/tmp/zyextend_ftp_users
PAM_EOF
            printf 'zyftp\n%s\n' "$fpass" | /bin/db_load -T -t hash /tmp/zyextend_ftp_users.db
            chmod 600 /tmp/zyextend_ftp_users.db
            printf '%s' "$fpass" > /tmp/zyextend_ftp_pass
            chmod 600 /tmp/zyextend_ftp_pass
            cat > /tmp/zyextend_vsftpd.conf <<FTP_EOF
listen=YES
listen_address=${lan_ip}
anonymous_enable=NO
local_enable=YES
guest_enable=YES
guest_username=nobody
virtual_use_local_privs=YES
write_enable=NO
local_root=/var/mnt
chroot_local_user=YES
allow_writeable_chroot=YES
secure_chroot_dir=/tmp/vsftpd_empty
pam_service_name=vsftpd
background=YES
FTP_EOF
            /bin/vsftpd /tmp/zyextend_vsftpd.conf
        fi
        echo "ftp_updated"
        ;;
    usb_umount)
        dev="$1"
        echo "$dev" | grep -Eq '^sd[a-z][0-9]+$' || exit 2
        while grep -q "^/dev/${dev} " /proc/mounts 2>/dev/null; do
            umount "/dev/$dev" 2>&1 || exit 1
        done
        echo "usb_unmounted"
        ;;
    usb_mount_ro)
        dev="$1"
        echo "$dev" | grep -Eq '^sd[a-z][0-9]+$' || exit 2
        [ -b "/dev/$dev" ] || exit 2
        mnt="/var/mnt/zyextend_${dev}"
        mkdir -p "$mnt"
        mount -o ro "/dev/$dev" "$mnt" 2>&1 || exit 1
        echo "usb_mounted_ro"
        ;;
    set_dns)
        dns1="$1"
        dns2="$2"
        echo "$dns1" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$' || exit 2
        printf 'nameserver %s\n' "$dns1" > /etc/resolv.conf.tmp
        if [ -n "$dns2" ]; then
            echo "$dns2" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$' || { rm -f /etc/resolv.conf.tmp; exit 2; }
            printf 'nameserver %s\n' "$dns2" >> /etc/resolv.conf.tmp
        fi
        mv -f /etc/resolv.conf.tmp /etc/resolv.conf
        echo "dns_updated"
        ;;
    ap_set)
        # $1=band(24|5), $2=ssid, $3=channel, $4=passphrase(optional)
        band="$1"; ssid="$2"; ch="$3"; psk="$4"
        if [ "$band" = "24" ]; then
            idx=1
        elif [ "$band" = "5" ]; then
            idx=5
        else
            exit 2
        fi
        /usr/bin/ccctest -f /proc/self/fd/0 >/dev/null 2>&1 <<EOF
RDMNAME config;
REQUEST;
SEL InternetGatewayDevice.LANDevice.1.WLANConfiguration.${idx};
SET SSID string ${ssid};
SET Channel uint8 ${ch};
SET AutoChannelEnable boolean 0;
SEND;
EOF
        if [ -n "$psk" ]; then
            /usr/bin/ccctest -f /proc/self/fd/0 >/dev/null 2>&1 <<EOF
RDMNAME config;
REQUEST;
SEL InternetGatewayDevice.LANDevice.1.WLANConfiguration.${idx}.PreSharedKey.1;
SET KeyPassphrase string ${psk};
SEND;
EOF
        fi
        echo "ap_updated"
        ;;
    portfwd_add)
        # $1=proto(tcp|udp), $2=ext_port, $3=int_ip, $4=int_port
        proto="$1"; ep="$2"; ip="$3"; ip_port="$4"
        [ "$proto" = "tcp" ] || [ "$proto" = "udp" ] || exit 2
        echo "$ep" | grep -Eq '^[0-9]{1,5}$' && [ "$ep" -ge 1 ] && [ "$ep" -le 65535 ] || exit 2
        echo "$ip_port" | grep -Eq '^[0-9]{1,5}$' && [ "$ip_port" -ge 1 ] && [ "$ip_port" -le 65535 ] || exit 2
        echo "$ip" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$' || exit 2
        uif=$(get_active_uplink)
        iptables -t nat -N ZYEXTEND_PFWD 2>/dev/null || true
        iptables -t nat -C NAT_PREROUTING -i "$uif" -j ZYEXTEND_PFWD 2>/dev/null || iptables -t nat -I NAT_PREROUTING 1 -i "$uif" -j ZYEXTEND_PFWD
        iptables -t nat -A ZYEXTEND_PFWD -p "$proto" --dport "$ep" -j DNAT --to-destination "${ip}:${ip_port}"
        iptables -N ZYEXTEND_FWD 2>/dev/null || true
        iptables -C FORWARD -j ZYEXTEND_FWD 2>/dev/null || iptables -I FORWARD 1 -j ZYEXTEND_FWD
        iptables -A ZYEXTEND_FWD -i "$uif" -p "$proto" -d "$ip" --dport "$ip_port" -j ACCEPT
        echo "portfwd_added"
        ;;
    portfwd_clear)
        iptables -t nat -F ZYEXTEND_PFWD 2>/dev/null || true
        iptables -F ZYEXTEND_FWD 2>/dev/null || true
        echo "portfwd_cleared"
        ;;
    qos_set)
        # $1=rate_kbps
        rate="$1"
        echo "$rate" | grep -Eq '^[0-9]+$' && [ "$rate" -ge 256 ] && [ "$rate" -le 100000 ] || exit 2
        uif=$(get_active_uplink)
        tc qdisc del dev "$uif" root 2>/dev/null || true
        tc qdisc add dev "$uif" root handle 1: htb default 10
        tc class add dev "$uif" parent 1: classid 1:10 htb rate "${rate}kbit" ceil "${rate}kbit"
        tc qdisc add dev "$uif" parent 1:10 handle 10: sfq perturb 10
        echo "qos_applied"
        ;;
    vxd_restore)
        [ -f "$STATE_FILE" ] || exit 0
        grep -q "ieee8021x_ctrlport: 1" /proc/wlan0-vxd/sta_info 2>/dev/null && exit 0
        grep -q "ieee8021x_ctrlport: 1" /proc/wlan1-vxd/sta_info 2>/dev/null && exit 0
        r_band=$(awk -F= '/^ACTIVE_BAND=/{print $2; exit}' "$STATE_FILE")
        r_ssid=$(awk -F= '/^ACTIVE_SSID=/{print $2; exit}' "$STATE_FILE")
        r_ch=$(awk -F= '/^ACTIVE_CH=/{print $2; exit}' "$STATE_FILE")
        r_psk=$(awk -F= '/^ACTIVE_PSK=/{print $2; exit}' "$STATE_FILE")
        r_dmode=$(awk -F= '/^ACTIVE_DMODE=/{print $2; exit}' "$STATE_FILE")
        r_ip=$(awk -F= '/^ACTIVE_IP=/{print $2; exit}' "$STATE_FILE")
        r_gw=$(awk -F= '/^ACTIVE_GW=/{print $2; exit}' "$STATE_FILE")
        [ -n "$r_ssid" ] && [ -n "$r_psk" ] || exit 0
        exec "$0" vxd_set "${r_band:-5}" "$r_ssid" "${r_ch:-48}" "$r_psk" "${r_dmode:-dhcp}" "${r_ip:-192.168.1.250}" "${r_gw:-192.168.1.1}"
        ;;
    qos_clear)
        uif=$(get_active_uplink)
        tc qdisc del dev "$uif" root 2>/dev/null || true
        echo "qos_cleared"
        ;;
    *)
        echo "unsupported_control_command" >&2
        exit 1
        ;;
esac
