#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth

if [ "$REQUEST_METHOD" = "GET" ]; then
    lan_ip=$(ifconfig br0 2>/dev/null | awk '/inet addr:/{split($2,a,":"); print a[2]}')
    lan_mask=$(ifconfig br0 2>/dev/null | awk '/Mask:/{split($4,a,":"); print a[2]}')
    dhcp_start=$(awk '$1=="start"{print $2; exit}' /etc/udhcpd.conf 2>/dev/null)
    dhcp_end=$(awk '$1=="end"{print $2; exit}' /etc/udhcpd.conf 2>/dev/null)
    dns_list=$(awk '$1=="nameserver"{if(n>0) printf ","; printf "\"%s\"",$2; n++}' /etc/resolv.conf 2>/dev/null)
    routes=$(route -n 2>/dev/null | awk 'NR>2 {if(n>0) printf ","; printf "{\"dest\":\"%s\",\"gw\":\"%s\",\"mask\":\"%s\",\"iface\":\"%s\"}",$1,$2,$3,$8; n++}')

    json_hdr
    printf '\r\n{"lan":{"ip":"%s","mask":"%s","dhcp_start":"%s","dhcp_end":"%s"},"dns":[%s],"routes":[%s]}\n' \
        "$lan_ip" "$lan_mask" "$dhcp_start" "$dhcp_end" "$dns_list" "$routes"
    exit 0
fi

body=$(read_body)
require_csrf "$body"
action=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="action"{print $2; exit}')

if [ "$action" = "dns" ]; then
    dns1=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="dns1"{print $2; exit}' | urldecode)
    dns2=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="dns2"{print $2; exit}' | urldecode)
    validate_ipv4 "$dns1" || bad_400 "invalid_dns1"
    if [ -n "$dns2" ]; then
        validate_ipv4 "$dns2" || bad_400 "invalid_dns2"
    fi
    /var/app/zyextend/bin/zyextend_ctl.sh set_dns "$dns1" "$dns2" >/dev/null 2>&1
    json_hdr
    printf '\r\n{"dns_updated":true}\n'
    exit 0
fi

bad_400 "unknown_action"
