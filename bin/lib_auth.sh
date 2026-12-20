#!/bin/sh
# Shared auth, session, CSRF, rate-limit, Host/Origin, and input validation helpers

SESS_DIR="/tmp/zyextend_sessions"
RL_DIR="/tmp/zyextend_ratelimit"
AUTH_FILE="/var/app/zyextend/etc/auth.conf"
SESSION_TTL=900
MAX_FAILS=5
RL_WINDOW=300
MAX_BODY=16384
KDF_ROUNDS=25

mkdir -p "$SESS_DIR" "$RL_DIR" 2>/dev/null
chmod 700 "$SESS_DIR" "$RL_DIR" 2>/dev/null

json_hdr() {
    printf 'Content-Type: application/json\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nX-Frame-Options: DENY\r\n'
}

deny_401() {
    json_hdr
    printf 'Status: 401 Unauthorized\r\n\r\n{"error":"unauthorized"}\n'
    exit 0
}

deny_403() {
    json_hdr
    printf 'Status: 403 Forbidden\r\n\r\n{"error":"forbidden"}\n'
    exit 0
}

deny_413() {
    json_hdr
    printf 'Status: 413 Payload Too Large\r\n\r\n{"error":"payload_too_large"}\n'
    exit 0
}

deny_429() {
    json_hdr
    printf 'Status: 429 Too Many Requests\r\nRetry-After: %s\r\n\r\n{"error":"rate_limited","retry_after":%s}\n' "$RL_WINDOW" "$RL_WINDOW"
    exit 0
}

bad_400() {
    json_hdr
    printf 'Status: 400 Bad Request\r\n\r\n{"error":"%s"}\n' "$1"
    exit 0
}

read_body() {
    cl="${CONTENT_LENGTH:-0}"
    echo "$cl" | grep -Eq '^[0-9]+$' || bad_400 "invalid_content_length"
    [ "$cl" -le "$MAX_BODY" ] || deny_413
    if [ "$cl" -gt 0 ]; then
        head -c "$cl" 2>/dev/null
    fi
}

validate_host_origin() {
    lan_ip=$(ifconfig br0 2>/dev/null | awk '/inet addr:/{split($2,a,":"); print a[2]}')
    [ "$HTTP_HOST" = "$lan_ip" ] || [ "$HTTP_HOST" = "${lan_ip}:443" ] || [ "$HTTP_HOST" = "${lan_ip}:8443" ] || deny_403
    if [ -n "$HTTP_ORIGIN" ]; then
        [ "$HTTP_ORIGIN" = "https://${lan_ip}" ] || [ "$HTTP_ORIGIN" = "https://${lan_ip}:443" ] || [ "$HTTP_ORIGIN" = "https://${lan_ip}:8443" ] || deny_403
    fi
    if [ -n "$HTTP_REFERER" ]; then
        case "$HTTP_REFERER" in
            "https://${lan_ip}/"*|"https://${lan_ip}:443/"*|"https://${lan_ip}:8443/"*) ;;
            *) deny_403 ;;
        esac
    fi
}

get_cookie_sid() {
    for cand in $(echo "$HTTP_COOKIE" | tr ';' '\n' | awk -F= '/^[[:space:]]*ZYEXTEND_SID=/{gsub(/[^0-9a-f]/,"",$2); print $2}'); do
        if validate_hex64 "$cand" && [ -f "$SESS_DIR/$cand" ]; then
            printf '%s' "$cand"
            return 0
        fi
    done
}

validate_hex64() {
    echo "$1" | grep -Eq '^[0-9a-f]{64}$'
}

validate_host_or_ip() {
    echo "$1" | grep -Eq '^[a-zA-Z0-9]([a-zA-Z0-9.-]{0,61}[a-zA-Z0-9])?$'
}

validate_ipv4() {
    echo "$1" | awk -F. 'NF==4 && $1>=0 && $1<=255 && $2>=0 && $2<=255 && $3>=0 && $3<=255 && $4>=0 && $4<=255 && $1~/^[0-9]+$/ && $2~/^[0-9]+$/ && $3~/^[0-9]+$/ && $4~/^[0-9]+$/ {ok=1} END{exit !ok}'
}

validate_ssid() {
    [ ${#1} -ge 1 ] && [ ${#1} -le 32 ] || return 1
    echo "$1" | grep -qE '[`$;"'\''\\]' && return 1
    return 0
}

validate_channel() {
    case "$1" in
        1|2|3|4|5|6|7|8|9|10|11|12|13|36|40|44|48|149|153|157|161) return 0 ;;
        *) return 1 ;;
    esac
}

get_active_uplink() {
    if [ -f /var/app/zyextend/etc/uplink.state ]; then
        st_if=$(awk -F= '/^ACTIVE_IFACE=/{print $2; exit}' /var/app/zyextend/etc/uplink.state 2>/dev/null)
        if [ "$st_if" = "wlan0-vxd" ] || [ "$st_if" = "wlan1-vxd" ]; then
            printf '%s' "$st_if"
            return 0
        fi
    fi
    rt_if=$(route -n 2>/dev/null | awk '$1=="0.0.0.0" && ($8=="wlan0-vxd" || $8=="wlan1-vxd"){print $8; exit}')
    if [ -n "$rt_if" ]; then
        printf '%s' "$rt_if"
        return 0
    fi
    printf 'wlan0-vxd'
}

