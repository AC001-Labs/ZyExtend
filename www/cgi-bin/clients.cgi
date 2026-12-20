#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh
require_auth
json_hdr
printf '\r\n'

leases_json=$(awk '
{
    mac=tolower($1); ip=$2; ttl=$3; host=$4
    gsub(/[^a-zA-Z0-9._-]/,"",host)
    if (ip ~ /^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$/) {
        if (n>0) printf ","
        printf "{\"mac\":\"%s\",\"ip\":\"%s\",\"ttl\":%s,\"hostname\":\"%s\"}", mac, ip, (ttl+0), host
        n++
    }
}' /etc/udhcp_lease 2>/dev/null)

arp_json=$(awk '
NR>1 && $6=="br0" {
    if (n>0) printf ","
    printf "{\"ip\":\"%s\",\"mac\":\"%s\",\"flags\":\"%s\"}", $1, tolower($4), $3
    n++
}' /proc/net/arp 2>/dev/null)

fdb_json=$(brctl showmacs br0 2>/dev/null | awk '
NR>1 && $3=="no" {
    if (n>0) printf ","
    printf "{\"port\":%s,\"mac\":\"%s\",\"age\":\"%s\"}", $1, tolower($2), $4
    n++
}')

printf '{"dhcp_leases":[%s],"arp":[%s],"bridge_clients":[%s]}\n' "$leases_json" "$arp_json" "$fdb_json"
