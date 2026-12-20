#!/bin/sh
. /var/app/zyextend/bin/lib_auth.sh

if [ "$REQUEST_METHOD" = "GET" ]; then
    sid=$(get_cookie_sid)
    if validate_hex64 "$sid" && [ -f "$SESS_DIR/$sid" ]; then
        now=$(date +%s)
        exp=$(awk -F= '/^EXP=/{print $2; exit}' "$SESS_DIR/$sid")
        if [ -n "$exp" ] && [ "$now" -le "$exp" ]; then
            u=$(awk -F= '/^USER=/{print $2; exit}' "$SESS_DIR/$sid")
            c=$(awk -F= '/^CSRF=/{print $2; exit}' "$SESS_DIR/$sid")
            json_hdr
            printf '\r\n{"authenticated":true,"user":"%s","csrf":"%s"}\n' "$u" "$c"
            exit 0
        fi
    fi
    json_hdr
    printf '\r\n{"authenticated":false}\n'
    exit 0
fi

[ "$REQUEST_METHOD" = "POST" ] || deny_403
body=$(read_body)
action=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="action"{print $2; exit}')

check_rl_bucket() {
    bf="$RL_DIR/$1"
    now="$2"
    if [ -f "$bf" ]; then
        ts=$(awk -F: '{print $1}' "$bf")
        cnt=$(awk -F: '{print $2}' "$bf")
        if [ $((now - ts)) -lt "$RL_WINDOW" ] && [ "${cnt:-0}" -ge "$MAX_FAILS" ]; then
            deny_429
        elif [ $((now - ts)) -ge "$RL_WINDOW" ]; then
            rm -f "$bf"
        fi
    fi
}

inc_rl_bucket() {
    bf="$RL_DIR/$1"
    now="$2"
    cnt=1
    if [ -f "$bf" ]; then
        prev=$(awk -F: '{print $2}' "$bf")
        cnt=$((prev + 1))
    fi
    printf '%s:%s\n' "$now" "$cnt" > "$bf"
}

if [ "$action" = "logout" ]; then
    require_auth
    require_csrf "$body"
    sid=$(get_cookie_sid)
    rm -f "$SESS_DIR/$sid"
    json_hdr
    printf '\r\n{"authenticated":false}\n'
    exit 0
fi

if [ "$action" = "revoke_all" ]; then
    require_auth
    require_csrf "$body"
    rm -f "$SESS_DIR/"*
    json_hdr
    printf '\r\n{"authenticated":false,"revoked_all":true}\n'
    exit 0
fi

if [ "$action" = "passwd" ]; then
    require_auth
    require_csrf "$body"
    cur_pw=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="current_password"{print $2; exit}' | urldecode)
    new_pw=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="new_password"{print $2; exit}' | urldecode)
    [ -n "$cur_pw" ] && [ ${#new_pw} -ge 8 ] && [ ${#new_pw} -le 64 ] || bad_400 "invalid_password_length"

    stored=$(awk -F: -v u="$AUTH_USER" '$1==u{print $2":"$3":"$4; exit}' "$AUTH_FILE" 2>/dev/null)
    scheme=$(echo "$stored" | awk -F: '{print $1}')
    salt=$(echo "$stored" | awk -F: '{print $2}')
    expected=$(echo "$stored" | awk -F: '{print $3}')
    [ "$scheme" = "hmac25" ] && [ "$(hash_pw_iterated "$salt" "$cur_pw")" = "$expected" ] || deny_401

    new_salt=$(/usr/sbin/openssl rand -hex 16)
    new_hash=$(hash_pw_iterated "$new_salt" "$new_pw")
    awk -F: -v u="$AUTH_USER" -v s="$new_salt" -v h="$new_hash" '
        $1==u { printf "%s:hmac25:%s:%s\n", u, s, h; next }
        { print }
    ' "$AUTH_FILE" > "${AUTH_FILE}.tmp"
    chmod 600 "${AUTH_FILE}.tmp"
    mv -f "${AUTH_FILE}.tmp" "$AUTH_FILE"

    # Rotate session & revoke all old sessions
    rm -f "$SESS_DIR/"*
    sid=$(/usr/sbin/openssl rand -hex 32)
    csrf=$(/usr/sbin/openssl rand -hex 16)
    exp=$(($(date +%s) + SESSION_TTL))
    printf 'USER=%s\nEXP=%s\nCSRF=%s\n' "$AUTH_USER" "$exp" "$csrf" > "$SESS_DIR/$sid"
    chmod 600 "$SESS_DIR/$sid"
    json_hdr
    printf '\r\n{"password_changed":true,"sid":"%s","csrf":"%s"}\n' "$sid" "$csrf"
    exit 0
fi

if [ "$action" = "login" ]; then
    validate_host_origin
    user=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="username"{print $2; exit}' | urldecode)
    pass=$(echo "$body" | tr '&' '\n' | awk -F= '$1=="password"{print $2; exit}' | urldecode)
    [ -n "$user" ] && [ -n "$pass" ] || bad_400 "missing_credentials"
    echo "$user" | grep -Eq '^[a-zA-Z0-9_-]{1,32}$' || bad_400 "invalid_username"

    ip=$(echo "${REMOTE_ADDR:-unknown}" | tr -cd '0-9a-fA-F.:')
    now=$(date +%s)
    check_rl_bucket "ip_$ip" "$now"
    check_rl_bucket "user_$user" "$now"

    stored=$(awk -F: -v u="$user" '$1==u{print $2":"$3":"$4; exit}' "$AUTH_FILE" 2>/dev/null)
    scheme=$(echo "$stored" | awk -F: '{print $1}')
    salt=$(echo "$stored" | awk -F: '{print $2}')
    expected=$(echo "$stored" | awk -F: '{print $3}')

    if [ "$scheme" = "hmac25" ] && [ -n "$salt" ] && [ "$(hash_pw_iterated "$salt" "$pass")" = "$expected" ]; then
        rm -f "$RL_DIR/ip_$ip" "$RL_DIR/user_$user"
        sid=$(/usr/sbin/openssl rand -hex 32)
        csrf=$(/usr/sbin/openssl rand -hex 16)
        exp=$((now + SESSION_TTL))
        printf 'USER=%s\nEXP=%s\nCSRF=%s\n' "$user" "$exp" "$csrf" > "$SESS_DIR/$sid"
        chmod 600 "$SESS_DIR/$sid"
        json_hdr
        printf '\r\n{"authenticated":true,"user":"%s","sid":"%s","csrf":"%s"}\n' "$user" "$sid" "$csrf"
        exit 0
    fi

    inc_rl_bucket "ip_$ip" "$now"
    inc_rl_bucket "user_$user" "$now"
    deny_401
fi

bad_400 "unknown_action"
