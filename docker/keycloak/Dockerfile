# Keycloak fuer einen Server (deploy/docker-compose.yaml). Lokal laeuft das
# unveraenderte Keycloak-Image im Entwicklungsmodus (docker-compose.yaml in der
# Wurzel); dieses hier ist fuer den Betrieb:
#
#   - Produktionsmodus (`start --optimized`) statt `start-dev`, mit Postgres und
#     Health-Checks auf dem Management-Port 9000 -- beides Optionen, die
#     Keycloak beim Bauen festlegt (`kc.sh build`).
#   - Das Login-Theme und die Schriften des Frontends fest im Image, statt sie
#     aus einem Checkout zu mounten.
#   - Der Realm fuer einen Server, aus realm-radish.json erzeugt
#     (realm-production.jq): ohne Testkonten, Adressen und Secrets als
#     Platzhalter, die beim Import aus der Umgebung kommen.
#
# Build-Kontext ist die Wurzel des Repositorys (Schriften aus radish/frontend/).

FROM alpine:3.20 AS realm
RUN apk add --no-cache jq
COPY docker/keycloak/realm-radish.json docker/keycloak/realm-production.jq /src/
# Der Dateiname <realm>-realm.json ist der, den Keycloak beim Import erwartet.
RUN mkdir /realm && jq -f /src/realm-production.jq /src/realm-radish.json > /realm/radish-realm.json


# Dieselbe Version wie in docker-compose.yaml.
FROM quay.io/keycloak/keycloak:26.0 AS builder
ENV KC_DB=postgres
ENV KC_HEALTH_ENABLED=true
RUN /opt/keycloak/bin/kc.sh build


FROM quay.io/keycloak/keycloak:26.0
COPY --from=builder /opt/keycloak/ /opt/keycloak/

# Wie die Mounts in docker-compose.yaml: das Theme, darin die Schriften des
# Frontends. --chown: Keycloak laeuft als Benutzer 1000, und COPY uebernimmt die
# Rechte aus dem Arbeitsverzeichnis, wo manche Dateien nur fuer ihren Besitzer
# lesbar sind.
COPY --chown=1000:0 docker/keycloak/themes/radish/ /opt/keycloak/themes/radish/
COPY --chown=1000:0 radish/frontend/public/fonts/ /opt/keycloak/themes/radish/login/resources/fonts/
COPY --from=realm --chown=1000:0 /realm/radish-realm.json /opt/keycloak/data/import/radish-realm.json

ENTRYPOINT ["/opt/keycloak/bin/kc.sh"]
CMD ["start", "--optimized", "--import-realm"]
