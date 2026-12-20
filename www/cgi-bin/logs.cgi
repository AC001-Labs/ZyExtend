#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth
json_hdr
printf '\r\n'

json_escape_lines() {
    awk '{
        gsub(/\r/, "")
        gsub(/\\/, "\\\\")
        gsub(/"/, "\\\"")
        gsub(/\t/, "  ")
        if (n>0) printf ","
        printf "\"%s\"", $0
        n++
    }'
}

rep_log=$(tail -n 30 /tmp/repeater.log 2>/dev/null | json_escape_lines)
ui_log=$(tail -n 20 /tmp/unlock-ui.log 2>/dev/null | json_escape_lines)
dmesg_log=$(dmesg 2>/dev/null | tail -n 25 | json_escape_lines)

printf '{"repeater_log":[%s],"unlock_log":[%s],"dmesg":[%s]}\n' "$rep_log" "$ui_log" "$dmesg_log"
