---
name: angular-frontend
description: Wie im Angular-Frontend von radish (radish/frontend/, Angular 20, zonenlos, Signals, Vitest) gearbeitet wird: umgesetzt wird nur nach einem freigegebenen Plan des Frontendarchitekten. Beschreibt, wie man vorhandene Services, Komponenten und Helfer findet und wiederverwendet, die Aufteilung core/pages/shared mit ihren erlaubten Zugriffen, den Angular-Stil des Projekts, responsives Layout für Handy und Desktop (ab 375 px, Prüfung im Browser), keine Geheimnisse im Repo, Konfiguration über Umgebungsvariablen und /config.json, Abstraktion statt Kopie, die Grenze für die zyklomatische Komplexität (höchstens 5), Doxygen-Kommentare nur an öffentlichen Schnittstellen, Namen statt Inline-Kommentare, Unit-Tests mit Vitest und die statische Analyse mit ESLint und lizard. Nutze diesen Skill immer, bevor du Code unter radish/frontend/ schreibst, änderst, reviewst oder testest. Das gilt auch für kleine Bugfixes, neue Seiten, Routen, Formulare, Listen, Dialoge, Services, API-Aufrufe, Guards, Styles oder Specs, selbst wenn „Angular“ oder „Frontend“ nicht ausdrücklich fällt.
---

# Arbeiten im Angular-Frontend

Gilt für alles unter `radish/frontend/`. Befehle, Aufbau, Seitenschema und die
Eigenheiten der Tests stehen in `radish/frontend/CLAUDE.md`, die Begründungen in
`radish/frontend/README.md`. Dieser Skill beschreibt, **wie** man hier Code ändert: erst
suchen, dann einordnen, einfach umsetzen, testen und prüfen.

## Nur nach freigegebenem Plan

Code unter `radish/frontend/` wird nur nach einem Plan des Frontendarchitekten geändert,
der unter `radish/frontend/tmp/architektur/` liegt und `Status: Freigegeben` trägt.
Aufgaben startet der Nutzer mit `/frontend-aufgabe <aufgabe>`; der Befehl führt durch
Plan, Freigabe und Umsetzung.

- **Gibt es keinen freigegebenen Plan** für den Auftrag, ändere nichts. Sag das und
  nenne `/frontend-aufgabe <aufgabe>` als Weg. Plane nicht selbst und setz den Status
  nicht selbst.
- **Ausnahme nur auf Ansage:** sagt der Nutzer ausdrücklich, dass diese Änderung ohne
  Plan gemacht werden soll, gilt das für genau diese Änderung.
- **Mit Plan** ist der Plan der Auftrag: umgesetzt wird der nächste offene Schritt, nichts
  darüber hinaus. Passt der Plan nicht, halt an und nenne die Stelle, statt im Code
  umzuplanen. Am Plan änderst du nur die Häkchen `[x]` und am Ende `Status: Umgesetzt`.
- Lesen, Reviews und Tests laufen lassen, ohne etwas zu ändern, brauchen keinen Plan.

## Vorgehen

1. **Erst suchen, was es schon gibt.** Bevor eine neue Komponente, ein Service oder ein
   Helfer entsteht, nachsehen, ob es das (oder fast das) schon gibt:

   ```bash
   cd radish/frontend/src
   grep -rn "^export " app | grep -v spec          # alle öffentlichen Bausteine
   grep -rn "<name oder fachbegriff>" app          # z.B. confirm, lightbox, points
   grep -n "^\s*[a-zA-Z]\+(.*): Observable" app/core/api.service.ts   # API-Aufrufe
   ```

   Die üblichen Fundorte:

   | Was | Wo |
   |---|---|
   | API-Aufruf und seine Typen | `app/core/api.service.ts` |
   | Fehlermeldung aus einer API-Antwort | `apiErrorMessage` in `app/core/api-error.ts` |
   | Anmeldung, Rollen, Token | `AuthService`, `authGuard`/`adminGuard`, `authInterceptor` |
   | Wiederverwendbare Komponenten | `app/shared/` (`game-canvas`, `image-lightbox`), `pages/games/army-picker.component.ts` |
   | Reine Logik einer Seite | `*-draft.ts` neben der Komponente (`army-draft.ts`, `map-draft.ts`), `catalog-config.ts` |
   | Kopfzeilen, Listen, Karten, Buttons | Klassen in `src/styles.css` (`.card`, `.list-header`, `.entry-list`, …) |
   | Testdaten | `src/testing/` (`catalog.ts`, `admin-media.ts`, `admin-maps.ts`) |

   Nenne vor dem ersten Edit, was du gefunden hast und ob du es benutzt, erweiterst oder
   bewusst nicht benutzt.
