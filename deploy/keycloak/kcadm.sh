#!/bin/sh
#
# Ruft kcadm.sh, die Admin-CLI von Keycloak, im laufenden Container "keycloak"
# auf und erledigt das Drumherum: anmelden als admin im Realm master, danach das
# Token wieder loeschen. Alle Argumente gehen unveraendert an kcadm.sh.
#
# Aufruf auf dem Server aus deploy/, mit sudo (Docker und .env brauchen es):
#
#   sudo ./keycloak/kcadm.sh get roles -r radish --fields name
#   sudo ./keycloak/kcadm.sh get-roles -r radish --uusername <benutzer>
#   sudo ./keycloak/kcadm.sh help
#
# Das Passwort ist RADISH_KEYCLOAK_ADMIN_PASSWORD aus deploy/.env; es steht in
# keiner Kommandozeile. Stimmt es nicht mehr, sperrt Keycloak den Admin nach
# fuenf Versuchen voruebergehend (docker/keycloak/haertung.jq).
set -eu

if [ $# -eq 0 ]; then
    echo "Aufruf: $0 <argumente fuer kcadm.sh>, z.B. $0 get roles -r radish --fields name" >&2
    exit 1
fi

# Dort liegen docker-compose.yaml und .env.
cd "$(dirname "$0")/.."

# Wie Compose: die letzte Zeile gilt, Anfuehrungszeichen um den Wert fallen weg.
KC_CLI_PASSWORD="$(sed -n 's/^RADISH_KEYCLOAK_ADMIN_PASSWORD=//p' .env | tail -n 1 \
    | sed -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'\$/\1/")"
if [ -z "$KC_CLI_PASSWORD" ]; then
    echo "RADISH_KEYCLOAK_ADMIN_PASSWORD fehlt in deploy/.env." >&2
    exit 1
fi
# kcadm.sh liest das Passwort aus dieser Variable; "-e" ohne Wert reicht sie weiter.
export KC_CLI_PASSWORD

# Das Token liegt nur waehrend des Aufrufs im Container, je Aufruf in einer
# eigenen Datei. Die Meldungen der Anmeldung erscheinen nur, wenn sie scheitert.
# shellcheck disable=SC2016  # Die Variablen gelten erst im Container.
exec docker compose exec -T -e KC_CLI_PASSWORD keycloak bash -c '
    kcadm=/opt/keycloak/bin/kcadm.sh
    dir="$(mktemp -d)" || exit 1
    trap "rm -rf \"$dir\"" EXIT
    if ! meldung="$("$kcadm" config credentials --config "$dir/config" \
            --server http://localhost:8080 --realm master --user admin 2>&1 </dev/null)"; then
        printf "Anmeldung an Keycloak gescheitert:\n%s\n" "$meldung" >&2
        exit 1
    fi
    unset KC_CLI_PASSWORD
    "$kcadm" "$@" --config "$dir/config"
' kcadm "$@"
