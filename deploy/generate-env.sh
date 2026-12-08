#!/bin/sh
#
# Schreibt deploy/.env fuer einen Server: den Hostnamen aus dem Aufruf, alle
# Passwoerter und Schluessel zufaellig (64 Hexziffern -- nichts, was Compose,
# eine Shell oder eine Datenbank-URL anders lesen koennte).
#
# Aufruf, auf dem Server aus deploy/:
#
#   ./generate-env.sh radish.example.de     eigene Domain
#   ./generate-env.sh 203.0.113.7           nur eine IPv4: daraus wird
#                                           203-0-113-7.sslip.io, ein Name,
#                                           der auf diese IP aufloest
#
# Bricht ab, wenn es .env schon gibt: die Datenbank uebernimmt die Passwoerter
# ihrer Benutzer beim ersten Start in ihr Volume, neue passten danach nicht mehr.
set -eu

if [ $# -ne 1 ] || [ -z "$1" ]; then
    echo "Aufruf: $0 <hostname oder IPv4>" >&2
    exit 1
fi

ENV_FILE="$(dirname "$0")/.env"
if [ -e "$ENV_FILE" ]; then
    echo "$ENV_FILE gibt es schon; nicht ueberschrieben." >&2
    exit 1
fi

case "$1" in
    *[!0-9.]*) HOST="$1" ;;
    *) HOST="$(echo "$1" | tr . -).sslip.io" ;;
esac

secret() {
    od -An -N32 -tx1 /dev/urandom | tr -d ' \n'
}

# Nur fuer den Besitzer lesbar.
umask 077
cat > "$ENV_FILE" <<EOF
# Erzeugt von generate-env.sh, gelesen von docker-compose.yaml.
# Nicht ins Repository; die Passwoerter gelten ab dem ersten Start.

# Der oeffentliche Name des Servers; Caddy holt das Zertifikat dafuer.
RADISH_HOST=$HOST

# Die Images aus ghcr.io, alle vier aus derselben Revision: "latest" oder
# "sha-<commit>" (empfohlen, dann aendert sich nichts ungefragt).
RADISH_IMAGE_TAG=latest

# Anmeldung am Spiel als Radish-Admin (Benutzer radish-admin).
RADISH_ADMIN_PASSWORD=$(secret)

# Keycloak-Admin-Konsole (Benutzer admin), nur ueber den SSH-Tunnel.
RADISH_KEYCLOAK_ADMIN_PASSWORD=$(secret)

RADISH_DB_ADMIN_PASSWORD=$(secret)
RADISH_DB_OWNER_PASSWORD=$(secret)
RADISH_DB_APP_PASSWORD=$(secret)
RADISH_KEYCLOAK_DB_PASSWORD=$(secret)
RADISH_KEYCLOAK_BACKEND_CLIENT_SECRET=$(secret)
RADISH_KEYCLOAK_GAME_SERVER_CLIENT_SECRET=$(secret)
RADISH_BACKEND_SECRET_KEY=$(secret)
RADISH_GAME_SERVER_SECRET_KEY=$(secret)
EOF

echo "$ENV_FILE geschrieben, Server: https://$HOST/"