2. **Einordnen.** Nenne kurz, in welche Schicht (siehe Architektur) der Code gehört und
   warum, welche Annahmen du triffst und, wenn die Aufgabe mehrere Lesarten hat, welche.
   Lässt sie sich nur gegen die Schichtregeln lösen, frag nach.
3. **Abstrahieren statt kopieren.** Sieht neuer Code einem vorhandenen ähnlich, wird das
   Gemeinsame herausgezogen und an beiden Stellen benutzt: als Funktion, als Komponente
   unter `shared/` oder als Eintrag in einer Konfiguration (wie `catalog-config.ts` die
   Katalogseiten erzeugt). Abstrahiert wird, was **jetzt** doppelt ist, nicht, was es
   vielleicht einmal wird. Berührt das Herausziehen fremden Code, nenne die Stellen und
   frag, bevor du sie umbaust.
4. **Einfach und knapp.** Die einfachste Lösung, die die Aufgabe erfüllt. Keine Optionen,
   Konfiguration oder Fehlerbehandlung, nach der niemand gefragt hat. Prüffrage: Würde ein
   Senior Engineer das überkompliziert nennen? Dann kürzer.
5. **Chirurgisch ändern.** Jede geänderte Zeile gehört zum Auftrag. Nichts umformatieren,
   nichts nebenbei aufräumen, bestehende Kommentare bleiben. Was dir auffällt, nennst du
   am Ende.

## Architektur

| Ordner | Inhalt | Darf benutzen |
|---|---|---|
| `app/core/` | Services ohne Oberfläche: HTTP (`ApiService`), Auth, WebSocket, Laufzeit-Konfiguration | nur `core/` und `environments/` |
| `app/shared/` | Komponenten, die mehrere Seiten benutzen | `core/` |
| `app/pages/<bereich>/` | Seiten (Routen-Komponenten) und ihre Teilkomponenten | `core/`, `shared/`, eigene Teilkomponenten |
| `src/testing/` | Testdaten | nur aus Specs |

- **HTTP nur über `ApiService`.** Eine Komponente kennt keinen `HttpClient` und keine
  URL von `/api/`. Ein neuer Endpunkt bekommt eine Methode und seine Typen in
  `api.service.ts`; die Typen verweisen auf die View im Backend.
- **Logik raus aus der Komponente.** Was sich ohne Angular rechnen lässt (Prüfen,
  Umrechnen, Zusammenfassen), steht als reine, exportierte Funktion in einer eigenen
  Datei neben der Komponente (`<thema>-draft.ts` oder `<thema>.ts`). Die Komponente hält
  Zustand und verdrahtet, die Funktion rechnet, und testen lässt sie sich ohne TestBed.
- **Logik raus aus dem Template.** Abgeleitete Werte sind `computed()` in der Klasse,
  das Template liest nur Signale und ruft Handler. Keine verschachtelten `?:` und keine
  Rechnungen im Template.
- **Wird ein Teil zweimal gebraucht**, wandert er nach `shared/` (Komponente) bzw.
  `core/` (Service, Funktion ohne Oberfläche). `core/` importiert nie aus `pages/` oder
  `shared/`.
- **Routen** stehen in `app.routes.ts`, lazy über `loadComponent`, mit `title:
  'radish -- …'`. Geschützte Bereiche hängen ihren Guard an die Elternroute.

## Geheimnisse und Konfiguration

