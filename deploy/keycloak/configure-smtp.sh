#!/bin/sh
#
# Richtet im Realm radish den Mailserver ein, ueber den Keycloak Mails
# verschickt ("Passwort vergessen", E-Mail-Bestaetigung), und zeigt danach, was
# eingestellt ist. Ein neuer Aufruf ersetzt die alten Angaben.
#
# Aufruf auf dem Server aus deploy/:
#
#   sudo ./keycloak/configure-smtp.sh <host> <port> <absender> [<benutzer>]
#   sudo ./keycloak/configure-smtp.sh smtp.example.de 587 radish@example.de radish@example.de
#
# Mit <benutzer> meldet sich Keycloak am Mailserver an. Das Passwort dazu fragt
# das Skript ab; ohne Terminal liest es die erste Zeile der Standardeingabe. Es
# steht so in keiner Kommandozeile und keiner History.
#
# Verschluesselt wird immer: Port 465 mit TLS ab dem Verbindungsaufbau, jeder
# andere mit STARTTLS.
#
# Einmal genuegt: die Angaben stehen in der Datenbank, und keycloak-config
# laesst sie stehen.
set -eu

usage() {
    echo "Aufruf: $0 <host> <port> <absender> [<benutzer>]" >&2
    exit 1
}

if [ $# -lt 3 ] || [ $# -gt 4 ] || [ -z "$1" ]; then
    usage
fi
HOST="$1"
PORT="$2"
FROM="$3"
SMTP_USER="${4:-}"

case "$PORT" in
    ''|*[!0-9]*) echo "<port> muss eine Zahl sein, nicht \"$PORT\"." >&2; usage ;;
esac
case "$FROM" in
    ?*@?*) ;;
    *) echo "<absender> muss eine E-Mail-Adresse sein, nicht \"$FROM\"." >&2; usage ;;
esac

SSL=false
STARTTLS=true
if [ "$PORT" -eq 465 ]; then
    SSL=true
    STARTTLS=false
fi

PASSWORD=""
if [ -n "$SMTP_USER" ]; then
    if [ -t 0 ]; then
        printf 'Passwort von %s am Mailserver: ' "$SMTP_USER" >&2
        trap 'stty echo' EXIT
        trap 'exit 1' INT TERM
        stty -echo
        IFS= read -r PASSWORD || true
        stty echo
        trap - EXIT INT TERM
        echo >&2
    else
        IFS= read -r PASSWORD || true
    fi
    if [ -z "$PASSWORD" ]; then
        echo "Kein Passwort angegeben, nichts geaendert." >&2
        exit 1
    fi
fi

# Ein Text als JSON-Zeichenkette.
json() {
    printf '"%s"' "$(printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g')"
}

AUTH='"auth": "false"'
if [ -n "$SMTP_USER" ]; then
    AUTH="\"auth\": \"true\", \"user\": $(json "$SMTP_USER"), \"password\": $(json "$PASSWORD")"
fi

KCADM="$(dirname "$0")/kcadm.sh"
# Keycloak aendert nur, was im Dokument steht; der Rest des Realms bleibt.
"$KCADM" update realms/radish -f - <<JSON
{"smtpServer": {
  "host": $(json "$HOST"), "port": "$PORT",
  "from": $(json "$FROM"), "fromDisplayName": "Radish",
  "ssl": "$SSL", "starttls": "$STARTTLS", $AUTH
}}
JSON
echo "Mailserver eingerichtet:"
"$KCADM" get realms/radish --fields 'smtpServer(*)' </dev/null
