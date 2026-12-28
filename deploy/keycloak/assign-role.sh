#!/bin/sh
#
# Weist einem Benutzer im Realm radish eine Rolle zu und zeigt danach seine
# Rollen. Hat er sie schon, aendert sich nichts.
#
# Aufruf auf dem Server aus deploy/:
#
#   sudo ./keycloak/assign-role.sh <benutzer> <rolle>
#   sudo ./keycloak/assign-role.sh <benutzer> Admin-Forum
#
# Benutzer und Rollen zeigen list-users.sh und list-roles.sh. Die Rolle steht
# erst im naechsten Token: der Benutzer meldet sich dafuer neu an.
set -eu

if [ $# -ne 2 ] || [ -z "$1" ] || [ -z "$2" ]; then
    echo "Aufruf: $0 <benutzer> <rolle>" >&2
    exit 1
fi

KCADM="$(dirname "$0")/kcadm.sh"
"$KCADM" add-roles -r radish --uusername "$1" --rolename "$2"
echo "Rollen von $1:"
"$KCADM" get-roles -r radish --uusername "$1" --fields name --format csv --noquotes
