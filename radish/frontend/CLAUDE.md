# CLAUDE.md — radish/frontend

Angular 20 mit Standalone-Komponenten, **zonenlos** und mit Signals. Im Betrieb liefert
das Django-Backend das Bundle unter `/` aus; den Wasm-Client bindet die App unter
`/wasm/` ein. Ausführlich: `README.md` in diesem Verzeichnis.

## Befehle

Aus `radish/frontend/`, Node 24:

```bash
npm ci
npm start                     # ng serve auf :4200; /api, /wasm, /ws gehen per Proxy an :8000
npm run lint
npx ng test --watch=false
npx ng test --watch=false --include src/app/core/pkce.spec.ts
npm run build -- --configuration production
```

`npm start` braucht das laufende Backend und Keycloak (`docker compose up`). Keycloak
(:8081) spricht der Browser direkt an; `http://localhost:4200` ist im Client `radish-web`
eingetragen. Logins: `test-user`/`test-user`, `test-user-2`/`test-user-2` (Player),
`radish-admin`/`radish-admin` (nur Radish-Admin, ohne Player), `forum-admin`/`forum-admin` (nur Admin-Forum),
`armee-admin`/`armee-admin` (nur Admin-Armee), `fluff-admin`/`fluff-admin` (nur Admin-Fluff).

## Aufbau

- `src/app/core/` — `AuthService` (Authorization Code Flow mit PKCE gegen Keycloak, liest
  die Realm-Rollen aus dem Token), `authGuard`/`adminGuard`, `authInterceptor` (Bearer an
  `/api/`), `ApiService`, `GameSocketService` (WebSocket `/ws/echo/`),
  `socketUrl()` in `socket-url.ts` (Adresse eines WebSockets samt Token),
  `NotificationService` (Hinweise über `/ws/notifications/`, je Absender einer offen und höchstens 20 im Speicher, verbindet selbst neu;
  ein weiterer ergänzt den offenen; `connected` und `arrived` melden Verbindung und Hinweis an andere Services, den `payload` roh),
  `notification-summary.ts` (packt den `payload` aus und führt Hinweise zusammen, nach derselben Regel wie das Backend in
  `api/domain/notifications/message.py` — beide zusammen ändern; die Spec liest die Beispiele aus `radish/backend/schema/`),
  `UnitSpriteService`, `SocialService` (Zustand des Freunde-Panels, lädt bei Hinweisen von `social.…` nach),
  `ChatHistoryService` (Chatverlauf im `sessionStorage`; das Backend löscht Nachrichten nach `confirmMessages`, also erst speichern, dann bestätigen), `poll()` in
  `polling.ts` (Abfragen im Takt; neue Stellen nutzen das statt eigenem `interval`),
  `unit-stats.ts` (Werte von Profilen, Waffen und Ausrüstung mit ihren Kürzeln, für Armee-Editor und Fraktionen),
  `png-file.ts` (prüft eine PNG vor dem Hochladen),
  `api-error.ts`, `runtime-config.ts` (`/config.json` mit der
  Keycloak-Adresse, lädt `main.ts` vor dem Start; in Tests über `src/test-providers.ts`).
