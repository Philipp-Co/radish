# ADR 6: Module auf die Schichten verteilen

Status: Angenommen
Datum: 2026-12-25
Bereich: Backend (radish/backend/)

## Kontext

ADR 5 legt ein neues unabhaengiges Subsystem unter `api/<modul>/{models,domain,interfaces}` ab. So
entstanden `news`, `impressum`, `datenschutz` und `lizenzen` ✔. Daneben liegen `social` und `wanted`
verteilt unter `api/models/`, `api/domain/` und `api/interfaces/` ✔, es gibt also zwei Bauweisen.

Die Notifications (Issue Philipp-Co/radish#42) waren zuerst nach ADR 5 gebaut. Der Nutzer hat das
abgelehnt: Die Schichten sollen aussen stehen, das Modul darunter.

Plan `radish/backend/tmp/architektur/2026-12-25-backend-notifications.md` (nicht eingecheckt).

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| Bei ADR 5 bleiben | zwei Bauweisen, neue Module in der vom Nutzer abgelehnten | alles zum Modul an einem Ort |
| Neue Module verteilen, vorhandene belassen | zwei Bauweisen, bis die vier umziehen | eine Bauweise fuer alles Neue; allgemeine Schichtregeln und Migrator-Image gelten ohne Zutun |
| Neue Module verteilen, die vier sofort umziehen | Umbau von Code, Tests und Migrator-Image ohne neues Verhalten | sofort eine einzige Bauweise |

## Entscheidung

Jedes neue Subsystem liegt unter `api/models/<modul>/`, `api/domain/<modul>/` und
`api/interfaces/<modul>/`, zuerst `notifications`: Die Schicht steht aussen, das Modul darunter. Das
gilt auch fuer Subsysteme, die andere benutzen (praezisiert mit Issue Philipp-Co/radish#50). Die vier
Module nach ADR 5 ziehen ebenfalls dorthin um. Dieses ADR loest ADR 5 ab.

## Folgen

- Eine Schicht, die das Modul nicht braucht, wird nicht angelegt. Modul heisst das Subsystem, nicht
  die Rolle: Fuer ein neues Subsystem kommen keine Views nach `api/interfaces/admin/`, `player/` oder
  `public/`. Diese Ordner behalten ihre Rollen und die Views, die schon dort liegen; wer ein
  vorhandenes Thema erweitert, bleibt an dessen Ort.
- URL und Rolle folgen weiter dem Bereich (`/api/client/`, `/api/admin/`, `/api/servers/`,
  `/api/public/`). Die Rollenklasse importiert das Modul aus dem Bereich, nie umgekehrt.
- Ein Modul ohne Abhaengigkeit zu anderen bleibt trotzdem unabhaengig: `models` und `domain`
  importieren aus `api` nur das eigene Modul und `api.domain.errors`, `interfaces` dazu die
  Rollenpruefung seines Bereichs. Was es sonst von aussen braucht, wird ihm hereingereicht, wie bei
  `social` (ADR 3) und in `api/interfaces/routing.py` fuer die Notifications.
- Kein anderes Thema unter `domain/` importiert ein solches Modul; andere Subsysteme rufen es aus
  ihrer Interface-Schicht auf.
- Die allgemeinen Schichtregeln in `test_architecture.py` gelten ohne Zutun. Fuer die Grenze eines
  unabhaengigen Moduls kommen eigene Architekturtests dazu.
- `docker/backend-migrate/Dockerfile` kopiert `api/models/` ganz und bleibt unveraendert.
- ADR 4 gilt weiter fuer URL, Rechte und Methoden oeffentlicher Endpunkte. Die Views eines Moduls
  liegen in `api/interfaces/<modul>/`, auch die oeffentlichen; insoweit ersetzt dieses ADR den
  Ablageort aus ADR 4.
- Tests liegen unter `api/tests/domain/<modul>/` und `api/tests/interfaces/<modul>/`.
- `news`, `impressum`, `datenschutz` und `lizenzen` sind mit Issue Philipp-Co/radish#50 umgezogen. Ihre
  Architekturtests gelten mit den neuen Pfaden weiter, die Kopierzeilen im Migrator-Image entfallen.
- `test_api_hat_nur_die_schichten` prueft, dass direkt unter `api/` kein weiteres Paket entsteht.
