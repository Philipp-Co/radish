#!/bin/sh
#
# Zeigt die Rollen im Realm radish, je Zeile Name und Beschreibung.
#
# Aufruf auf dem Server aus deploy/:
#
#   sudo ./keycloak/list-roles.sh
set -eu

if [ $# -ne 0 ]; then
    echo "Aufruf: $0" >&2
    exit 1
fi

exec "$(dirname "$0")/kcadm.sh" get roles -r radish --fields name,description --format csv