**Keine Passwörter, Schlüssel, Tokens oder Secrets im Repo**, auch nicht „nur für
lokal“, in Specs oder in Kommentaren. Im Frontend gilt das doppelt: alles, was im
Quelltext steht, landet im Bundle und ist für jeden Browser lesbar.

- Das Frontend braucht keine Geheimnisse. Angemeldet wird über den öffentlichen
  Keycloak-Client `radish-web` mit PKCE, ohne Client-Secret; Tokens holt zur Laufzeit
  nur der `AuthService` und legt sie in den `sessionStorage`. Braucht eine Funktion ein
  Geheimnis (z.B. einen API-Schlüssel eines Fremddienstes), gehört sie ins Backend, und
  das Frontend ruft das Backend.
- Specs benutzen erkennbar falsche Werte (`'access-token'`, `'kein-echtes-passwort'`),
  nie echte oder echt aussehende Tokens, Passwörter oder Schlüssel.
- `.env`-Dateien und andere Dateien mit Werten eines Servers kommen nicht ins Repo
  (`deploy/.env` steht in `.gitignore`).

**Konfiguration kommt aus Umgebungsvariablen, nicht aus dem Build.** Ein Image läuft
lokal und auf jedem Server; was sich je Umgebung unterscheidet (Adressen, Realm, Schalter),
steht deshalb nicht in `src/environments/`, sondern geht diesen Weg:

```
Umgebungsvariable RADISH_<NAME> ─► radish/backend/config/settings.py (settings.<NAME>)
  ─► /config.json (backend/web/interfaces/config_view.py, FrontendConfig)
  ─► loadRuntimeConfig() in app/core/runtime-config.ts (RuntimeConfig, prueft den Wert)
  ─► inject(RUNTIME_CONFIG)
```

Vorbild ist der Keycloak-Issuer (`RADISH_KEYCLOAK_BASE_URL`, `RADISH_KEYCLOAK_REALM`).
Ein neuer Wert braucht alle Glieder zusammen: Variable mit `RADISH_`-Präfix und
Standardwert für die Entwicklung in `settings.py`, Feld in `FrontendConfig` und
`RuntimeConfig`, Prüfung in `loadRuntimeConfig()`, Testwert in
`src/testing/runtime-config.ts` und für den Server in `deploy/docker-compose.yaml`.
Das ist eine Änderung über die Grenze zum Backend; nenne sie, bevor du sie machst.

In `src/environments/` steht nur, was für jede Umgebung gleich ist (relative Pfade wie
`/wasm`, die öffentliche Client-Id). Ein Wert, der nie wechselt, bleibt eine Konstante im
Code und wird nicht konfigurierbar gemacht.

## Angular-Stil des Projekts

So ist der vorhandene Code geschrieben, und so wird neuer geschrieben:

- Standalone-Komponenten (ohne `standalone: true`, das ist in Angular 20 Standard),
  **Template und Styles inline** im `@Component`, eine Komponente je Datei,
  `<name>.component.ts`, Klasse `<Name>Component`, Selektor `app-<name>`.
- Abhängigkeiten mit `inject()` in `private readonly`-Feldern, keine
  Konstruktor-Injektion.
- **Zustand in `signal()`**, abgeleiteter in `computed()`; Zustand, der sich asynchron
  ändert (HTTP, Timer, WebSocket), **immer** in ein Signal (zonenlos, siehe
  `radish/frontend/CLAUDE.md`).
- Ein- und Ausgaben mit `@Input()` / `@Output() readonly x = new EventEmitter<…>()` wie
  in `army-picker.component.ts`; Pflichteingaben mit `@Input({ required: true })`. Für
  Zwei-Wege-Bindung das Paar `x` / `xChange`.
- Was nur das eigene Template benutzt, ist `protected` (Signale, Handler); `public`
  bleibt nur, was andere Klassen aufrufen.
- Kontrollfluss mit `@if` / `@for (…; track …)` / `@switch`, nicht `*ngIf`/`*ngFor`.
- Formulare template-getrieben mit `FormsModule` und `[(ngModel)]`, wie überall im
  Projekt; keine Reactive Forms einführen.
