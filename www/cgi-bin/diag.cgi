#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth
body=$(read_body)
require_csrf "$body"

tool=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="tool"{print $2; exit}' | urldecode)
target=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="target"{print $2; exit}' | urldecode)

validate_host_or_ip "$target" || bad_400 "invalid_target"
case "$tool" in
    ping|nslookup) ;;
    *) bad_400 "unsupported_tool" ;;
esac

out=$(/var/app/zyextend/bin/zyextend_ctl.sh "$tool" "$target" 2>&1)
esc=$(printf '%s\n' "$out" | awk '{gsub(/\r/,""); gsub(/\\/,"\\\\"); gsub(/"/,"\\\""); if(n>0) printf "\\n"; printf "%s",$0; n++}')
json_hdr
printf '\r\n{"tool":"%s","target":"%s","output":"%s"}\n' "$tool" "$target" "$esc"
