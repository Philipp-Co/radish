# ADR 3: Subsystem `social` ohne direkte Abhaengigkeiten

Status: Angenommen
Datum: 2026-12-23
Bereich: Backend (radish/backend/)

## Kontext

Das Freundesystem (Issue Philipp-Co/radish#39) braucht Spieler (suchen, anzeigen) und
Spiele (eine Einladung eroeffnet eine Lobby). Das Matchmaking importiert schon die
Spielerfunktionen (`radish/backend/api/domain/games/matchmaking.py` importiert
`api.domain.players` ✔). Eine Spielerschicht, die ihrerseits das Matchmaking aufruft,
ergaebe einen Kreis.

Die Architekturtests trennen bisher Schichten und Bereiche unter `interfaces/`, aber nicht
die Themen unter `domain/` voneinander
(`radish/backend/api/tests/architecture/test_architecture.py` ✔).

Plan `radish/backend/tmp/architektur/2026-12-23-backend-freundesystem.md` (nicht
eingecheckt), Entscheidung E1.

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| `domain/social/` benutzt `games` und `players` direkt | direkte Abhaengigkeit | wenig Code; Fremdschluessel raeumen mit auf |
| Alles in `domain/players/` | Umbau des Matchmakings, sonst Kreis | eine einzige Spielerschicht |
| `social` ist in sich abgeschlossen, `interfaces/social/` verbindet | abstrakte Klassen, Aufraeumen von Hand | kein Kreis moeglich; Spiel und Social getrennt aenderbar und testbar |

## Entscheidung

`social` ist in sich abgeschlossen. Es kennt kein anderes Subsystem, und kein anderes
Subsystem unter `domain/` kennt `social`:

- `api/domain/social/` importiert aus `api` nur `api.domain.errors` und
  `api.models.social`.
- `api/models/social/` verweist nur auf sich selbst. Es gibt keinen Fremdschluessel auf
  `Player` oder `Game`; `social.User.id` traegt denselben Wert wie `Player.id`.
- Was `social` von aussen braucht, beschreibt es als abstrakte Klasse (`SocialSearch`,
  `LobbyGateway`). Die Umsetzung liegt in `api/interfaces/social/` und wird beim Aufruf
  hereingereicht. Nur die Interface-Schicht kennt beide Seiten.

So kann kein Kreis entstehen, und die Umsetzung laesst sich austauschen, wie es das Issue
verlangt.

## Folgen

- Braucht `social` etwas Neues von aussen, bekommt es eine Methode an einer abstrakten
  Klasse, keinen Import.
- Die Datenbank raeumt nicht mit auf: Wer ein Spiel beendet oder einen Player loescht, muss
  die Zeilen in `social` ueber die Interface-Schicht mit entfernen.
- Namen und oeffentliche Kennungen ergaenzt `interfaces/social/`; `social` kennt nur Ids.
- `api/interfaces/social/` importiert Rolle und angemeldeten Spieler aus
  `api/interfaces/player/`, nie umgekehrt.
- Zwei Architekturtests sichern die Regel, sobald es den Code gibt:
  `test_social_kennt_kein_anderes_subsystem` und `test_kein_subsystem_kennt_social`.
- `radish/backend/CLAUDE.md` (Abschnitt „Architektur“), die Regeltabelle in
  `radish/backend/README.md` und der Skill `backend-entwickler` werden mit der Umsetzung
  nachgezogen.
- Fuer die uebrigen Themen unter `domain/` aendert sich nichts; sie duerfen einander
  weiter benutzen.
