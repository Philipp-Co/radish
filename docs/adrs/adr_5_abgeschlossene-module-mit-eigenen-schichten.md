# ADR 5: Abgeschlossene Module mit eigenen Schichten

Status: Abgeloest durch adr_6_module-auf-die-schichten-verteilen.md
Datum: 2026-12-24
Bereich: Backend (radish/backend/)

## Kontext

Die News (Issue Philipp-Co/radish#47) sollen ein in sich abgeschlossenes Subsystem sein, dessen
Schichten unter `news/` liegen. Bisher verteilt sich ein Subsystem auf die Schichten von `api`:
`wanted` liegt in `api/domain/wanted/`, `api/models/wanted/` und je einer View unter
`api/interfaces/admin/` und `api/interfaces/public/` ✔. ADR 4 legt den Code oeffentlicher Views
nach `api/interfaces/public/`.

Plan `radish/backend/tmp/architektur/2026-12-24-backend-news.md` (nicht eingecheckt),
Entscheidung E1.

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| Verteilt auf die Schichten von `api`, wie `wanted` | Schichten liegen nicht beim Modul | eine einzige Bauweise |
| `api/<modul>/{models,domain,interfaces}` | zweite Bauweise neben `wanted` und `social`; Migrator-Image kopiert die Modelle einzeln | alles zum Modul an einem Ort; Befehle und CI bleiben gleich |
| Eigene Django-App neben `api` und `web` | beide Settings, zwei Dockerfiles, CI, Werkzeuge und Architekturtests | eigene Migrationen, staerkste Trennung |

## Entscheidung

Ein neues Subsystem ohne Abhaengigkeit zu anderen liegt unter
`api/<modul>/{models,domain,interfaces}`, zuerst `api/news/`. Es gehoert zur Django-App `api`.

## Folgen

- Im Modul gelten dieselben Schichten wie in `api`: models <- domain <- interfaces, die domain
  kennt kein HTTP.
- `models` und `domain` importieren aus `api` nur das eigene Modul und `api.domain.errors`;
  `interfaces` dazu die Rollenklasse seines Bereichs. Nur `api/models/__init__.py` (Laden durch
  Django) und `api/interfaces/urls.py` (Routen) importieren das Modul.
- ADR 4 gilt weiter fuer URL, Rechte und Methoden: Oeffentliches liegt unter
  `/api/public/<modul>/`. Nur der Ablageort seiner Views ist fuer solche Module ein anderer:
  `api/<modul>/interfaces/` statt `api/interfaces/public/`.
- Migrationen liegen weiter in `api/migrations/`.
- `docker/backend-migrate/Dockerfile` kopiert `api/<modul>/__init__.py` und
  `api/<modul>/models/`, sonst bricht der Migrator beim Start ab.
- `wanted` und `social` bleiben, wo sie sind.
- Jedes Modul bekommt Architekturtests fuer seine Grenze.
- Nachzuziehen mit der Umsetzung: `test_architecture.py`, `radish/backend/CLAUDE.md`,
  `radish/backend/README.md` und der Skill `backend-entwickler`.