- `src/app/pages/` — `login`, `callback`, `landing`, `game` und unter `games/` die Shell
  mit den Kind-Routen `home` (der Hub), `play` (Kacheln zu allem rund ums Spielen), `current`, `lobby`, `list`, `create`, `join`, `how-to`,
  `armies` und `admin/` (`servers`, `terrain`, `maps`, `sprites`, `effects`, `chats` mit Radish-Admin, `catalog` nur mit
  Admin-Armee: zwei getrennte Rollen, `adminGuard` und `armyAdminGuard`; eine neue Adminseite kommt in die Gruppe hinter `adminGuard`) und `community` (Kacheln; `community/radish-sucht` zeigt die Beiträge von „Radish sucht“, gelesen über
  `/api/public/wanted/`, `community/news` die News, seitenweise über `/api/public/news/`, `community/forum` das Forum mit Topics
  (`forum.component.ts`), Threads (`topic.component.ts`), Posts (`thread.component.ts`, `thread-posts.component.ts`) samt ihren Bildern (`post-attachments.component.ts`, lädt jedes erst in Sicht) und Regelseite (`rules.component.ts`: Freitext, dazu
  Regeln und Konsequenzen als zwei gleiche Listen, `numbered-entries.component.ts`) über
  `/api/forum/`; Zugang mit Player oder Admin-Forum (`AuthService.canUseForum`, `forumGuard`), Verwalten nur mit
  Admin-Forum), `community/fraktionen` die Fraktionen des Armeekatalogs über `/api/fraktionen/`: Kacheln
  (`faction-list.component.ts`) und je Fraktion eine einzige Seite (`faction.component.ts`) mit Banner, Inhaltsverzeichnis,
  Beschreibung und Arsenal. `arsenal.ts` rechnet, was sie zeigt, `faction-store.ts` hält ihren Zustand und speichert. Zugang mit
  Player oder Admin-Fluff (`AuthService.canReadFactions`, `factionGuard`), Texte und Bilder pflegen nur mit Admin-Fluff, direkt
  auf der Seite. Zu welchem Eintrag ein Text gehört, sagen allein die Namen; was nach einer Umbenennung im Katalog übrig
  bleibt, zeigt `orphaned-articles.component.ts` unter den Kacheln.
  `games/social/` ist das Freunde-Panel der Shell, `games/notifications/` zeigt dort die Hinweise als Karten (die Sätze stehen in
  `notification-lines.ts`), beides nur mit Rolle Player. Routen in
  `app.routes.ts`; die Katalogseiten werden aus `admin/catalog/catalog-config.ts`
  erzeugt.
- `src/app/pages/{impressum,datenschutz,lizenzen}/` — die Rechtsseiten im Rahmen `pages/legal/legal-shell.component.ts`,
  ohne Anmeldung, gelesen über `/api/public/<seite>/`. Drei getrennte Subsysteme, die einander nicht importieren; ähnlicher
  Code bleibt deshalb doppelt. Admins ändern die Werte direkt in der Kachel; im Datenschutz ist das nur der
  Datenschutzbeauftragte, die Texte stehen im Template.
- `src/app/shared/text-form/` — Formular aus einer Liste von Textfeldern (Pflicht, außer mit `optional`), speichert selbst über `store`; `post-form` baut
  darauf auf, das Forum nutzt es direkt.
- `src/app/shared/post-card/` und `post-form/` — ein Beitrag als Karte und das Formular dafür, gemeinsam für News und
  „Radish sucht“. Die Karte zeigt beide auch ohne Anmeldung am Ende der Landing (`landing/news-section.component.ts`,
  darunter `landing/community-section.component.ts`).
- `src/app/shared/api-image/` — ein Bild, das nur mit Token zu laden ist: lädt es als Blob, zeigt es und öffnet es auf Klick
  groß. Erst in Sicht lädt es mit `@defer (on viewport)` darum; Forum und Fraktionen nutzen es.
- `src/app/shared/pagination/` — Leiste zum Blättern für Listen, die das Backend seitenweise liefert (Spieleliste, News, Forum).
  Jede solche Liste auf einer Seite blättert damit. `core/page-loader.ts` hält die
  geladene Seite, neue Listen nutzen das.
- `src/app/shared/game-canvas/` — die Brücke zum Wasm-Client: lädt `client.js`, schreibt
  alle Dateien aus `/wasm/assets/manifest.json` ins Wasm-Dateisystem und ruft die
  exportierten C-Funktionen per `ccall`. Die Konstanten `ZUC_STATE_*` spiegeln
  `ZucConnectionState` in `radish/client/src/main.c` — beide Seiten zusammen ändern.

## Regeln

