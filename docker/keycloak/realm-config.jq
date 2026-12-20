# Macht aus dem Realm fuer einen Server (Ausgabe von realm-production.jq) die
# Datei fuer den Abgleich bei jedem Start (docs/adrs/adr_1_keycloak-realm-abgleich-beim-start.md).
# Laeuft beim Bau von docker/keycloak/Dockerfile, Ziel "config":
#
#   jq -f realm-production.jq realm-radish.json | jq -f realm-config.jq
#
# Den Realm anlegen tut weiter Keycloak beim ersten Start (--import-realm),
# samt radish-admin und seinem Passwort. Der Abgleich (keycloak-config-cli)
# bringt danach bei jedem Start Realm-Einstellungen, Clients, Rollen und die
# Rollen der Service-Accounts auf den Stand dieser Datei. Benutzer legt er
# nicht an und loescht er nicht; Spieler und radish-admin stehen deshalb nicht
# darin, Passwoerter auch nicht.

# Keine Passwoerter und kein radish-admin: der Abgleich setzte sonst bei jedem
# Start dessen Passwort zurueck. Es bleiben die Service-Accounts, damit ihre
# Rollen abgeglichen werden.
.users |= map(select(.username != "radish-admin") | del(.credentials))

# Felder, die aus realm-radish.json entfernt wurden, stehen hier leer: der
# Abgleich laesst ein Feld, das in der Datei fehlt, auf dem Server stehen.
# radish-backend hatte bis zum Umbau auf einen reinen Service-Account einen
# Browser-Flow mit Redirect auf /api/login/callback/. Wer kuenftig ein Feld
# aus dem Realm nimmt, traegt es hier ein.
| (.clients[] | select(.clientId == "radish-backend")) |= (
    .redirectUris = []
    | .webOrigins = []
    | .baseUrl = ""
    | .rootUrl = ""
  )

# Keycloaks Platzhalter ${NAME} werden zu $(env:NAME), der Schreibweise des
# Abgleichs. Keycloaks eigene ${role_...} bleiben, wie sie sind.
| walk(if type == "string" then gsub("\\$\\{(?<name>RADISH_[A-Z_]+)\\}"; "$(env:\(.name))") else . end)

# Abbrechen statt still eine Datei zu bauen, die Konten oder Passwoerter
# anfasst oder einen Platzhalter nicht ersetzt.
| if [.users[].username] | sort
    != ["service-account-radish-backend", "service-account-radish-game-server"] then
    error("In der Datei fuer den Abgleich duerfen nur die Service-Accounts stehen.")
  else . end
| if tojson | test("\"credentials\"|\\$\\{RADISH_") then
    error("Die Datei fuer den Abgleich enthaelt Passwoerter oder einen Platzhalter in der Schreibweise von Keycloak.")
  else . end
