#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth

if [ "$REQUEST_METHOD" = "GET" ]; then
    usbport_flag=$(cat /proc/realtek/usbport 2>/dev/null | tr -cd '0-9')
    devs=$(for d in /sys/bus/usb/devices/*; do
        [ -r "$d/idVendor" ] || continue
        v=$(cat "$d/idVendor" 2>/dev/null)
        p=$(cat "$d/idProduct" 2>/dev/null)
        prod=$(cat "$d/product" 2>/dev/null | sed 's/"/\\"/g')
        spd=$(cat "$d/speed" 2>/dev/null | tr -cd '0-9')
        printf '{"node":"%s","vendor":"%s","product":"%s","name":"%s","speed_mbps":%s}\n' "${d##*/}" "$v" "$p" "$prod" "${spd:-0}"
    done | awk '{if(n>0) printf ","; printf "%s",$0; n++}')

    parts=$(awk 'NR>2 && $4 ~ /^sd/ {if(n>0) printf ","; printf "{\"name\":\"%s\",\"blocks_kb\":%s}", $4, $3; n++}' /proc/partitions 2>/dev/null)

    mounts=$(awk '$1 ~ /^\/dev\/sd/ {
        dev=$1; sub(/^\/dev\//,"",dev);
        mp=$2; fs=$3; opts=$4;
        mode=(opts ~ /^ro/ || opts ~ /,ro/) ? "ro" : "rw";
        print dev "|" mp "|" fs "|" mode
    }' /proc/mounts 2>/dev/null | while IFS='|' read -r dev mp fs mode; do
        df_line=$(df -k "$mp" 2>/dev/null | awk 'NR==2{print $2" "$3" "$4}')
        tot=$(echo "$df_line" | awk '{print $1}'); used=$(echo "$df_line" | awk '{print $2}'); avail=$(echo "$df_line" | awk '{print $3}')
        printf '{"dev":"%s","mountpoint":"%s","fs":"%s","mode":"%s","total_kb":%s,"used_kb":%s,"avail_kb":%s}\n' \
            "$dev" "$mp" "$fs" "$mode" "${tot:-0}" "${used:-0}" "${avail:-0}"
    done | awk '{if(n>0) printf ","; printf "%s",$0; n++}')

    ftp_on=$(ps | grep -q '[v]sftpd' && echo true || echo false)
    sftp_ok=$([ -x /usr/sbin/sftp-server ] && echo true || echo false)
    json_hdr
    printf '\r\n{"usbport_flag":%s,"ftp_running":%s,"sftp_available":%s,"controllers":[%s],"block_devices":[%s],"mounts":[%s]}\n' "${usbport_flag:-0}" "$ftp_on" "$sftp_ok" "$devs" "$parts" "$mounts"
    exit 0
fi

body=$(read_body)
require_csrf "$body"
action=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="action"{print $2; exit}')

if [ "$action" = "ftp_toggle" ]; then
    en=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="enabled"{print $2; exit}')
    [ "$en" = "1" ] || [ "$en" = "0" ] || bad_400 "invalid_enabled"
    /var/app/zyextend/bin/zyextend_ctl.sh usb_ftp "$en" >/dev/null 2>&1 || bad_400 "ftp_failed"
    json_hdr
    if [ "$en" = "1" ] && [ -r /tmp/zyextend_ftp_pass ]; then
        fpass=$(cat /tmp/zyextend_ftp_pass 2>/dev/null)
        printf '\r\n{"ftp_running":true,"ftp_user":"zyftp","ftp_pass":"%s"}\n' "$fpass"
    else
        printf '\r\n{"ftp_running":false}\n'
    fi
    exit 0
fi

dev=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="dev"{print $2; exit}')
echo "$dev" | grep -Eq '^sd[a-z][0-9]+$' || bad_400 "invalid_device"

if [ "$action" = "umount" ]; then
    /var/app/zyextend/bin/zyextend_ctl.sh usb_umount "$dev" >/dev/null 2>&1 || bad_400 "umount_failed"
    json_hdr
    printf '\r\n{"unmounted":true,"dev":"%s"}\n' "$dev"
    exit 0
fi

if [ "$action" = "mount_ro" ]; then
    /var/app/zyextend/bin/zyextend_ctl.sh usb_mount_ro "$dev" >/dev/null 2>&1 || bad_400 "mount_failed"
    json_hdr
    printf '\r\n{"mounted_ro":true,"dev":"%s"}\n' "$dev"
    exit 0
fi

bad_400 "unknown_action"
