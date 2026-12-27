---
name: backend-aufgabe
description: Startet eine Aufgabe im Django-Backend von radish in fester Reihenfolge – erst plant der Backendarchitekt, dann gibt der Nutzer den Plan frei, dann setzt der Backendentwickler Schritt für Schritt um, zuletzt prüft der Sicherheitsbeauftragte das Ergebnis. Aufruf mit einer Aufgabenbeschreibung, mit dem Pfad eines vorhandenen Plans unter radish/backend/tmp/architektur/ zum Weitermachen, oder mit Pfad und dem, was fehlt, zurück zum Architekten.
disable-model-invocation: true
argument-hint: <aufgabe> | <pfad zum plan> [was fehlt]
---

# Backend-Aufgabe: Architekt, Freigabe, Entwickler, Sicherheit

Auftrag: $ARGUMENTS

Die Aufgabe läuft in vier Phasen und in dieser Reihenfolge. Eine Phase beginnt erst,
wenn die vorige abgeschlossen ist. Die Rollen vermischen sich nicht: in Phase 1 wird kein
Code geändert, in Phase 3 wird nicht neu geplant, in Phase 4 wird nichts behoben.

Architekt und Entwickler arbeiten in `radish/backend/`, der Sicherheitsbeauftragte aus der
Repo-Wurzel, wie es die Skills verlangen.

## Einstieg

- **Ist der Auftrag nur ein Pfad** zu einem Plan unter `radish/backend/tmp/architektur/`,
  lies den Plan und mach dort weiter, wo sein Status steht:

  | Status | Weiter mit |
  |---|---|
  | `Entwurf` | Phase 2 (Freigabe) |
  | `Freigegeben (…)` | Phase 3 (Umsetzung), beim ersten Schritt ohne `[x]`; sind alle abgehakt, Phase 4 (Sicherheitsprüfung) |
  | `Umgesetzt` / `Verworfen` | nichts tun, dem Nutzer den Status nennen |
- **Folgt auf den Pfad noch Text** (was fehlt oder sich geändert hat): Rückweg zum
  Architekten (siehe unten), gleich welcher Status. Bei `Verworfen` vorher nachfragen.
- **Ist der Auftrag ein Pfad zu einem Frontend-Plan** unter
  `radish/frontend/tmp/architektur/`, ist er eine neue Aufgabe: Phase 1, mit den offenen
  „Fragen an das Backend“ aus diesem Plan als Auftrag; der Frontend-Plan steht im neuen
  Plan unter `Bezug:`.
- **Sonst** ist der Auftrag eine neue Aufgabe: Phase 1.
- **Ist der Auftrag leer oder unklar**, frag nach, bevor eine Phase beginnt.

## Phase 1: Plan (Backendarchitekt)

1. Lade den Skill `backend-architekt` und arbeite genau nach ihm.
2. Ergebnis: ein Plan unter `radish/backend/tmp/architektur/<JJJJ-MM-TT>-backend-<thema>.md`
   mit `Status: Entwurf`. Kein Code, kein ADR und kein Architekturtest ohne Rücksprache.
3. Nenne dem Nutzer:
   - den Pfad und die Empfehlung,
   - jede Entscheidung mit `Gewählt: offen`,
   - die beantworteten Fragen des Frontends,
   - jeden ADR-Kandidaten,
   - jeden Kandidaten für einen neuen Architekturtest.
4. **Halt.** Der Zug endet hier. Bitte den Nutzer, die offenen Entscheidungen zu treffen
   und den Plan freizugeben.

## Phase 2: Freigabe (der Nutzer)

- Antwortet der Nutzer mit Entscheidungen, trag sie als `Gewählt: …` in den Plan ein.
- Will er Änderungen, überarbeitet der Architekt den Plan (Skill `backend-architekt`);
  der Plan bleibt bzw. fällt auf `Entwurf`, danach wieder **Halt**.
- **Nur bei einem ausdrücklichen Ja** des Nutzers zur Freigabe des Plans („ja“,
  „freigegeben“, „passt, umsetzen“) und wenn jede Entscheidung ein `Gewählt:` hat: setze
  `Status: Freigegeben (<Datum>)`. Zustimmung zu einer einzelnen Entscheidung, Lob oder
  Schweigen ist keine Freigabe. Im Zweifel nachfragen.
- Ein ADR legt der Architekt nur an, wenn der Nutzer dem Kandidaten zugestimmt hat.
- Einen neuen Architekturtest legt der Architekt nur an, wenn der Nutzer dem Kandidaten
  zugestimmt hat. Ist er auf dem heutigen Stand grün, legt er ihn jetzt an; sonst steht
  er als Schritt `Bereich: architekturtests` im Plan und kommt in Phase 3 an die Reihe.
  Bestehende Tests ändert oder entfernt der Architekt nur mit einem ausdrücklichen Ja zu
  genau dieser Änderung.
- Die Antworten auf die Fragen des Frontends trägt der Architekt nicht in den
  Frontend-Plan ein. Er nennt dem Nutzer, welche Fragen dort jetzt beantwortet sind.

