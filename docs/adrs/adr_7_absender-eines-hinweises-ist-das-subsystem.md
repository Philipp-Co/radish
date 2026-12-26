# ADR 7: Absender eines Hinweises ist das Subsystem

Status: Angenommen
Datum: 2026-12-26
Bereich: Backend, Frontend (radish/backend/, radish/frontend/)

## Kontext

Ein Hinweis besteht aus `sender`, `created_at` und `payload`, alle drei Text
(`radish/backend/api/domain/notifications/notifications.py` ✔). Bisher war `sender` als Anzeigetext
beschrieben, etwa der Name eines Spielers ✔. Mit den ersten Absendern (Issue Philipp-Co/radish#53)
zeigte sich: Dann weiss der Empfaenger nicht, woher ein Hinweis kommt, und der Name steht doppelt,
weil auch der Text ihn nennt.

Plan `radish/backend/tmp/architektur/2026-12-25-backend-social-notifications.md` (nicht
eingecheckt), Entscheidungen E6 und E7.

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| `sender` ist ein Anzeigetext, z.B. der Spielername | – | der Hinweis nennt seine Herkunft nicht; ein Frontend kann nicht danach unterscheiden |
| `sender` ist das Subsystem oder die Komponente | das Frontend darf ihn nicht mehr roh anzeigen | Herkunft eindeutig, ohne neues Feld; alles Fachliche steht an einer Stelle, im `payload` |

## Entscheidung

`sender` nennt das Subsystem oder die Komponente, die den Hinweis verschickt, z.B. `social.chat`, nie
einen Spieler. Wer was getan hat, steht im `payload`. Das gilt fuer jedes Subsystem, das Hinweise
verschickt.

## Folgen

- Form: `<subsystem>` oder `<subsystem>.<komponente>`, klein geschrieben, benannt wie die Ordner und
  Dateien unter `api/domain/`.
- Jedes Subsystem fuehrt seine Absender als Enumeration an einer Stelle seiner Interface-Schicht.
  Vorbild: `NoticeSender` in `radish/backend/api/interfaces/social/notices.py`. Das Modul
  `notifications` kennt die Namen nicht, es bleibt ohne Abhaengigkeit.
- Die Namen sind Teil der Schnittstelle zum Frontend. Wer einen aendert, aendert beide Seiten.
- Das Frontend zeigt `sender` nicht roh an, sondern nur `payload` und bei Bedarf eine eigene
  Bezeichnung.
- `notify` prueft die Form nicht: ein Spieler namens "anna" saehe gueltig aus. Die Einhaltung prueft
  das Review.
- Signatur, Tabelle und Format des Hinweises bleiben gleich.
