# ADR 2: Tokens an den anfordernden Client binden

Status: Angenommen
Datum: 2026-12-20
Bereich: Backend (radish/backend/), game-server (radish/game-server/)

## Kontext

Die Rollen sind Keycloak-Realm-Rollen. Das Backend prueft die Audience `radish-backend`
(`radish/backend/config/settings.py:338` ✔) und die Rolle des Bereichs
(`api/interfaces/auth/roles/realm_roles.py` ✔, `has_player_role.py`,
`has_admin_role.py`, `has_server_role.py` ✔). Von welchem Client ein Token stammt (Klaim
`azp`), prueft es nicht.

`aud: radish-backend` tragen die Tokens von `radish-web` und `radish-game-server`
(Audience-Mapper in `docker/keycloak/realm-radish.json` ✔). Was ein Token darf,
entscheidet damit allein die Realm-Rolle seines Benutzers. Bekommt ein Service-Account
versehentlich `Player` oder `Radish-Admin`, gilt das sofort fuer die ganze API und den
WebSocket. Dasselbe gilt in der Gegenrichtung: Der game-server prueft fuer die
Instanz-API nur die Rolle `Technischer-User-Backend`
(`radish/game-server/instances/interfaces/auth/has_backend_role.py` ✔).

Befund KC4 im Architektur-Review vom 19.12.2026; Plan
`radish/backend/tmp/architektur/2026-12-20-backend-keycloak-bruteforce-client-version.md`
(nicht eingecheckt), Entscheidung E3.

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| `azp` je Bereich in den Rollenklassen pruefen, Rollen bleiben Realm-Rollen | klein: Rollenklassen, Settings, Testtokens | Frontend, Realm und Bestandskonten unveraendert; `test_permissions.py` deckt die Bindung mit ab |
| Client-Rollen von `radish-backend` (`resource_access.radish-backend.roles`) | gross: Realm, Backend, game-server, Frontend; von Hand vergebene Rollen auf dem Server neu vergeben | ein Service-Account mit der Client-Rolle traegt sie weiter in seinem Token; braucht die `azp`-Pruefung trotzdem |
| Im Realm `fullScopeAllowed: false` und Scope-Mappings je Client | mittel: Realm und Abgleich | Schutz unsichtbar im Code, nur gegen einen laufenden Keycloak pruefbar |

## Entscheidung

Jeder Bereich verlangt Rolle **und** anfordernden Client (`azp`), geprueft in der
Rollenklasse des Bereichs:

| Bereich | Rolle | `azp` |
|---|---|---|
| Backend `/api/client/…` und `ws/` | `Player` | `radish-web` |
| Backend `/api/admin/…` | `Radish-Admin` | `radish-web` |
| Backend `/api/servers/…` | `Technischer-User-Server` | `radish-game-server` |
| game-server `/api/instances/…` | `Technischer-User-Backend` | `radish-backend` |

Die Pruefung liegt dort, wo die Rolle schon geprueft wird. Damit schliesst sie die Luecke
ohne Aenderung an Realm oder Frontend, und der bestehende Architekturtest erzwingt sie je
Bereich.

## Folgen

- Ein neuer Bereich braucht eine Rollenklasse mit Rolle und Client, und einen Eintrag in
  `api/tests/architecture/test_permissions.py` (wie bisher).
- Die Client-Ids stehen als feste Settings ohne Umgebungsvariable; sie sind im Realm
  festgelegt und auf jedem Server gleich.
- Testtokens tragen `azp` (`api/tests/helpers.py`).
- Tokens des Passwort-Benutzers `technical-server-user` kommen ueber `radish-web` und
  werden unter `servers/` abgewiesen. `scripts/get-server-token.sh` und
  `scripts/register-server.sh` (Befund H15) sind damit ohne Nutzen.
- Nachzuziehen:
  - `radish/backend/CLAUDE.md` (Abschnitt „Architektur“, Rollen) und
    `radish/backend/README.md` (`auth/`),
  - `radish/game-server/README.md` und `radish/game-server/CLAUDE.md` (`HasBackendRole`),
  - die Skills `backend-entwickler` (Tabelle `api/interfaces/auth/`) und
    `backend-architekt` (Grenze „Rollen und Tokens“).