- **Zonenlos:** Angular zeichnet nur neu, wenn sich ein Signal ändert, ein
  Template-Ereignis oder ein Output feuert. Zustand, der sich asynchron ändert
  (HTTP, Polling, Timer, WebSocket), gehört in ein `signal()` — ein Feld, das nur in
  `subscribe()` oder `.then()` gesetzt wird, erscheint sonst nicht.
- **Einheitliches Seitenschema** (`src/styles.css`): Kartenkopf als `.list-header`
  (Überschrift links, Button oder Link rechts), Listen als `.entry-list` mit `.entry`
  (links `.entry-info` mit `.entry-title` und `.entry-meta`, Punkte zuerst; rechts
  `.entry-actions`), Kacheln als `.tiles` mit der Überschrift `.tiles-heading`. Neue Seiten
  nutzen das, statt Kopfzeilen oder Listen selbst zu bauen;
  nur echte Wertetabellen bleiben Tabellen, in einem `overflow-x: auto`-Rahmen. Auf 375 px
  darf nichts aus einer `.card` ragen.
- **Sprungmarken** (`routerLink` mit `fragment`): Der Router wertet `scroll-margin-top` nicht aus. Damit das Ziel nicht unter der
  Kopfleiste landet, braucht er `ViewportScroller.setOffset` (Vorbild: `faction.component.ts`); `scroll-margin-top` wirkt nur
  bei `scrollIntoView`.
- TypeScript `strict` und `strictTemplates`.
- ESLint (`eslint.config.js`): empfohlene Regeln von ESLint, typescript-eslint (inkl.
  `stylistic`) und angular-eslint samt Barrierefreiheit in Templates. Selektoren
  `app-…` (kebab-case), Direktiven `appName`. Ausnahmen nur mit Begründung in der Zeile
  darüber.
- Angular Style Guide und Google TypeScript Style Guide; Kommentare deutsch.
- Versionen hängen an Angular 20: ESLint 9 (angular-eslint 20 kann kein 10), Vitest ^3.
- **Lizenzliste von Hand:** Wer eine Laufzeit-Abhängigkeit (`dependencies` in
  `package.json`), eine Schrift unter `public/fonts/` oder eine Bibliothek des Wasm-Clients
  hinzufügt oder entfernt, trägt sie als Admin auf der Seite `/lizenzen` nach: lokal, danach mit
  `scripts/db-dump-seed.sh` in die Startdaten, und auf jedem laufenden Server. Die Liste steht nur in der Datenbank.

## Tests

Vitest über `@angular/build:unit-test`, jsdom, kein Browser. Specs liegen als `*.spec.ts`
neben der Quelle; `src/test-providers.ts` liefert `provideZonelessChangeDetection()` an
jeden TestBed-Test, Testdaten liegen in `src/testing/` (`catalog.ts`, `admin-media.ts`,
`admin-maps.ts`, `games.ts`, `social.ts`, `wanted.ts`,
`news.ts`, `forum.ts`, `impressum.ts`, `licenses.ts`, `fraktionen.ts`).

- `tsconfig.json` hat `lib: ["ES2022", "dom"]` ohne `dom.iterable`:
  `Array.from(el.querySelectorAll(…))` statt Spread.
- Komponenten mit Routing über `RouterTestingHarness` testen.
- TestBed ersetzt `PlatformLocation` durch einen Mock. Wer `window.history.state` liest
  (z.B. `ArmyEditComponent`), braucht
  `{ provide: PlatformLocation, useClass: BrowserPlatformLocation }`.
- `@defer (on viewport)` braucht `IntersectionObserver`, den jsdom nicht hat: mit `vi.stubGlobal` ersetzen, die Komponente in
  `imports` nennen und `await TestBed.compileComponents()` aufrufen; `stubIntersectionObserver()` in
  `src/testing/intersection-observer.ts` erledigt das Ersetzen (Vorbild: `faction.component.spec.ts`).
- Polling und Timer mit `vi.useFakeTimers({ toFake: [...] })`, nur für die nötigen Timer.
