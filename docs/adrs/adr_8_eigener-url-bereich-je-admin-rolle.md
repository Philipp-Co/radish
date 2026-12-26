# ADR 8: Eigener URL-Bereich je Admin-Rolle eines Subsystems

Status: Angenommen
Datum: 2026-12-26
Bereich: Backend (radish/backend/), Frontend (radish/frontend/), Realm (docker/keycloak/)

## Kontext

Das Forum (Issue Philipp-Co/radish#63) bekommt eine eigene Admin-Rolle, `Admin-Forum`. Bisher gibt es
eine Admin-Rolle, `Radish-Admin`, und dazu einen Bereich, `/api/admin/`.
`radish/backend/api/tests/architecture/test_permissions.py` verlangt je URL-Bereich genau eine Rolle an
jeder View ✔ und stellt so sicher, dass keine View ihre Rolle vergisst.

Plan `radish/backend/tmp/architektur/2026-12-26-backend-forum.md` (nicht eingecheckt), Entscheidung E1.

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| Eigener Bereich je Admin-Rolle, z.B. `/api/forum/admin/` | ein eigener Rechtetest je Subsystem; Aktionen, die auch der Autor darf, gibt es zweimal | die Rolle ist am Pfad ablesbar und wird geprueft |
| Im Spielerbereich, die View prueft die Admin-Rolle zusaetzlich | kein Test faengt eine vergessene Rolle: dann verwaltet jeder Spieler | ein Endpunkt je Aktion |
| Unter `/api/admin/` | die Admins des Subsystems brauchen `Radish-Admin` und damit den ganzen Adminbereich | kein neuer Bereich |

## Entscheidung

Bekommt ein Subsystem eine eigene Admin-Rolle, bekommt sie einen eigenen URL-Bereich
`/api/<subsystem>/admin/`, zuerst `/api/forum/admin/`. Was nur mit dieser Rolle geht, liegt dort und
nirgends sonst. So ist an der URL ablesbar, wer sie aufrufen darf, und ein Test sichert es.

## Folgen

- Jede View dort nennt `permission_classes = [IsAuthenticated, Has…Role]` mit der Rolle des Subsystems.
  Die Rolle gilt nur mit einem Token von `radish-web` (ADR 2).
- Die uebrigen Endpunkte eines solchen Subsystems liegen unter `/api/<subsystem>/`, mit einer
  Rollenklasse, die Benutzer und Admins zulaesst, z.B. `Player` oder `Admin-Forum` unter `/api/forum/`.
- Die Rechte prueft ein eigener Test des Subsystems,
  `radish/backend/api/tests/architecture/<subsystem>/test_permissions.py`.
- Rollenklasse und Views liegen im Modul, unter `api/interfaces/<modul>/` (ADR 6), nicht unter
  `api/interfaces/admin/`.
- Darf eine Aktion sowohl der Autor als auch der Admin, gibt es zwei Endpunkte und in der domain zwei
  Funktionen, keinen Schalter „ist Admin“.
- `Radish-Admin` schliesst die Admin-Rolle eines Subsystems nicht ein.
- Subsysteme ohne eigene Admin-Rolle, z.B. `news`, bleiben unter `/api/admin/`.
- Nachzuziehen mit der Umsetzung: die Architekturtests, `radish/backend/CLAUDE.md` (Abschnitt
  „Architektur“), `radish/backend/README.md` und der Skill `backend-entwickler`.
