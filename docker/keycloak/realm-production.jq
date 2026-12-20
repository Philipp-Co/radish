# Macht aus dem Realm der Entwicklung (realm-radish.json) den fuer einen Server.
# Laeuft beim Bau von docker/keycloak/Dockerfile; so gibt es nur eine
# Realm-Datei, und was sich zwischen beiden unterscheidet, steht hier: die
# Haertung (Brute-Force-Schutz, Passwortregel, Events), die oeffentlichen
# Adressen, die Secrets und welche Konten es gibt.
#
# Was je Server verschieden oder geheim ist, wird zum Platzhalter ${NAME}.
# Keycloak setzt beim Import (--import-realm) die gleichnamige
# Umgebungsvariable ein (deploy/docker-compose.yaml). Ein Platzhalter ohne
# Variable bliebe als Text stehen -- deploy/docker-compose.yaml verlangt
# deshalb jede davon.
#
# Keycloak importiert nur, solange es den Realm noch nicht gibt. Spaetere
# Aenderungen an den Variablen oder an dieser Datei bringt der Abgleich bei
# jedem Start auf einen laufenden Server (realm-config.jq, Dienst
# keycloak-config; docs/adrs/adr_1_keycloak-realm-abgleich-beim-start.md).

include "haertung";

def client($id): .clients[] | select(.clientId == $id);

# Die Haertung des Realms fuer einen Server. Nur hier, nicht im Realm der
# Entwicklung: dort passen die Testpasswoerter (test-user/test-user) nicht zur
# Passwortregel, und Tests mit falschen Passwoertern sollen kein Konto sperren.
# Den Schutz gegen Passwort-Raten bekommt auch der Realm master (haertung.jq).
def haertung: bruteforce + {
  # Gilt fuer jedes neue oder geaenderte Passwort.
  passwordPolicy: "length(12) and notUsername and notEmail",
  # Logins, Fehlversuche, Registrierungen und Aenderungen in der Konsole, 30 Tage
  # lang; ohne den ganzen geaenderten Datensatz.
  eventsEnabled: true,
  eventsExpiration: 2592000,
  adminEventsEnabled: true,
  adminEventsDetailsEnabled: false
};

# HTTPS fuer alle Anfragen von aussen; der Reverse-Proxy (Caddy) beendet TLS
# und meldet das per X-Forwarded-Proto (KC_PROXY_HEADERS).
.sslRequired = "external"
| . + haertung

# Der Browser-Client (Frontend, PKCE) kehrt nur noch zur oeffentlichen Adresse
# zurueck, nicht mehr zu localhost. Backend und Game-Server sind reine
# Service-Accounts ohne Browser-Flow; bei ihnen ist nur das Secret geheim.
| (client("radish-web")) |= (
    .baseUrl = "${RADISH_PUBLIC_URL}/"
    | .redirectUris = ["${RADISH_PUBLIC_URL}/*"]
    | .webOrigins = ["${RADISH_PUBLIC_URL}"]
  )
| (client("radish-backend")).secret = "${RADISH_KEYCLOAK_BACKEND_CLIENT_SECRET}"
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
| . as $realm
| if (haertung | to_entries | all(.value == $realm[.key])) | not then
    error("Im Produktions-Realm fehlt die Haertung (Brute-Force-Schutz, Passwortregel, Events).")
  else . end
| if ([.users[].username] | sort)
    != ["radish-admin", "service-account-radish-backend", "service-account-radish-game-server"] then
    error("Im Produktions-Realm fehlt radish-admin oder ein Service-Account (Backend, Game-Server).")
  else . end
