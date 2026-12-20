---
name: frontend-aufgabe
description: Startet eine Aufgabe im Angular-Frontend von radish in fester Reihenfolge – erst plant der Frontendarchitekt, dann gibt der Nutzer den Plan frei, dann setzt der Frontendentwickler Schritt für Schritt um. Aufruf mit einer Aufgabenbeschreibung, mit dem Pfad eines vorhandenen Plans unter radish/frontend/tmp/architektur/ zum Weitermachen, oder mit Pfad und dem, was fehlt, zurück zum Architekten.
disable-model-invocation: true
argument-hint: <aufgabe> | <pfad zum plan> [was fehlt]
---

# Frontend-Aufgabe: Architekt, Freigabe, Entwickler

Auftrag: $ARGUMENTS

Die Aufgabe läuft in drei Phasen und in dieser Reihenfolge. Eine Phase beginnt erst,
wenn die vorige abgeschlossen ist. Architekt und Entwickler vermischen sich nicht: in
Phase 1 wird kein Code geändert, in Phase 3 wird nicht neu geplant.

## Einstieg

- **Ist der Auftrag nur ein Pfad** zu einem Plan unter `radish/frontend/tmp/architektur/`,
  lies den Plan und mach dort weiter, wo sein Status steht:

  | Status | Weiter mit |
  |---|---|
  | `Entwurf` | Phase 2 (Freigabe) |
  | `Freigegeben (…)` | Phase 3 (Umsetzung), beim ersten Schritt ohne `[x]` |
  | `Umgesetzt` / `Verworfen` | nichts tun, dem Nutzer den Status nennen |
- **Folgt auf den Pfad noch Text** (was fehlt oder sich geändert hat): Rückweg zum
  Architekten (siehe unten), gleich welcher Status. Bei `Verworfen` vorher nachfragen.
- **Sonst** ist der Auftrag eine neue Aufgabe: Phase 1.
- **Ist der Auftrag leer oder unklar**, frag nach, bevor eine Phase beginnt.

## Phase 1: Plan (Frontendarchitekt)

1. Lade den Skill `frontend-architekt` und arbeite genau nach ihm.
2. Ergebnis: ein Plan unter `radish/frontend/tmp/architektur/<JJJJ-MM-TT>-frontend-<thema>.md`
   mit `Status: Entwurf`. Kein Code, kein ADR ohne Rücksprache.
3. Nenne dem Nutzer den Pfad, die Empfehlung, jede Entscheidung mit `Gewählt: offen`,
   die Fragen an das Backend und jeden ADR-Kandidaten.
4. **Halt.** Der Zug endet hier. Bitte den Nutzer, die offenen Entscheidungen zu treffen
   und den Plan freizugeben.

## Phase 2: Freigabe (der Nutzer)

- Antwortet der Nutzer mit Entscheidungen, trag sie als `Gewählt: …` in den Plan ein.
- Will er Änderungen, überarbeitet der Architekt den Plan (Skill `frontend-architekt`);
  der Plan bleibt bzw. fällt auf `Entwurf`, danach wieder **Halt**.
- **Nur bei einem ausdrücklichen Ja** des Nutzers zur Freigabe des Plans („ja“,
  „freigegeben“, „passt, umsetzen“) und wenn jede Entscheidung ein `Gewählt:` hat: setze
  `Status: Freigegeben (<Datum>)`. Zustimmung zu einer einzelnen Entscheidung, Lob oder
  Schweigen ist keine Freigabe. Im Zweifel nachfragen.
- Ein ADR legt der Architekt nur an, wenn der Nutzer dem Kandidaten zugestimmt hat.

## Phase 3: Umsetzung (Frontendentwickler)

Nur bei `Status: Freigegeben`.

1. Lade den Skill `angular-frontend` und arbeite genau nach ihm. Der Plan ist der Auftrag;
   die ADRs, die er nennt, gelten so, wie der Plan es beschreibt.
2. Setze **einen** Schritt um: den ersten ohne `[x]`, der nicht blockiert ist (offene
   Frage an das Backend). Ist der nächste blockiert, sag welcher und warum, und halte an.
3. Prüfe den Schritt, wie Plan und `angular-frontend` es verlangen (Specs, `ng lint`,
   `ng build`, `lizard`). Erst wenn alles grün ist, setze im Plan `[x]`.
4. Berichte, was der Schritt geändert hat und wie er geprüft ist. **Halt.** Der nächste
   Schritt beginnt erst, wenn der Nutzer ihn freigibt.
5. Ist der letzte Schritt abgehakt, setze `Status: Umgesetzt`.

Fehlt etwas oder passt der Plan nicht: Rückweg zum Architekten (siehe unten).

Committet wird nur, wenn der Nutzer es sagt. Am Plan ändert der Entwickler nur die
Häkchen und den Status.

## Rückweg zum Architekten

Ausgelöst wird er, wenn

- der Nutzer meldet, dass im Plan etwas fehlt oder sich geändert hat, in der laufenden
  Sitzung oder mit `/frontend-aufgabe <pfad zum plan> <was fehlt>`, oder
- der Entwickler merkt, dass der Plan nicht passt (eine Annahme stimmt nicht, ein Schritt
  geht nur gegen eine Regel oder ein ADR).

Dann:

1. Der Entwickler hält an und plant nicht im Code um. Ist ein Schritt halb umgesetzt,
   bleibt er ohne `[x]`; nenne dem Nutzer, was davon im Arbeitsbaum liegt. Zurückgebaut
   wird nur auf seine Ansage.
2. Der Architekt überarbeitet den Plan (Skill `frontend-architekt`, Abschnitt
   „Überarbeiten“). Der Plan fällt auf `Status: Entwurf`.
3. Weiter mit Phase 2: Halt, Entscheidungen, neues Ja. Danach Phase 3 beim ersten
   offenen Schritt.
