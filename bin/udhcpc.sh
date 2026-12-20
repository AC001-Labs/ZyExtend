#!/bin/sh
# Minimal BusyBox udhcpc script for wlan0-vxd / wlan1-vxd
case "$1" in
    bound|renew)
        [ -n "$ip" ] && [ -n "$interface" ] && ifconfig "$interface" "$ip" ${subnet:+netmask $subnet} up
        if [ -n "$router" ]; then
            while route del default gw 0.0.0.0 2>/dev/null; do :; done
            for r in $router; do
                route add default gw "$r" dev "$interface" 2>/dev/null && break
            done
        fi
        if [ -n "$dns" ]; then
            : > /etc/resolv.conf.tmp
            for d in $dns; do
                printf 'nameserver %s\n' "$d" >> /etc/resolv.conf.tmp
            done
            mv -f /etc/resolv.conf.tmp /etc/resolv.conf
        fi
        ;;
esac
exit 0
