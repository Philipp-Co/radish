# ADR 12: Zwischenspeicher als Baustein der domain

Status: Angenommen
Datum: 2026-12-29
Bereich: Backend (radish/backend/)

## Kontext

Einige Seiten der Community aendern sich selten: Forenregeln, Topics, News, „Radish sucht“ und Fraktionen. Sie sollen aus
Djangos Cache antworten statt aus der Datenbank (Issue Philipp-Co/radish#90).

- Forum und Fraktionen verlangen eine Rolle ✔. Geprueft wird sie in der View, also erst, nachdem `cache_page` schon
  geantwortet haette.
- Admins pflegen diese Seiten im Betrieb ✔ und muessen ihre Aenderung sofort sehen, auch wenn die Dauer 30 Tage betraegt.
- Die Subsysteme kennen einander nicht (ADR 6). ADR 11 verlangt fuer jeden weiteren gemeinsamen Baustein eine eigene
  Entscheidung.
- Das Backend laeuft als ein Prozess ✔. Im Cache `default` zaehlen die Throttles (ADR 9).

Plan `radish/backend/tmp/architektur/2026-12-29-backend-cache.md` (nicht eingecheckt), Entscheidungen E1 und E2.

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| Baustein `api/domain/caching.py`, Schreibfunktionen verwerfen ihren Bereich | ergaenzt ADR 11; vier Architekturtests erlauben ein Modul mehr | Rollen werden immer geprueft, Aenderungen sind sofort sichtbar, eine Stelle fuer die Logik |
| `django.core.cache` direkt in jedem Modul | die Logik gegen veraltete Eintraege steht mehrfach im Code oder fehlt | kein gemeinsamer Baustein |
| `cache_page` an den Views | antwortet vor der Pruefung von Token und Rolle, laesst den Browser mitspeichern | am wenigsten Code, fuer Bereiche mit Rolle unzulaessig (ADR 2) |
| Nur eine Ablaufzeit | Aenderungen erscheinen erst nach bis zu 30 Tagen | kein Verwerfen noetig |
| Gemeinsamer Cache, z.B. Redis | ein weiterer Dienst in Entwicklung und Betrieb | richtig auch bei mehreren Prozessen |

## Entscheidung

Zwischengespeichert wird in der domain, ueber `api.domain.caching`, mit Djangos Cache-Framework im Speicher des Prozesses. Wer
gecachte Daten aendert, verwirft ihren Bereich in derselben Funktion. Neben `api.domain.errors` und `api.domain.images` duerfen
auch unabhaengige Module `api.domain.caching` importieren; dieses ADR ergaenzt damit ADR 6 und ADR 11.

## Folgen

- `cached` liefert einen Eintrag oder laedt ihn, `invalidate` verwirft einen Bereich nach dem Commit. Beide enthalten keine
  Fachlichkeit und kennen kein Subsystem. Unter `api/` benutzt sonst niemand `django.core.cache`, und niemand `cache_page`
  (Architekturtest). Die Throttles von DRF bleiben davon unberuehrt.
- Jeder Bereich gehoert einem Subsystem und beginnt mit dessen Namen. Kein Subsystem verwirft den Bereich eines anderen.
- Gespeichert werden nur fertige Dokumente, die fuer jeden berechtigten Leser gleich sind. Was vom Leser abhaengt, wird nicht
  gecacht. Schluessel entstehen nie aus ungeprueften Parametern: Sonst koennte jeder den Cache von aussen fuellen.
- Die Seiten haben einen eigenen Cache (`pages`), damit sie die Zaehler der Throttles nicht verdraengen.
- Dauern stehen in Umgebungsvariablen `RADISH_CACHE_…`, ihre Defaults in `config/cache_config.py`.
- Wer am Code vorbei schreibt (`seed`, `psql`), startet das Backend danach neu.
- Laeuft das Backend einmal mit mehreren Prozessen, haette jeder eigene Eintraege. Dann braucht es einen gemeinsamen Cache, wie
  bei `CHANNEL_LAYERS` und den Throttles.
- Tests laufen ohne den Cache `pages` (`config/test_runner.py`); wer ihn testet, schaltet ihn ein.
- Nachzuziehen mit der Umsetzung: die `test_architecture.py` von `forum`, `news`, `wanted` und `fraktionen`,
  `radish/backend/CLAUDE.md` (Abschnitt „Architektur“), `radish/backend/README.md` und der Skill `backend-entwickler`.
