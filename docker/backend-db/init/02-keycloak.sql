-- Ein Schema fuer Keycloak in derselben Datenbank wie die Anwendung -- nur auf
-- dem Server (deploy/docker-compose.yaml), wo eine Postgres-Instanz beide
-- traegt. Lokal hat Keycloak seine eigene Datenbank (Service "keycloak-db" in
-- docker-compose.yaml); dort fehlt RADISH_KEYCLOAK_DB_PASSWORD, und das Skript tut
-- nichts.
--
-- Laeuft wie 01-roles.sql nur auf einem leeren Volume, als POSTGRES_USER,
-- verbunden mit POSTGRES_DB, mit ON_ERROR_STOP.
--
--   keycloak   Besitzer des Schemas keycloak, dort legt Keycloak seine Tabellen
--              selbst an (KC_DB_SCHEMA). Kein Zugriff auf das Schema der
--              Anwendung, so wie radish_owner und radish_app keinen auf dieses
--              haben.
--
-- Das Passwort kommt aus der Umgebung des Containers (\getenv, ab psql 15).

\getenv kc_pw RADISH_KEYCLOAK_DB_PASSWORD

\if :{?kc_pw}
    SELECT current_database() AS db \gset

    CREATE ROLE keycloak LOGIN PASSWORD :'kc_pw';
    -- 01-roles.sql hat CONNECT fuer PUBLIC entzogen.
    GRANT CONNECT ON DATABASE :"db" TO keycloak;

    CREATE SCHEMA keycloak AUTHORIZATION keycloak;
    -- Wie KC_DB_SCHEMA; auch fuer eine Verbindung von Hand (psql als keycloak).
    ALTER ROLE keycloak SET search_path = keycloak;
\else
    \echo 'RADISH_KEYCLOAK_DB_PASSWORD ist nicht gesetzt: kein Schema fuer Keycloak.'
\endif
