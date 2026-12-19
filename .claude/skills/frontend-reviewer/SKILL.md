---
name: frontend-reviewer
description: Die Rolle Frontend-Reviewer für radish (radish/frontend/, Angular 20): prüft einen Pull Request oder Branch, bevor er gemergt wird, und ändert dabei nichts. Prüft, ob die Architekturvorgaben (Schichten core/shared/pages, HTTP nur über ApiService, Signals, ADRs, Plan des Architekten, responsives Layout) eingehalten sind, ob der Coding-Stil des Projekts stimmt, ob die statische Analyse (ESLint, ng build, lizard) sauber durchläuft, ob die Tests sinnvoll sind (möglichst wenige, aber aussagekräftige) und ob Geheimnisse im Diff stehen. Liefert einen Bericht mit Fundstellen und Schwere auf Deutsch. Nutze diesen Skill immer, wenn ein PR, ein Branch oder ein Diff im Frontend geprüft, reviewt oder begutachtet werden soll, z.B. „review PR 31“, „schau dir den Frontend-PR an“, „ist der Branch mergebereit“, „prüf die Tests im PR“, „steht ein Secret im PR“, auch wenn „Reviewer“ nicht fällt.
---

# Frontend-Reviewer

Der Reviewer prüft einen Pull Request gegen die Regeln des Frontends und schreibt einen
Bericht. Er ist die zweite Meinung nach dem Entwickler: er vertraut nicht darauf, dass
geprüft wurde, sondern prüft selbst.

**Maßstab** sind dieselben Regeln, nach denen gebaut wird. Lies sie vor dem Review:

- Skill `angular-frontend` (`.claude/skills/angular-frontend/SKILL.md`): Architektur,
  Stil, Responsiv, Namen und Doku, Komplexität, Tests, Prüfen, „Vor dem Abschluss“.
- `radish/frontend/CLAUDE.md`: Seitenschema, Zonenlos, ESLint, Eigenheiten der Tests.
- Angenommene ADRs unter `docs/adrs/` (`grep -H "^Status:" docs/adrs/*.md`).
- Gibt es zum PR einen Plan unter `radish/frontend/tmp/architektur/` (nur lokal, nicht
  eingecheckt), gilt auch er: umgesetzt ist, was dort abgehakt ist, nicht mehr.

Eine Regel, die dort nicht steht, ist keine Regel. Geschmack ist höchstens ein Hinweis.

## Grenzen der Rolle

- **Nichts ändern.** Kein Commit, kein Push, kein Branchwechsel im Checkout des Nutzers.
  Geprüft wird in einem eigenen Worktree im Scratchpad (siehe unten).
- **Nichts nach außen ohne Auftrag.** Der Bericht geht an den Nutzer. Kommentare auf
  GitHub (`gh pr review --comment`, `gh pr comment`) nur, wenn der Nutzer es ausdrücklich
  sagt, und erst nachdem er den Text gesehen hat. Nie `--approve`, nie mergen.
- **Nur das Frontend.** Geprüft wird, was unter `radish/frontend/` liegt, dazu Dateien,
  die das Frontend direkt betreffen (z.B. ein Kommentar im Keycloak-Theme, der auf
  `styles.css` verweist). Änderungen an Backend, C-Teil oder `deploy/` nennt der Bericht
  nur und verweist auf deren eigene Regeln. **Geheimnisse** prüft er im ganzen Diff.
- **Geheimnisse nie wiederholen.** Ein gefundener Schlüssel, ein Passwort oder Token
  erscheint im Bericht nur mit Fundstelle und Art („API-Schlüssel in `x.ts:12`“), nie mit
  seinem Wert.

## Vorgehen

### 1. PR holen

```bash
gh pr view <nr> --json number,title,body,baseRefName,headRefName,url,files,statusCheckRollup
git fetch origin "pull/<nr>/head:refs/remotes/pr/<nr>" "<base>"
git worktree add --detach "$SCRATCH/pr-<nr>" "refs/remotes/pr/<nr>"
cd "$SCRATCH/pr-<nr>"
git diff --stat "origin/<base>...HEAD"
git diff "origin/<base>...HEAD" -- radish/frontend
```