- Observables mit `subscribe({ next, error })`; Fehler über
  `apiErrorMessage(err, '<Rückfallmeldung>')` in ein Signal `errorMessage`. Ladezustand
  als Signal `loading`.
- Services `@Injectable({ providedIn: 'root' })`.
- Seitenschema aus `src/styles.css` (`.card`, `.list-header`, `.entry-list` …); in den
  Komponenten-Styles nur, was die Seite wirklich anders braucht.
- Format wie der umgebende Code: 2 Leerzeichen, einfache Anführungszeichen, Semikolons,
  nachgestellte Kommas in mehrzeiligen Listen, Zeilen bis etwa 120 Zeichen. Imports in
  zwei Blöcken, erst Pakete (`@angular/…`, `rxjs`), Leerzeile, dann relative Pfade.
- Kommentare deutsch und in ASCII (`ae`, `oe`, `ue`, `ss`), wie im übrigen Frontend.
  Texte für Benutzer im Template mit echten Umlauten („Löschen“).
- Angular Style Guide und Google TypeScript Style Guide gelten; `any` nur mit Grund,
  sonst `unknown` und eingrenzen.

## Responsiv: Handy und Desktop

radish läuft auf dem Handy und auf dem Desktop-PC. **Jede Seite und jede Komponente wird
responsiv gebaut**, nicht erst für den Desktop und später angepasst. Maßstab:

- **Ab 375 px Breite bis Desktop** funktioniert alles, ohne dass etwas seitlich
  herausragt. Die Seite ist nie breiter als das Fenster; horizontal scrollen darf nur eine
  echte Wertetabelle in ihrem `overflow-x: auto`-Rahmen (siehe `radish/frontend/CLAUDE.md`).
  Schmaler als 375 px ist kein Ziel.
- **Alles ist auf beiden Geräten bedienbar.** Keine Funktion nur über Hover, Rechtsklick
  oder Tastenkürzel; was es dort gibt, gibt es auch per Tippen. Buttons und Links behalten
  die Größe der globalen Buttons und werden auf dem Handy nicht kleiner.

So wird es gebaut:

- **Fließendes Layout statt fester Breiten:** Container mit `max-width` und
  `margin: 0 auto`, innen Flexbox mit `flex-wrap` oder Grid; Größen in `rem`, `%`, `fr`
  oder `clamp()`. Feste Pixelbreiten nur für Dinge, die wirklich fest sind (Icons, Linien).
  Bilder mit `max-width: 100%` bzw. `width: 100%` und `height: auto`.
- **Flex- und Grid-Kinder dürfen schrumpfen:** wo Text neben etwas anderem steht,
  `min-width: 0` am Textteil, sonst schiebt ein langes Wort die Spalte auf. Vorbild ist das
  Listenschema in `src/styles.css` (`.entry-info`, `.list-header`).
- **Vorhandene Breakpoints, keine neuen:** `max-width: 480px` ist der übliche
  (Kopfleiste, Kacheln, Formulare); die Landing nutzt zusätzlich `720px` und `960px` für ihr
  Raster. Eine neue Grenze nur mit Grund, den der Plan nennt.
- **Seitenschema zuerst:** `.card`, `.list-header`, `.entry-list`, `.site-topbar` aus
  `src/styles.css` sind schon für schmale Displays gebaut. Wer sie nutzt, statt eigene
  Kopfzeilen oder Listen zu bauen, bekommt das Verhalten mit.
- **Lange Wörter in Überschriften:** Michroma in Großbuchstaben ist breit; ein Wort wie
  „RUNDENBASIERTE“ braucht bei 32 px rund 470 px. Ein einzelnes langes Wort bekommt an der
  richtigen Stelle ein weiches Trennzeichen (`Runden&shy;basierte`). `hyphens: auto` mit
  `overflow-wrap: anywhere` nur dort, wo der Text nicht feststeht; `hyphens: auto` trennt
  auch Wörter, die passen würden („TAK-TIK“). Kartenüberschriften brechen schon global um.
- **Mitlaufende Kopfleiste:** `.site-topbar` ist `sticky` und gut 50 px hoch. Sprungziele
  (`scrollIntoView`, Fragmente) brauchen ein `scroll-margin-top`, das darüber hinausreicht,
  sonst landet die Überschrift unter der Leiste.

