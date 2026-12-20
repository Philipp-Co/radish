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
#     (realm-production.jq): gehaertet, ohne Testkonten, Adressen und Secrets
#     als Platzhalter, die beim Import aus der Umgebung kommen.
#
# Ein zweites Image aus derselben Datei, Ziel "config": der Abgleich, der den
# Realm bei jedem Start auf den Stand dieses Images bringt
# (docs/adrs/adr_1_keycloak-realm-abgleich-beim-start.md). Ohne --target entsteht
# Keycloak, die letzte Stage.
#
#   docker build -f docker/keycloak/Dockerfile .                  # Keycloak
#   docker build -f docker/keycloak/Dockerfile --target config .  # Abgleich
#
# Build-Kontext ist die Wurzel des Repositorys (Schriften aus radish/frontend/).
#
# Jedes Basis-Image steht mit Patch-Stand und Digest: Die Tags bei quay.io
# zeigen nach einem Neubau auf ein anderes Image, erst der Digest haelt es
# fest. Keycloak und keycloak-config-cli zusammen anheben, mit denselben Werten
# in docker-compose.yaml (Dienste keycloak und keycloak-config). Den Digest
# nennt `docker buildx imagetools inspect <image>:<tag>`.

# Keycloak fuer beide Stages unten (builder und das Image selbst).
ARG KEYCLOAK_IMAGE=quay.io/keycloak/keycloak:26.8.3@sha256:d4b6ba7b426d96b94d4b47d631d6eaa435c86a4857785491522aec92c51bc222

FROM alpine:3.25.1@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e AS realm
RUN apk add --no-cache jq
COPY docker/keycloak/realm-radish.json docker/keycloak/haertung.jq docker/keycloak/realm-production.jq \
     docker/keycloak/realm-config.jq docker/keycloak/master-config.jq /src/
# Der Dateiname <realm>-realm.json ist der, den Keycloak beim Import erwartet.
# -L /src: realm-production.jq und master-config.jq binden haertung.jq ein.
RUN mkdir /realm && jq -L /src -f /src/realm-production.jq /src/realm-radish.json > /realm/radish-realm.json
# Daraus die Datei fuer den Abgleich: ohne Passwoerter und Spieler.
RUN jq -f /src/realm-config.jq /realm/radish-realm.json > /realm/radish-config.json
# Fuer den Realm master nur der Schutz gegen Passwort-Raten.
RUN jq -n -L /src -f /src/master-config.jq > /realm/master-config.json


# Der Abgleich: keycloak-config-cli, gebaut fuer Keycloak 26.8.1 (fuer 26.8.3
# gibt es keins; der Patch-Unterschied stoert nicht). Adresse und Zugang
# (KEYCLOAK_URL, KEYCLOAK_USER, KEYCLOAK_PASSWORD) und die Platzhalter RADISH_*
# kommen aus der Umgebung (deploy/docker-compose.yaml, Dienst keycloak-config).
FROM adorsys/keycloak-config-cli:6.6.0-26.8.1@sha256:1fafe0823820981c5d33d0e7682a27a817f4a178ab6933387a5c2fca366f92f2 AS config
COPY --from=realm /realm/radish-config.json /realm/master-config.json /config/
# Beide Realms, radish und master; jede Datei nennt ihren Realm selbst.
ENV IMPORT_FILES_LOCATIONS=/config/*.json
# $(env:NAME) in der Datei durch die Umgebungsvariable ersetzen.
ENV IMPORT_VARSUBSTITUTION_ENABLED=true
# Jeder Lauf schreibt den ganzen Stand. Mit Cache ueberspraenge er eine
# unveraenderte Datei, und eine Aenderung in der Admin-Konsole bliebe stehen.
ENV IMPORT_CACHE_ENABLED=false
# Legt Keycloak einen Service-Account an, bekommt er die Standardrolle und
# damit Player. Der Abgleich nimmt sie an den Benutzern dieser Datei (nur die
# Service-Accounts) wieder weg; Spieler behalten sie.
ENV IMPORT_BEHAVIORS_REMOVEDEFAULTROLEFROMUSER=true
# Keycloak ist beim Start des Abgleichs vielleicht noch nicht bereit.
ENV KEYCLOAK_AVAILABILITYCHECK_ENABLED=true
ENV KEYCLOAK_AVAILABILITYCHECK_TIMEOUT=120s


FROM ${KEYCLOAK_IMAGE} AS builder
ENV KC_DB=postgres
ENV KC_HEALTH_ENABLED=true
RUN /opt/keycloak/bin/kc.sh build


FROM ${KEYCLOAK_IMAGE}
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
