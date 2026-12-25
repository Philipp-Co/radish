# ADR 4: Oeffentlicher Lesebereich ohne Anmeldung

Status: Angenommen
Datum: 2026-12-24
Bereich: Backend (radish/backend/), Frontend (radish/frontend/)

## Kontext

Die Beitraege von „Radish sucht“ (Issue Philipp-Co/radish#45) soll jeder lesen koennen, auch
ohne Anmeldung. Unter `/api/` gibt es das bisher nicht:

- ADR 2 verlangt fuer jeden Bereich eine Rolle und den anfordernden Client.
- `radish/backend/api/tests/architecture/test_permissions.py` verlangt fuer jede DRF-View
  `IsAuthenticated` und die Rolle ihres Bereichs ✔.

Ohne Token antwortet nur `web`, etwa mit `/config.json` ✔.

Plan `radish/backend/tmp/architektur/2026-12-24-backend-radish-sucht.md` (nicht
eingecheckt), Entscheidung E1.

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| Eigener Bereich `/api/public/` | Ausnahme in `test_permissions.py`, ein Bereich mehr | Oeffentliches steht an genau einer Stelle und ist per Test auf Lesen begrenzt |
| Lesen nur mit Anmeldung unter `/api/client/` | widerspricht dem Issue; wer nur `Radish-Admin` hat, kann nicht lesen | keine Ausnahme noetig |
| JSON-View in `web` | fachliche API ausserhalb von `/api/` | geht an den Tests vorbei, statt die Ausnahme zu benennen |

## Entscheidung

Was ohne Anmeldung lesbar sein soll, liegt unter `/api/public/<subsystem>/…`, z.B.
`/api/public/wanted/`, und im Code unter `api/interfaces/public/`. Der Bereich ist die einzige
Ausnahme von ADR 2, und er kann nur lesen. ADR 2 gilt fuer alle anderen Bereiche unveraendert.

Den Ablageort im Code hat ADR 6 geaendert: Oeffentliche Views neuer Subsysteme liegen in
`api/interfaces/<modul>/`. In `api/interfaces/public/` bleiben die von `wanted`. URL, Rechte und
Methoden gelten unveraendert, auch die Folgen unten.

## Folgen

- Jede View dort setzt `authentication_classes = []` und `permission_classes = [AllowAny]` und
  bietet nur GET an. Ein mitgeschicktes Token wird nicht geprueft; auch ein abgelaufenes
  fuehrt nicht zu 401.
- Geschrieben wird weiter nur in den Bereichen mit Rolle.
- Eine View dort liefert nur Daten, die zur Veroeffentlichung bestimmt sind: keine
  Spielerdaten, keine Kennungen, keine Zugangsdaten.
- `api/interfaces/public/` und die Bereiche `admin`, `player` und `servers` importieren
  einander nicht. Was mehrere brauchen, gehoert nach `domain/`.
- Der URL-Pfad nennt nach `public/` immer das Subsystem.
- Eine Ratenbegrenzung gibt es nicht. Eine View mit teurer Abfrage braucht dort eine eigene
  Loesung.
- Nachzuziehen mit der Umsetzung: `test_permissions.py` und `test_architecture.py`,
  `radish/backend/CLAUDE.md` (Abschnitt „Architektur“), `radish/backend/README.md` und der
  Skill `backend-entwickler`.