## Namen, Kommentare und Dokumentation

**Namen tragen das Was.** Klassen, Funktionen, Signale und Variablen heißen so, dass man
ohne Kommentar versteht, was geschieht: `deletingId`, `unitProblems()`,
`buttonsLabelled()`, nicht `id2`, `check()`, `tmp`. Wird ein Name lang, ist oft die
Funktion zu groß.

**Keine Inline-Kommentare.** Statt `// Armee aus der Liste nehmen` eine Funktion
`removeArmyFromList()`. Wo ein Warum sich wirklich nicht durch Namen ausdrücken lässt,
gehört es in den Doku-Kommentar der öffentlichen Schnittstelle. Die eine Ausnahme: eine
ESLint-Ausnahme bekommt ihre Begründung in der Zeile darüber.

**Private Funktionen und Felder bekommen keinen Doku-Kommentar.** Ihr Name reicht; reicht
er nicht, wird umbenannt oder zerlegt. Das gilt auch für `protected`-Mitglieder, die nur
das eigene Template benutzt.

**Öffentliche Schnittstellen bekommen einen Doxygen-Kommentar** in `/** … */`, deutsch,
in ASCII. Öffentlich ist: alles, was mit `export` die Datei verlässt (Klasse,
Komponente, Funktion, Interface, Typ, Konstante), jede `public`-Methode und jedes
`public`-Signal eines Services, jedes `@Input()` und `@Output()`. Der Kommentar
beschreibt den Vertrag, nicht die Umsetzung:

```ts
/**
 * @brief Prueft eine Einheit des Entwurfs gegen die Regeln des Katalogs.
 *
 * Dieselben Regeln prueft das Backend beim Speichern (ArmyWriteSerializer); hier
 * dienen sie nur der Anzeige vorab.
 *
 * @param species Der Katalog der Spezies, zu der die Armee gehoert.
 * @param type Der Einheitentyp der Einheit.
 * @param unit Die Einheit, wie sie im Formular steht; wird nicht veraendert.
 * @return Die Verstoesse als Meldungen fuer den Benutzer, leer, wenn die Einheit gueltig ist.
 */
export function unitProblems(species: SpeciesCatalog, type: UnitType, unit: DraftUnit): string[] {
```

```ts
/** @brief Die Armee, die der Benutzer gewaehlt hat; null, solange keine gewaehlt ist. */
@Input() selectedId: number | null = null;
```

- `@brief` ist **ein** Satz mit Punkt; mehr kommt als eigener Absatz nach einer
  Leerzeile.
- `@param <name>` je Parameter, mit dem, was nicht im Typ steht (wird verändert? darf
  leer sein?). `@return` mit allen Fällen, bei `Observable`/`Promise`: was es liefert
  und wann es fehlschlägt. Bei `void` ohne `@return`.
- Bei Komponenten: was sie zeigt und wofür; Ein- und Ausgaben an den Feldern selbst.
- Bei Interfaces zur API: woher die Daten kommen (View im Backend), Felder nur
  kommentieren, wenn der Name nicht reicht.
- Ein Kommentar, der nur den Namen wiederholt („Lädt die Armeen.“ über `loadArmies`),
  wird weggelassen oder durch den Vertrag ersetzt.

Bestehende Kommentare ohne `@brief` bleiben, wie sie sind; wer eine Funktion für den
Auftrag ändert, passt ihren Kommentar an den neuen Vertrag an.

## Zyklomatische Komplexität

**Höchstens 5 je Funktion, so niedrig wie möglich; höchstens 6 Parameter.** Das ist
dieselbe Grenze wie in Backend und Wasm-Client. Gemessen wird mit `lizard` (installiert),
aus der Repo-Wurzel:

```bash
lizard -l typescript -C 5 -a 6 -w radish/frontend/src/app/pages/games/armies/edit/army-draft.ts
```