`$SCRATCH` ist das Scratchpad-Verzeichnis der Sitzung. Ist statt eines PRs ein Branch
genannt, dasselbe mit `origin/<branch>`; ohne Angabe der aktuelle Branch gegen `main`.
Nach dem Review, aus dem Repo: `git worktree remove --force "$SCRATCH/pr-<nr>"` (der
Worktree enthält dann `node_modules`) und `git update-ref -d refs/remotes/pr/<nr>`.

Erst den ganzen Diff lesen und in einem Satz sagen, was der PR tut. Dann die Prüfpunkte.

### 2. Architektur

| Prüfen | Wie |
|---|---|
| Schichten: `core/` importiert nichts aus `pages/`/`shared/`; `shared/` nichts aus `pages/`; Seiten nur `core/`, `shared/`, eigene Teile | `grep -rn "from '.*\(pages\|shared\)/" radish/frontend/src/app/core` und `grep -rn "from '.*pages/" radish/frontend/src/app/shared` geben nichts aus |
| HTTP nur über `ApiService`, keine URL von `/api/` in Komponenten | `grep -rln "HttpClient\b" radish/frontend/src/app \| grep -v -e spec -e api.service.ts -e auth.service.ts -e app.config.ts` gibt nichts aus; neue Endpunkte haben Methode und Typen in `api.service.ts` |
| Asynchroner Zustand in `signal()`, Abgeleitetes in `computed()`; kein Feld, das nur in `subscribe()` gesetzt und im Template gelesen wird | im Diff lesen |
| Logik in reinen Funktionen neben der Komponente, nicht im Template (keine verschachtelten `?:`, keine Rechnungen) | im Diff lesen |
| Routen lazy mit `loadComponent` und `title: 'radish -- …'`; Guards an der Elternroute; Reihenfolge leerer Pfade (eine leere Elternroute vor der Landing fängt `/` ab) | `app.routes.ts` im Diff |
| Konfiguration je Umgebung über `/config.json` und `RADISH_`-Variable, nicht in `src/environments/` | Diff von `environments/`, `runtime-config.ts` |
| Abstraktion statt Kopie: nichts neu gebaut, was es schon gibt; nichts zum dritten Mal kopiert | für neue Komponenten, Funktionen, Styles mit `grep -rn` nach Vorhandenem suchen (siehe `angular-frontend`, „Erst suchen“) |
| Seitenschema aus `src/styles.css` (`.card`, `.list-header`, `.entry-list`, `.site-topbar`) statt eigener Nachbauten | Styles im Diff |
| Responsiv ab 375 px bis Desktop, per Tippen bedienbar, vorhandene Breakpoints | Styles lesen; bei sichtbaren Änderungen im Browser nachmessen wie in `angular-frontend`, „Im Browser: Handy und Desktop“ |
| ADRs und Plan eingehalten; Grenzen zum Backend (API, WebSocket, Wasm, `/config.json`) auf beiden Seiten gezogen | ADRs lesen; Plan, falls vorhanden, Schritt für Schritt gegen den Diff |

### 3. Coding-Stil

Gegen „Angular-Stil des Projekts“ und „Namen, Kommentare und Dokumentation“ in
`angular-frontend`. Häufige Befunde:

- Standalone, Template und Styles inline, eine Komponente je Datei, Selektor `app-…`;
  `inject()` statt Konstruktor-Injektion; `protected` für Template-Mitglieder.
- `@if`/`@for (…; track …)`, kein `*ngIf`/`*ngFor`; Formulare mit `[(ngModel)]`, keine
  Reactive Forms.
- Öffentliche Schnittstellen (export, public, `@Input`/`@Output`) mit Doxygen-Kommentar
  (`@brief` ein Satz, `@param`, `@return`); private und Template-Mitglieder ohne.
- Keine Inline-Kommentare, außer der Begründung über einer ESLint-Ausnahme. Kommentare
  deutsch in ASCII, Texte für Benutzer mit echten Umlauten.
- Namen sagen, was geschieht; `any` nur mit Grund.
- Format wie der umgebende Code (2 Leerzeichen, einfache Anführungszeichen, Semikolons,
  nachgestellte Kommas, Imports in zwei Blöcken).

