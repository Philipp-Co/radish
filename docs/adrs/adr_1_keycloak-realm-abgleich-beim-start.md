# ADR 1: Keycloak-Realm wird bei jedem Start abgeglichen

Status: Angenommen
Datum: 2026-12-20
Bereich: Backend (radish/backend/), Keycloak (docker/keycloak/), Betrieb (deploy/)

## Kontext

Keycloak liest den Realm `radish` aus dem Image nur, solange es ihn noch nicht gibt
(`--import-realm`, `docker/keycloak/Dockerfile:42` ✔; Kommentar in
`docker/keycloak/realm-production.jq` ✔). Jede spaetere Aenderung an
`docker/keycloak/realm-radish.json` oder `realm-production.jq` erreicht einen laufenden
Server deshalb nie. Sie wird dort von Hand in der Admin-Konsole nachgezogen:

- die Haertung (Brute-Force-Schutz, Passwortregeln, Events), `deploy/README.md`
  „Keycloak-Realm haerten“ ✔,
- das Service-Token des Backends fuer die Instanz-API, `deploy/README.md` „Token des
  Backends fuer die Instanz-API nachziehen“ ✔,
- der abgeschaltete Browser-Flow von `radish-backend` (ohne Anleitung),
- Redirect-URIs nach einem Hostname-Wechsel, `deploy/README.md` „Gut zu wissen“ ✔.

Dasselbe gilt in der Entwicklung, weil `keycloak-db` ein eigenes Volume hat
(`docker-compose.yaml` ✔). Repo und Server laufen auseinander, und niemand prueft das
(Befund KC1 im Architektur-Review vom 19.12.2026).

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| `keycloak-config-cli` als Einmal-Container vor Backend und game-server | Fremdwerkzeug und eigenes Image; Version an Keycloak gebunden; braucht den Master-Admin | eine Quelle (`realm-radish.json`); jeder Start bringt den Realm auf Stand |
| eigenes Skript mit `kcadm.sh` | eigener Code, der den Sollzustand ein zweites Mal beschreibt | Realm-JSON und Skript koennen auseinanderlaufen |
| weiter von Hand, mit Pruefung beim Start | wenig Code | Abweichung faellt auf, beheben bleibt Handarbeit |

## Entscheidung

Der Realm `radish` wird bei jedem Start von einem Einmal-Container mit
`keycloak-config-cli` auf den Stand des Repos gebracht, in Entwicklung und Betrieb.
Quelle bleibt allein `docker/keycloak/realm-radish.json`; die Datei fuer den Abgleich
entsteht daraus per jq wie der Produktions-Realm. Angelegt wird der Realm weiter beim
ersten Start per `--import-realm`.

## Folgen

- **Aenderungen am Realm nur noch ueber das Repo.** Was jemand in der Admin-Konsole an
  Realm-Einstellungen, Clients oder Rollen aus dem Repo aendert, ueberschreibt der naechste
  Start; ein von Hand angelegter Mapper an einem solchen Client verschwindet.
- **Von Hand angelegte Rollen und Clients bleiben stehen** (berichtigt am 2026-12-26, vorher
  stand hier das Gegenteil; an einem Test-Keycloak mit `keycloak-config-cli` 6.6.0 ✔). Der
  Abgleich loescht nur, was er selbst angelegt hat und was dann aus dem Repo verschwindet.
  Auf einem neuen Server fehlen sie; was radish braucht, gehoert deshalb ins Repo.
- **Benutzer werden nie abgeglichen oder geloescht.** Die Datei fuer den Abgleich enthaelt
  nur die Service-Accounts (fuer deren Rollen), keine Spieler, nicht `radish-admin` und
  keine Passwoerter.
- **Keycloak und `keycloak-config-cli` werden zusammen angehoben**; ihre Versionen stehen
  nebeneinander.
- **Der Master-Admin aus `RADISH_KEYCLOAK_ADMIN_PASSWORD`** muss auf jedem Server stimmen,
  sonst startet der Abgleich nicht und mit ihm weder Backend noch game-server.
- **Neue Haertung oder neue Clients** gehoeren in `realm-radish.json` bzw.
  `realm-production.jq`; die Handanleitungen in `deploy/README.md` entfallen.
- Nachzuziehen: Absatz „Realm“ in der Root-`CLAUDE.md` und die Grenze „Rollen und Tokens“
  im Skill `backend-architekt` (der Abgleich als zweite Ausgabe des jq). Umsetzung nach
  `radish/backend/tmp/architektur/2026-12-20-backend-keycloak-realm-abgleich.md`
  (nicht eingecheckt).