`-w` gibt nur die Funktionen über der Grenze aus. Jedes `if`, `for`, `while`, `case`,
`catch`, `&&`, `||`, `??` und `?:` zählt eins. Was hilft: früh zurückkehren, kleine
Funktionen mit sprechenden Namen, Tabellen (`Record<…>`) statt `switch`, `filter`/`map`
statt Schleifen mit Bedingungen. Templates misst lizard nicht; deshalb Bedingungen dort
knapp halten und Abgeleitetes in `computed()`.

Im Bestand liegen einige Funktionen darüber (`api-error.ts`, `army-draft.ts`,
`effect-edit.component.ts`). Neue Funktionen halten die Grenze. Eine bestehende, die du
änderst, wird nicht komplexer; zerlegt wird sie nur, wenn der Auftrag sie ohnehin umbaut.

## Tests

- **Neuer Code bekommt Tests**, bei einem Bug zuerst einer, der ihn zeigt. Wenige Tests,
  die viel abdecken: einer je Verhalten über die öffentliche Schnittstelle, nicht einer
  je Funktion oder Zweig.
- **Bestehende Tests nur mit Erlaubnis ändern.** Muss einer angepasst werden, halt an,
  sag welcher und warum, und frag.
- Specs liegen als `<datei>.spec.ts` neben der Quelle. `describe('<Klassen- oder
  Dateiname>')`, `it('<verhalten auf deutsch>')` in ASCII, z.B.
  `it('loescht nichts, wenn die Rueckfrage abgebrochen wird')`.
- Reine Funktionen direkt aufrufen, ohne TestBed.
- Komponenten über das gerenderte DOM prüfen (`fixture.nativeElement`, Texte, Klicks),
  nicht über private Felder. `ApiService` als Objekt aus `vi.fn()` per
  `{ provide: ApiService, useValue: api }`, Antworten mit `of(…)`, `throwError(…)` oder
  `new Subject()` für „unterwegs“. Nach Klicks `await fixture.whenStable()`.
  Vorbild: `pages/games/armies/list/army-list.component.spec.ts`.
- Testdaten aus `src/testing/`; wer neue braucht, die mehrere Specs nutzen, legt sie
  dort ab, statt sie in jeder Spec zu kopieren.
- Eigenheiten (kein `dom.iterable`, `RouterTestingHarness`, `PlatformLocation`, Fake-
  Timer) stehen in `radish/frontend/CLAUDE.md`.

## Prüfen

Die `node_modules` im Repo passen nicht zur `package.json` (`ng lint` und `ng test`
finden ihre Builder nicht). Nicht anfassen, sondern in einer Kopie im Scratchpad prüfen
(`$SCRATCH` = Scratchpad-Verzeichnis der Sitzung):

```bash
rsync -a --delete --exclude node_modules --exclude .angular radish/frontend/ "$SCRATCH/frontend/"
cd "$SCRATCH/frontend" && npm ci --no-audit --no-fund
```

`npm ci` braucht etwa eine halbe Minute und nur einmal; danach geänderte Dateien mit
demselben `rsync` nachziehen. Dann in der Kopie:

```bash
npx ng lint                                   # ESLint, muss "All files pass linting." melden
npx ng test --watch=false                     # alle Specs
npx ng test --watch=false --include src/app/pages/games/armies/list/army-list.component.spec.ts
npx ng build                                  # Typpruefung mit strictTemplates
```

und aus der Repo-Wurzel die Komplexität der geänderten Dateien:

```bash
lizard -l typescript -C 5 -a 6 -w <geaenderte .ts-Dateien>
```

### Im Browser: Handy und Desktop

Jede Änderung, die man sieht (Template, Styles, neue Seite), wird im Browser angesehen:
auf **375 px** (Handy), **768 px** (Tablet) und am **Desktop**. Unit-Tests sehen kein Layout.

1. Das Gesamtsystem läuft (`docker compose up`, Backend auf :8000). Die Kopie im
   Scratchpad per `rsync` auf Stand bringen und daraus `ng serve` starten, über eine
   temporäre `.claude/launch.json` im Repo (ein absolutes `cwd` nimmt sie nicht an, daher
   über `sh -c`):

   ```json
   { "version": "0.0.1", "configurations": [{ "name": "frontend-vorschau",
     "runtimeExecutable": "sh",
     "runtimeArgs": ["-c", "cd <SCRATCH>/frontend && npx ng serve --port 4200"],
     "port": 4200 }] }
   ```

   Port 4200, weil Keycloak nur diese Origin für `radish-web` kennt. Seiten unter `/games`
   brauchen den Login `test-user`/`test-user`.