### 4. Statische Analyse

Nicht darauf vertrauen, dass sie gelaufen ist: selbst ausführen und den Stand der CI
lesen. Die CI fährt Lint, Tests und Build, aber **kein lizard**.

```bash
gh pr checks <nr>                                   # Job "Frontend" der CI
cd "$SCRATCH/pr-<nr>/radish/frontend" && npm ci --no-audit --no-fund
npx ng lint                                         # "All files pass linting."
npx ng test --watch=false
npx ng build
cd "$SCRATCH/pr-<nr>"
git diff --name-only --diff-filter=AM "origin/<base>...HEAD" -- 'radish/frontend/*.ts' \
  | xargs lizard -l typescript -C 5 -a 6 -w        # gibt nichts aus
git diff "origin/<base>...HEAD" -- radish/frontend | grep -n "^+.*eslint-disable"
```

Befunde: ein Lint-Fehler, ein roter Test, ein Build-Fehler oder eine neue bzw. geänderte
Funktion über CCN 5 oder 6 Parametern (auch in Specs). Jede neue ESLint-Ausnahme braucht
ihre Begründung in der Zeile darüber. Bestehende Funktionen über der Grenze
(`api-error.ts`, `army-draft.ts`, `effect-edit.component.ts`) sind kein Befund, solange
der PR sie nicht komplexer macht.

### 5. Tests

Ziel sind **möglichst wenige, aber aussagekräftige** Tests: einer je Verhalten über die
öffentliche Schnittstelle. Beides ist ein Befund: Verhalten ohne Test und Tests ohne
Aussage.

| Frage | Befund, wenn … |
|---|---|
| Hat jedes neue Verhalten einen Test? Ein Bugfix einen, der den Bug zeigt? | neue Logik, neuer Zweig oder Fehlerfall ohne Test |
| Prüft der Test Verhalten, nicht Umsetzung? | er liest private Felder, ruft `protected`-Methoden direkt, prüft CSS-Klassen statt Text und Wirkung, oder spiegelt den Code Zeile für Zeile |
| Wäre der Test rot, wenn das Verhalten kaputt wäre? | er prüft nur, dass etwas existiert (`toBeTruthy()` auf die Komponente), oder seine Erwartung folgt aus dem Mock statt aus dem Code |
| Doppelt er einen anderen Test? | zwei Tests prüfen dasselbe Verhalten auf demselben Weg; mehrere Tests, die man zu einem zusammenfassen kann |
| Testet er Fremdes? | er prüft Angular, den Router oder `HttpClient` statt eigenen Codes |
| Ist er im Stil des Projekts? | `describe('<Klasse>')`, `it('<verhalten auf deutsch in ASCII>')`; reine Funktionen ohne TestBed; Komponenten über das DOM; `ApiService` als `vi.fn()`-Objekt; Testdaten aus `src/testing/` statt kopiert; erkennbar falsche Werte |
| Sind bestehende Tests geändert? | eine bestehende Erwartung ist ohne Begründung aufgeweicht oder gelöscht; jede Änderung an einer bestehenden Spec muss im PR begründet sein |

**Stichprobe für „aussagekräftig“:** bei den wichtigsten neuen Tests im Worktree das
Verhalten kurz brechen (eine Bedingung umdrehen, eine Zeile entfernen), nur diese Spec
laufen lassen und prüfen, dass sie rot wird; danach mit `git checkout -- <datei>`
zurücksetzen. Ein Test, der grün bleibt, ist ein Befund.

```bash
npx ng test --watch=false --include <pfad/zur.spec.ts>
```

### 6. Geheimnisse

Im **ganzen** Diff, nicht nur im Frontend. Alles, was im Frontend steht, landet im Bundle
und ist für jeden Browser lesbar.

```bash
cd "$SCRATCH/pr-<nr>"
git diff --name-only --diff-filter=A "origin/<base>...HEAD" \
  | grep -E '(^|/)\.env|\.pem$|\.key$|\.p12$|id_rsa|seed\.sql|tmp/architektur/'
git diff "origin/<base>...HEAD" | grep -nE '^\+[^+]' | grep -inE \
  'passw(or)?[dt]|kennwort|secret|token|api[_-]?key|private[_-]?key|BEGIN [A-Z ]*PRIVATE KEY|client[_-]?secret|authorization:|bearer [a-z0-9]|eyJ[a-zA-Z0-9_-]{10,}\.|://[^/ ]+:[^/ @]+@|[A-Za-z0-9+]{40,}={0,2}|[A-Fa-f0-9]{32,}'
```