hash_pw_iterated() {
    # Legacy fallback: $1=salt, $2=password -> 25-round iterated HMAC-SHA256
    h=$(printf '%s:%s' "$1" "$2" | /usr/sbin/openssl dgst -sha256 -hmac "$1" | awk '{print $NF}')
    i=1
    while [ "$i" -lt "$KDF_ROUNDS" ]; do
        h=$(printf '%s' "$h" | /usr/sbin/openssl dgst -sha256 -hmac "$1" | awk '{print $NF}')
        i=$((i + 1))
    done
    printf '%s' "$h"
}

make_pw_pbkdf2() {
    # $1=user, $2=password -> user:pbkdf2_p8:<key_sha256>:<base64_pkcs8_der>
    # Uses OpenSSL 1.0.2n PKCS#8 PBKDF2-HMAC-SHA256 (RFC 2898, 2048 rounds, CSPRNG salt)
    u="$1"; pw="$2"
    tmpk="/tmp/.zy_mk_$$"
    (umask 077; /usr/sbin/openssl ecparam -name prime256v1 -genkey -noout 2>/dev/null | /usr/sbin/openssl pkcs8 -topk8 -nocrypt -out "$tmpk" 2>/dev/null) || { rm -f "$tmpk"; return 1; }
    kh=$(/usr/sbin/openssl dgst -sha256 "$tmpk" | awk '{print $NF}')
    b64=$(printf '%s\n' "$pw" | /usr/sbin/openssl pkcs8 -topk8 -v2 aes-256-cbc -v2prf hmacWithSHA256 -in "$tmpk" -outform DER -passout stdin 2>/dev/null | /usr/sbin/openssl base64 -A)
    rm -f "$tmpk"
    [ -n "$kh" ] && [ -n "$b64" ] || return 1
    printf '%s:pbkdf2_p8:%s:%s\n' "$u" "$kh" "$b64"
}

verify_user_pw() {
    # $1=user, $2=candidate_password
    u="$1"; pw="$2"
    [ -f "$AUTH_FILE" ] || return 1
    stored=$(awk -F: -v u="$u" '$1==u{print $2":"$3":"$4; exit}' "$AUTH_FILE" 2>/dev/null)
    [ -n "$stored" ] || return 1
    scheme=$(echo "$stored" | awk -F: '{print $1}')
    f2=$(echo "$stored" | awk -F: '{print $2}')
    f3=$(echo "$stored" | awk -F: '{print $3}')
    if [ "$scheme" = "pbkdf2_p8" ] && [ -n "$f2" ] && [ -n "$f3" ]; then
        tmpp="/tmp/.zy_vp_$$"
        (umask 077; printf '%s\n' "$f3" | /usr/sbin/openssl base64 -d -A > "$tmpp" 2>/dev/null)
        kh2=$(printf '%s\n' "$pw" | /usr/sbin/openssl pkcs8 -inform DER -in "$tmpp" -passin stdin 2>/dev/null | /usr/sbin/openssl dgst -sha256 | awk '{print $NF}')
        rm -f "$tmpp"
        [ -n "$kh2" ] && [ "$kh2" = "$f2" ] && return 0
        return 1
    elif [ "$scheme" = "hmac25" ] && [ -n "$f2" ] && [ -n "$f3" ]; then
        [ "$(hash_pw_iterated "$f2" "$pw")" = "$f3" ] && return 0
        return 1
    fi
    return 1
}

require_auth() {
    sid=$(get_cookie_sid)
    validate_hex64 "$sid" || deny_401
    sfile="$SESS_DIR/$sid"
    [ -f "$sfile" ] || deny_401
    now=$(date +%s)
    exp=$(awk -F= '/^EXP=/{print $2; exit}' "$sfile")
    [ -n "$exp" ] && [ "$now" -le "$exp" ] || { rm -f "$sfile"; deny_401; }
    AUTH_USER=$(awk -F= '/^USER=/{print $2; exit}' "$sfile")
    AUTH_CSRF=$(awk -F= '/^CSRF=/{print $2; exit}' "$sfile")
    [ -n "$AUTH_USER" ] && [ -n "$AUTH_CSRF" ] || deny_401
    if [ $((exp - now)) -lt $((SESSION_TTL - 30)) ]; then
        new_exp=$((now + SESSION_TTL))
        tmpf="${sfile}.tmp.$$"
        printf 'USER=%s\nEXP=%s\nCSRF=%s\n' "$AUTH_USER" "$new_exp" "$AUTH_CSRF" > "$tmpf"
        chmod 600 "$tmpf"
        mv -f "$tmpf" "$sfile"
    fi
}

require_csrf() {
    [ "$REQUEST_METHOD" = "POST" ] || deny_403
    validate_host_origin
    csrf_val="$HTTP_X_CSRF_TOKEN"
    if [ -z "$csrf_val" ] && [ -n "$1" ]; then
        csrf_val=$(echo "$1" | tr '&' '\n' | awk -F= '$1=="csrf"{print $2; exit}' | tr -cd '0-9a-f')
    fi
    [ -n "$csrf_val" ] && [ "$csrf_val" = "$AUTH_CSRF" ] || deny_403
}

urldecode() {
    awk 'BEGIN{
        for(i=0;i<256;i++) ord[sprintf("%02X",i)]=sprintf("%c",i)
    }
    {
        gsub(/\+/," ")
        s=$0; out=""
        while (match(s, /%[0-9a-fA-F][0-9a-fA-F]/)) {
            out = out substr(s, 1, RSTART-1) ord[toupper(substr(s, RSTART+1, 2))]
            s = substr(s, RSTART+3)
        }
        print out s
    }'
}