2. Im In-App-Browser die Größe umstellen (Handy 375 × 812, Tablet 768 × 1024, Desktop),
   jede betroffene Seite neu laden und **erst nach dem Laden der Schriften messen**:
   Michroma und Exo 2 kommen mit `font-display: swap`; vorher misst man die schmalere
   Ersatzschrift und übersieht Überläufe.

   ```js
   await document.fonts.ready;
   ({
     seitenbreite: document.documentElement.scrollWidth,
     zuBreit: Array.from(document.querySelectorAll('body *'))
       .filter((e) => e.getBoundingClientRect().right > 375.5)
       .map((e) => `${e.tagName}.${e.className}`),
   });
   ```

   Gegen die feste Zahl 375 vergleichen, nicht gegen `innerWidth`: ragt etwas heraus, wird
   im Handy-Modus das Layout breiter (`innerWidth` z.B. 490), und der Vergleich mit
   `innerWidth` meldet nichts. Ein Zeichen dafür: die mitlaufende Kopfleiste verschwindet
   beim Scrollen aus dem sichtbaren Bereich.
3. Zusätzlich ansehen (Screenshot): Umbrüche von Überschriften, Buttons, die nicht
   abgeschnitten sind, Kopfleiste nach dem Scrollen, Sprungziele unter der Kopfleiste.
4. Danach den Server stoppen, die Größe auf Desktop zurückstellen und
   `.claude/launch.json` wieder löschen.

Wer etwas nicht im Browser prüfen konnte (z.B. ohne laufendes Backend), sagt das im
Bericht, statt „geprüft“ zu schreiben.

## Vor dem Abschluss

- Grundlage war ein Plan mit `Status: Freigegeben`, und umgesetzt ist genau ein Schritt,
  im Plan abgehakt; oder der Nutzer hat ausdrücklich gesagt, ohne Plan zu arbeiten.
- Vorhandenes ist gesucht und benutzt; nichts ist kopiert, was es schon gibt.
- Jede geänderte Zeile gehört zum Auftrag; neuer Code ist so kurz, wie er sein kann.
- Schichten eingehalten: HTTP nur in `ApiService`, `core/` importiert nichts aus
  `pages/` oder `shared/`. Beide Befehle geben nichts aus:

  ```bash
  grep -rln "HttpClient\b" radish/frontend/src/app | grep -v -e spec -e api.service.ts -e auth.service.ts -e app.config.ts
  grep -rln "from '.*\(pages\|shared\)/" radish/frontend/src/app/core
  ```
- Keine Passwörter, Schlüssel, Tokens oder Secrets im Diff; Specs nutzen erkennbar
  falsche Werte. Werte, die je Umgebung wechseln, kommen über `RADISH_`-Variable und
  `/config.json`, nicht aus `src/environments/`.
- Asynchroner Zustand steht in Signalen, Abgeleitetes in `computed()`.
- Öffentliche Schnittstellen haben einen Doxygen-Kommentar mit `@brief`, `@param`,
  `@return`; private und Template-Mitglieder keinen; keine Inline-Kommentare.
- `lizard -l typescript -C 5 -a 6 -w` meldet keine neue oder geänderte Funktion.
- `ng lint` ohne Befund, `ng test` grün, `ng build` ohne Fehler; neue Specs sind dabei,
  bestehende unverändert (oder die Änderung ist erlaubt).
- Sichtbare Änderungen sind responsiv gebaut und im Browser auf 375 px, 768 px und
  Desktop angesehen (gemessen nach `document.fonts.ready`): nichts ragt seitlich heraus,
  alles ist per Tippen bedienbar. Was nicht geprüft werden konnte, ist genannt.
- Annahmen und Auffälligkeiten sind dem Nutzer genannt.
