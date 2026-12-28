#!/bin/sh
#
# Zeigt die Benutzer im Realm radish, je Zeile Benutzername, E-Mail-Adresse und
# ob das Konto aktiv ist. Die Service-Accounts sind nicht dabei.
#
# Aufruf auf dem Server aus deploy/:
#
#   sudo ./keycloak/list-users.sh           alle
#   sudo ./keycloak/list-users.sh <teil>    nur die, bei denen <teil> im
#                                           Benutzernamen, in der E-Mail-Adresse
#                                           oder im Namen vorkommt
set -eu

if [ $# -gt 1 ]; then
    echo "Aufruf: $0 [<teil>]" >&2
    exit 1
fi

# max=-1: alle; ohne Angabe liefert Keycloak hoechstens 100.
set -- -q max=-1 ${1:+-q "search=*$1*"}
exec "$(dirname "$0")/kcadm.sh" get users -r radish "$@" --fields username,email,enabled --format csv
