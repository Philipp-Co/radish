# ADR 9: Ratenbegrenzung mit den Throttles von DRF

Status: Angenommen
Datum: 2026-12-27
Bereich: Backend (radish/backend/), Frontend (radish/frontend/)

## Kontext

Benutzer sollen PNGs an ihre Posts im Forum haengen koennen (Issue Philipp-Co/radish#69). Das Issue verlangt
dafuer Rate Limits: Jedes Bild wird neu kodiert und bleibt in der Datenbank, ein einzelnes Konto koennte sonst
Rechenzeit und Speicherplatz aufbrauchen.

- Das Backend begrenzt bisher nirgends, wie oft jemand etwas tut ✔. ADR 4 haelt das fuer den oeffentlichen
  Bereich ausdruecklich fest.
- DRF bringt Throttle-Klassen mit, die je View gesetzt werden ✔. Sie zaehlen im Cache von Django.
- `radish/backend/config/settings.py` richtet keinen Cache ein ✔. Es gilt Djangos Standard, ein Cache im Speicher
  des Prozesses. Das Backend laeuft als ein Prozess ✔.

Plan `radish/backend/tmp/architektur/2026-12-27-backend-post-anhaenge.md` (nicht eingecheckt), Entscheidung E3.

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| Throttles von DRF an einzelnen Views, Zaehler im Speicher | ein Neustart setzt die Zaehler zurueck; nur richtig, solange es ein Prozess ist | keine neue Abhaengigkeit; die Grenze steht an der View neben der Rolle |
| Throttles von DRF fuer alle Views | trifft auch Lobby, Chat und die Aufrufe des game-servers | eine Einstellung, aber keine passende Zahl fuer alle |
| Throttles von DRF mit gemeinsamem Cache, z.B. Redis | ein weiterer Dienst in Entwicklung und Betrieb | richtig auch bei mehreren Prozessen und nach einem Neustart |
| Begrenzung in Caddy | braucht ein eigenes Caddy-Image mit Zusatzmodul; kennt nur Adressen, keine Benutzer | wirkt vor dem Backend, aber nur auf dem Server |
| Selbst in der Datenbank zaehlen | eigener Code, eine Abfrage mehr je Anfrage | genau und dauerhaft |

## Entscheidung

Wo das Backend begrenzt, wie oft ein Benutzer etwas tut, benutzt es die Throttles von DRF, gesetzt mit
`throttle_classes` an der einzelnen View. Gezaehlt wird im Speicher des Prozesses. Das genuegt, um Missbrauch
durch einzelne Konten zu bremsen, und braucht weder einen neuen Dienst noch eine neue Abhaengigkeit.

## Folgen

- Begrenzt wird nur, was dauerhaft Platz oder viel Rechenzeit kostet, zuerst das Hochladen von Anhaengen im Forum.
  `DEFAULT_THROTTLE_CLASSES` bleibt leer.
- Jede Grenze ist eine Unterklasse von `UserRateThrottle` mit eigenem `scope` und eigener `rate`. Sie liegt in
  `api/interfaces/<modul>/throttles.py`; die domain weiss nichts davon. Der `scope` beginnt mit dem Namen des
  Subsystems, denn gleiche Namen teilen sich einen Zaehler.
- Gezaehlt wird je angemeldetem Benutzer, nach der Pruefung von Token und Rolle. Auch eine Anfrage, die danach
  scheitert, zaehlt mit.
- Wer die Grenze erreicht, bekommt 429 mit `Retry-After` und `{"detail": …}`. Die Meldung ist deutsch wie die
  uebrigen; DRF bringt nur eine englische mit. Das Frontend zeigt sie an.
- Die Grenze ist kein genaues Kontingent: Gleichzeitige Anfragen koennen sie knapp ueberschreiten, ein Neustart
  setzt sie zurueck, und Djangos Standard-Cache verwirft Eintraege, sobald es mehr als 300 sind. Was genau
  stimmen muss, z.B. hoechstens 5 Anhaenge je Post, prueft die domain unter einer Sperre.
- Die Grenze greift erst, wenn die Anfrage ganz empfangen ist. Gegen zu grosse Anfragen hilft sie nicht.
- Laeuft das Backend einmal mit mehreren Prozessen, zaehlte jeder fuer sich. Dann braucht es einen gemeinsamen
  Cache, wie bei `CHANNEL_LAYERS`.
- Oeffentliche Endpunkte (ADR 4) bleiben unbegrenzt. Ohne Anmeldung zaehlte DRF je Adresse, und die kommt hinter
  Caddy aus einem Header; das waere eine eigene Entscheidung.
- Tests leeren den Cache in `setUp`, sonst zaehlen sie einander mit.
- Nachzuziehen mit der Umsetzung: `radish/backend/CLAUDE.md` (Abschnitt „Architektur“), `radish/backend/README.md`
  und der Skill `backend-entwickler`. Einen Architekturtest gibt es dafuer nicht.
