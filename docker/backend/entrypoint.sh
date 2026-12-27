#!/bin/sh

# Migriert wird vorher vom Service "backend-migrate" (siehe
# docker-compose.yaml, docker/backend-migrate/), das Backend darf das Schema
# gar nicht aendern (Benutzer radish_app, siehe
# docker/backend-db/init/01-roles.sql). Hier nur die Pruefung: fehlt eine
# Migration (oder ist die Datenbank nicht erreichbar), bricht der Container
# ab, statt daphne auf einem veralteten Schema zu starten.
set -e

python manage.py migrate --check

# Timeouts/Limits bewusst explizit statt Daphne-Default:
# --websocket_timeout -1: WebSocket-Verbindungen sollen beliebig lange
#   offen bleiben (die UDP-Bruecke in api/interfaces/player/views/consumers.py.EchoConsumer laeuft,
#   solange das Spiel laeuft -- keine feste Obergrenze gewuenscht).
# --websocket_connect_timeout 30: 30s Zeit fuers Handshake (inkl. der
#   Keycloak-Token-Pruefung in api/interfaces/auth/middleware.py).
# --http-timeout 25: so lange darf eine Anfrage dauern, ab dem Moment, in dem
#   sie ganz empfangen ist; danach 503. Genug fuer den Spielstart (Token und
#   Instanz, je bis zu 5s) und fuer Bilder im Forum, die beim Neukodieren
#   aufeinander warten.
# --application-close-timeout 5: kurz, zum sauberen Beenden nach einem
#   Disconnect.
# --websocket-max-message-size / --websocket-max-frame-size 1024: klein
#   gehalten, um unauthentifizierten Speicherverbrauch durch grosse
#   WebSocket-Nachrichten zu begrenzen.
exec daphne \
    -b 0.0.0.0 \
    -p 8000 \
    --websocket_timeout -1 \
    --websocket_connect_timeout 30 \
    --http-timeout 25 \
    --application-close-timeout 5 \
    --websocket-max-message-size 1024 \
    --websocket-max-frame-size 1024 \
    config.asgi:application
