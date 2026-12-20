# Die Datei fuer den Abgleich des Realms master (keycloak-config, docker/keycloak/Dockerfile
# Ziel config): nur der Schutz gegen Passwort-Raten, mit denselben Werten wie
# der Realm radish (haertung.jq). Darin liegt allein der Admin der Konsole.
# Alles andere an master laesst der Abgleich stehen: Er aendert nur, was in
# der Datei steht, und loescht nur, was er selbst angelegt hat.
#
#   jq -n -L docker/keycloak -f docker/keycloak/master-config.jq

include "haertung";

{realm: "master"} + bruteforce
