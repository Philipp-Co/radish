# ADR 10: Abhaengigkeiten fest anpinnen

Status: Angenommen
Datum: 2026-12-28
Bereich: gesamtes Repository (Backend, game-server, Frontend, C-Teil, Images, CI, Betrieb)

## Kontext

Ein Teil der externen Abhaengigkeiten hat keine feste Version (Issue Philipp-Co/radish#76). Derselbe Commit kann
deshalb heute und morgen verschiedene Staende enthalten.

- In `radish/backend/requirements.txt` stehen nur die direkten Pakete. 23 von 37 installierten Paketen haben keine
  feste Version, darunter `cryptography` und `PyJWT`; im game-server sind es 4 von 18 ✔.
- Mehrere Images nennen nur Haupt- oder Nebenversion, z.B. `postgres:16-alpine` und `python:3.14-alpine` ✔. Die CI
  bindet ihre Actions nur mit der Hauptversion ein ✔.
- Die Bibliotheken des C-Teils stehen dagegen auf festen Commits (`scripts/fetch-deps.sh`), die Pakete des Frontends
  in `package-lock.json` ✔.

Eine Pruefung auf Sicherheitsluecken sagt nur dann etwas ueber den ausgelieferten Stand, wenn dieser feststeht.

## Optionen

| Option | Preis | Folgen |
|---|---|---|
| Alles fest anpinnen | neue Versionen kommen nur durch eine bewusste Aenderung; bleibt sie aus, fehlen Sicherheitsupdates | der Stand steht im Repository, jede Aenderung ist ein Commit und laeuft durch die CI |
| Nur direkte Abhaengigkeiten anpinnen (bisher) | mitgebrachte Pakete aendern sich unbemerkt | weniger Zeilen zu pflegen |
| Nur Hauptversionen festlegen | Fehler durch neue Versionen treffen einen beliebigen Build | Updates kommen von selbst |

## Entscheidung

Jede externe Abhaengigkeit, aus der radish gebaut, geprueft oder ausgeliefert wird, steht mit fester Version im
Repository. Angehoben wird sie nur durch eine bewusste Aenderung. So ist nachvollziehbar, welcher Stand laeuft und
seit wann.

| Art | Fest heisst |
|---|---|
| Python-Pakete in den Images | genaue Version, auch fuer mitgebrachte Pakete |
| Python-Pakete nur fuer Entwicklung und CI | genaue Version der direkten Pakete |
| npm-Pakete | Stand aus `package-lock.json` |
| Images | mindestens der Patch-Stand |
| GitHub-Actions | genaues Release |
| Bibliotheken des C-Teils | Commit |

Ausgenommen sind Pakete, die ein Dockerfile oder die CI aus den Paketquellen von Alpine, Debian oder Ubuntu
installiert: Alte Staende verschwinden dort, ein fester Stand braeche den Build. Sie haengen an der Version des Images.

## Folgen

- Eine neue Abhaengigkeit kommt nur mit fester Version ins Repository, ein Python-Paket im Image samt allem, was es
  mitbringt.
- Dieselbe Abhaengigkeit an mehreren Stellen (Backend und game-server, Dockerfile, Compose und CI) wird ueberall
  zugleich angehoben.
- Sicherheitsupdates kommen nicht mehr von selbst. Wer Abhaengigkeiten pflegt, muss regelmaessig nach ihnen sehen.
- Der Bestand wird mit Issue Philipp-Co/radish#76 umgestellt. Danach ziehen `CLAUDE.md` und `README.md` in der
  Wurzel die Regel nach. Ein Architekturtest ist nicht noetig: Die Regel betrifft keinen Python-Code.