## Phase 3: Umsetzung (Backendentwickler)

Nur bei `Status: Freigegeben`.

1. Nimm den ersten Schritt ohne `[x]`, der nicht blockiert ist (offene Frage oder
   Entscheidung, von der er abhängt). Ist der nächste blockiert, sag welcher und warum,
   und halte an.
2. Je nach `Bereich:` des Schritts:
   - **`backend`:** Lade den Skill `backend-entwickler` und arbeite genau nach ihm. Der
     Plan ist der Auftrag; die ADRs, die er nennt, gelten so, wie der Plan es beschreibt.
   - **`architekturtests`:** Den Schritt setzt nicht der Entwickler um, sondern der
     Architekt (Skill `backend-architekt`, Abschnitt „Architekturtests“), und nur, wenn
     der Nutzer dem Test zugestimmt hat. Sonst halte an und frag.
   - **anderer Bereich** (`game-server`, `keycloak`, `deploy`, Schemas): nach der
     `CLAUDE.md` des Unterprojekts und dem Prüfbefehl, den der Schritt nennt. Code unter
     `radish/frontend/` wird hier nie geändert.
3. Setze **einen** Schritt um und prüfe ihn, wie Plan und `backend-entwickler` es
   verlangen: `python manage.py test api web` (oder das betroffene Modul), `mypy`,
   `pylint`, `scripts/lizard.sh`, mit Migration auch `makemigrations --check`. Die
   Architekturtests müssen grün und vom Entwickler unverändert sein. Erst wenn alles
   grün ist, setze im Plan `[x]`.
4. Berichte, was der Schritt geändert hat und wie er geprüft ist. **Halt.** Der nächste
   Schritt beginnt erst, wenn der Nutzer ihn freigibt.
5. Ist der letzte Schritt abgehakt, geht es ohne Halt mit Phase 4 weiter. Der Status bleibt
   bis dahin `Freigegeben`.

Fehlt etwas oder passt der Plan nicht: Rückweg zum Architekten (siehe unten).

Committet wird nur, wenn der Nutzer es sagt. Am Plan ändert der Entwickler nur die
Häkchen.

## Phase 4: Sicherheitsprüfung (Backend-Sicherheitsbeauftragter)

Erst wenn alle Schritte abgehakt sind. Geprüft wird die ganze Aufgabe, nicht nur der letzte
Schritt.

1. Lade den Skill `backend-sicherheitsbeauftragter` und arbeite genau nach ihm. Der Plan
   steht im Bericht unter `Bezug:`. Gibt es zum Plan schon einen Bericht, ist es eine
   Nachprüfung in derselben Datei. Code wird in dieser Phase auf keinen Fall geändert.
2. Nenne dem Nutzer den Pfad des Berichts, das Ergebnis und jedes offene Bedenken.
3. Je nach Ergebnis:
   - **Bericht `Erledigt`** (kein offenes Muss oder Sollte): setze im Plan
     `Status: Umgesetzt`. Hinweise und Altbestand halten den Abschluss nicht auf.
   - **Bericht `Offen`:** **Halt.** Der Plan bleibt `Freigegeben`. Der Nutzer entscheidet
     je Bedenken: beheben (Rückweg zum Architekten, siehe unten) oder das Risiko
     ausdrücklich hinnehmen; das trägt der Sicherheitsbeauftragte im Bericht ein. Sind
     danach alle erledigt oder hingenommen, setze `Status: Umgesetzt`.

## Rückweg zum Architekten

Ausgelöst wird er, wenn

- der Nutzer meldet, dass im Plan etwas fehlt oder sich geändert hat, in der laufenden
  Sitzung oder mit `/backend-aufgabe <pfad zum plan> <was fehlt>`, oder
- der Entwickler merkt, dass der Plan nicht passt (eine Annahme stimmt nicht, ein Schritt
  geht nur gegen eine Regel, ein ADR oder einen Architekturtest), oder
- sich im Frontend-Plan, auf den der Plan antwortet, der Bedarf geändert hat, oder
- der Nutzer ein Bedenken aus der Sicherheitsprüfung beheben lassen will. Der Architekt
  nimmt es mit seiner Nummer (z.B. S1) als neuen Schritt auf; der Bericht steht dabei.

Dann:

1. Der Entwickler hält an und plant nicht im Code um. Ist ein Schritt halb umgesetzt,
   bleibt er ohne `[x]`; nenne dem Nutzer, was davon im Arbeitsbaum liegt. Zurückgebaut
   wird nur auf seine Ansage.
2. Der Architekt überarbeitet den Plan (Skill `backend-architekt`, Abschnitt
   „Überarbeiten“). Der Plan fällt auf `Status: Entwurf`.
3. Weiter mit Phase 2: Halt, Entscheidungen, neues Ja. Danach Phase 3 beim ersten
   offenen Schritt, und am Ende wieder Phase 4 als Nachprüfung.