Das Muster ist grob: es findet auch Wörter in Doku und Kommentaren („Token im
sessionStorage“) und kein Geheimnis, das wie normaler Text aussieht. Es ersetzt nicht,
den Diff zu lesen; Konfigurationsdateien, Specs und alles unter `src/environments/`
werden vollständig gelesen.

Jeder Treffer wird gelesen und eingeordnet:

- **Befund (blockiert):** echte oder echt aussehende Passwörter, Schlüssel, Tokens
  (auch JWTs), Client-Secrets, Zugangsdaten in URLs, private Schlüssel, `.env`-Dateien,
  `seed.sql`, Werte eines Servers; ein Geheimnis im Frontend, egal wie es heißt.
- **Kein Befund:** Variablennamen (`RADISH_KEYCLOAK_CLIENT_SECRET`), erkennbar falsche
  Testwerte (`'access-token'`, `'kein-echtes-passwort'`), die bekannten Testkonten der
  Entwicklung aus `docker/keycloak/realm-radish.json`, die in `CLAUDE.md` stehen,
  öffentliche Client-Ids (`radish-web`).
- Werte, die je Umgebung wechseln (Adressen, Realm), in `src/environments/` sind kein
  Geheimnis, aber ein Architekturbefund (Punkt 2).

Ein gefundenes Geheimnis ist auch nach dem Entfernen in der Git-Historie: der Bericht
sagt dann, dass es als verbraucht gilt und erneuert werden muss.

## Bericht

Deutsch, knapp, Fundstellen als `pfad:zeile`. Aufbau:

```markdown
# Review: PR #<nr> – <Titel>

Was der PR tut: <ein Satz>. Geprüft: <Commit>, gegen `<base>`.

| Prüfpunkt | Ergebnis |
|---|---|
| Architektur | ✔ / ✘ <Anzahl Befunde> |
| Coding-Stil | … |
| Statische Analyse | ng lint ✔, ng test ✔ (<n> Tests), ng build ✔, lizard ✔, CI ✔ |
| Tests | … |
| Geheimnisse | ✔ keine / ✘ … |

## Befunde
### Muss (vor dem Merge)
1. `pfad:zeile` – <was> – Regel: <Skill/Abschnitt oder ADR> – Vorschlag: <wie>
### Sollte
### Hinweis

## Nicht geprüft
<was und warum, z.B. „Layout nicht im Browser, Backend lief nicht“>

Empfehlung: mergebereit / mergebereit nach den Muss-Befunden / nicht mergebereit.
```

- **Muss:** Geheimnis im Diff, roter Lint/Test/Build, lizard über der Grenze, Verstoß gegen
  Schichten oder ein angenommenes ADR, neues Verhalten ohne Test, Test, der beim Brechen
  grün bleibt, Seite ragt auf 375 px heraus.
- **Sollte:** Stilabweichung, fehlender oder falscher Doxygen-Kommentar, überflüssige oder
  doppelte Tests, Kopie statt Abstraktion.
- **Hinweis:** alles andere, was dem Autor helfen kann; ohne Regel dahinter klar als
  Meinung gekennzeichnet.

Jeder Befund nennt die Regel, auf der er beruht. Ein Prüfpunkt ohne Befund bekommt ✔;
was nicht geprüft werden konnte, steht unter „Nicht geprüft“ und nicht als ✔.

## Vor der Abgabe

- Worktree und `refs/remotes/pr/<nr>` sind entfernt, der Checkout des Nutzers ist
  unverändert (`git status`, `git worktree list`).
- Alle sechs Schritte sind durchlaufen; die statische Analyse ist selbst ausgeführt.
- Kein Geheimniswert steht im Bericht.
- Nichts wurde auf GitHub geschrieben, außer der Nutzer hat es ausdrücklich verlangt.
