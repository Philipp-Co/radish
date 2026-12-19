# Macht aus dem Realm der Entwicklung (realm-radish.json) den fuer einen Server.
# Laeuft beim Bau von docker/keycloak/Dockerfile; so gibt es nur eine
# Realm-Datei, und was sich zwischen beiden unterscheidet, steht hier.
#
# Was je Server verschieden oder geheim ist, wird zum Platzhalter ${NAME}.
# Keycloak setzt beim Import (--import-realm) die gleichnamige
# Umgebungsvariable ein (deploy/docker-compose.yaml). Ein Platzhalter ohne
# Variable bliebe als Text stehen -- deploy/docker-compose.yaml verlangt
# deshalb jede davon.
#
# Keycloak importiert nur, solange es den Realm noch nicht gibt. Spaetere
# Aenderungen an den Variablen oder an dieser Datei erreichen einen laufenden
# Server also nicht mehr; dort aendert man den Realm in der Admin-Konsole.

def client($id): .clients[] | select(.clientId == $id);

# HTTPS fuer alle Anfragen von aussen; der Reverse-Proxy (Caddy) beendet TLS
# und meldet das per X-Forwarded-Proto (KC_PROXY_HEADERS).
.sslRequired = "external"

# Der Browser-Client (Frontend, PKCE) und der des Backends kehren nur noch zur
# oeffentlichen Adresse zurueck, nicht mehr zu localhost.
| (client("radish-web")) |= (
    .baseUrl = "${RADISH_PUBLIC_URL}/"
    | .redirectUris = ["${RADISH_PUBLIC_URL}/*"]
    | .webOrigins = ["${RADISH_PUBLIC_URL}"]
  )
| (client("radish-backend")) |= (
    .baseUrl = "${RADISH_PUBLIC_URL}/"
    | .redirectUris = ["${RADISH_PUBLIC_URL}/api/login/callback/"]
    | .webOrigins = ["${RADISH_PUBLIC_URL}"]
    | .secret = "${RADISH_KEYCLOAK_BACKEND_CLIENT_SECRET}"
  )
| (client("radish-game-server")).secret = "${RADISH_KEYCLOAK_GAME_SERVER_CLIENT_SECRET}"

# Keine Testkonten. Es bleiben die Service-Accounts der Game-Server (ohne ihn
# melden sich keine Instanzen an) und des Backends (ohne ihn startet kein
# Spiel, siehe radish/backend/api/domain/servers/service_token.py) und
# radish-admin mit eigenem Passwort. Spieler registrieren sich selbst.
| .users |= map(select(.username | IN(
    "service-account-radish-game-server", "service-account-radish-backend", "radish-admin"
  )))
| (.users[] | select(.username == "radish-admin")).credentials = [
    {"type": "password", "value": "${RADISH_ADMIN_PASSWORD}", "temporary": false}
  ]

# Abbrechen statt still einen Realm mit Entwicklungswerten zu bauen -- etwa
# wenn realm-radish.json einen Client umbenennt oder neue Werte fuer localhost
# bekommt.
| if (tojson | test("localhost|dev-secret")) then
    error("Der Produktions-Realm enthaelt noch Entwicklungswerte (localhost, *-dev-secret).")
  else . end
| if ([.users[].username] | sort)
    != ["radish-admin", "service-account-radish-backend", "service-account-radish-game-server"] then
    error("Im Produktions-Realm fehlt radish-admin oder ein Service-Account (Backend, Game-Server).")
  else . end
