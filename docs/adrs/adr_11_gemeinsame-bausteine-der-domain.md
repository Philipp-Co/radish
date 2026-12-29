# ADR 11: Gemeinsame Bausteine der domain

Status: Angenommen
Datum: 2026-12-29
Bereich: Backend (radish/backend/)

## Kontext

ADR 6 erlaubt `models` und `domain` eines unabhaengigen Moduls aus `api` nur das eigene Modul und
`api.domain.errors`. Das Forum kodiert hochgeladene Bilder neu, damit nie die Bytes eines Benutzers gespeichert
werden (`radish/backend/api/domain/forum/images.py` ✔). Das Subsystem „Fraktionen“ (Issue Philipp-Co/radish#89)
braucht dasselbe, darf das Forum aber nicht importieren
(`radish/backend/api/tests/architecture/forum/test_architecture.py` ✔).

Plan `radish/backend/tmp/architektur/2026-12-29-backend-fraktionen.md` (nicht eingecheckt), Entscheidung E1.

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| Baustein nach `api/domain/images.py`, unabhaengige Module duerfen ihn importieren | ADR 6 wird ergaenzt; Architekturtest und Bildtests des Forums aendern sich | eine Stelle fuer sicherheitsrelevanten Code; hoechstens zwei Bilder zugleich im Speicher, gleich aus welchem Modul |
| Kopie je Modul | rund 100 Zeilen doppelt, Korrekturen an jeder Stelle; je Modul ein eigener Zaehler fuer gleichzeitige Bilder | ADR 6 bleibt unveraendert |
| Nur den Kopf der PNG pruefen | gespeichert und ausgeliefert werden die hochgeladenen Bytes samt Metadaten | am wenigsten Code |

## Entscheidung

Neben `api.domain.errors` duerfen auch unabhaengige Module `api.domain.images` importieren. Beide sind gemeinsame
Bausteine: Sie enthalten keine Fachlichkeit, haben keine Tabellen und kennen kein Subsystem. Dieses ADR ergaenzt
ADR 6, das im Uebrigen unveraendert gilt.

## Folgen

- `clean_png` und die Freigabe der Datenbankverbindung ziehen aus `api/domain/forum/` nach `api/domain/images.py`.
  Nur diese Datei benutzt Pillow. Welche Groesse erlaubt ist, gibt das aufrufende Modul vor.
- `api/domain/images.py` importiert aus `api` nur `api.domain.errors`.
- Hochgeladene Bilder neuer Subsysteme gehen durch `clean_png`. Die Bilder fuer das Spiel (Einheiten, Gelaende,
  Effekte) bleiben, wie sie sind.
- Ein weiterer gemeinsamer Baustein braucht wieder eine eigene Entscheidung. Was nur ein Modul braucht, bleibt dort.
- Nachzuziehen mit der Umsetzung: `api/tests/architecture/forum/test_architecture.py` (ein erlaubtes Modul mehr), die
  Bildtests des Forums, `radish/backend/CLAUDE.md` (Abschnitt „Architektur“), `radish/backend/README.md` und die Skills
  `backend-entwickler` und `backend-sicherheitsbeauftragter`.
