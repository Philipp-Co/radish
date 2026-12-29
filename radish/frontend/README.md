# radish-frontend

Angular-Frontend fuer radish: Login (Keycloak, Authorization Code Flow mit
PKCE gegen den oeffentlichen Client `radish-web`), Uebersicht/Erstellen/
Beitreten offener Spiele (`api/client/game*`, siehe
`radish/backend/api/interfaces/player/views/client_views.py`) und die eigentliche Spielansicht, die
den bestehenden WASM-Client (`radish/client/`, gebaut nach `radish/web/`)
in einem `<canvas>` einbindet. Die bisherige WebRTC/Relay-Verbindung zum
Spielserver ist entfernt (siehe Root-`README.md`, Abschnitt "Datenfluss")
-- eine Anbindung an den WebSocket des Backends
(`radish/backend/api/interfaces/player/views/consumers.py`) ist noch offen.

Ersetzt das bisherige, sehr schlichte `radish/web/index.html` als
UI-Schicht -- `radish/web/` bleibt als Build-Ziel des WASM-Clients bestehen
(`client.js`/`client.wasm`, siehe `radish/client/CMakeLists.txt`,
`RUNTIME_OUTPUT_DIRECTORY`), wird aber nicht mehr direkt unter "/"
ausgeliefert, sondern unter "/wasm/" eingebunden, waehrend "/" jetzt dieser
Angular-App gehoert.

Es gibt dafuer keinen eigenen Webserver-Container: alles laeuft ueber das
Django-Backend (`radish/backend/`, Service `backend` in
`docker-compose.yaml`) -- Angular-Bundle unter `/`, `radish/web/` unter
`/wasm/`, die Matchmaking-/Login-API unter `/api/` (siehe
`radish/backend/web/`).

## Voraussetzungen

- Node.js (LTS, mindestens 20.19 oder 22.12 -- Vorgabe von Angular 20) + npm
- Das uebrige `docker compose up` (Backend, Keycloak, ggf. game-server) muss
  laufen, siehe Root-`README.md`.

## Lokale Entwicklung

```bash
cd radish/frontend
npm install
npm start
```

`npm start` (= `ng serve`) startet den Dev-Server auf `http://localhost:4200`
und nutzt `proxy.conf.json`, um `/api`, `/config.json` und `/wasm` an das
Django-Backend (`http://localhost:8000`) weiterzureichen -- dadurch sind eigene
API-/Wasm-Aufrufe immer same-origin, ganz ohne CORS-Sonderfall fuer die
eigene API. Nur Keycloak (Port 8081) wird direkt vom Browser aus
angesprochen (Redirect-Flow + Token-Endpunkt), das ist bei einem
oeffentlichen PKCE-Client so vorgesehen und wird von Keycloak selbst per
`webOrigins` erlaubt (siehe `docker/keycloak/realm-radish.json`, Client
`radish-web` -- `http://localhost:4200` ist dort mit eingetragen).

Wo Keycloak liegt, steht nicht im Build: `main.ts` laedt vor dem Start
`/config.json` vom Backend (`src/app/core/runtime-config.ts`), das den Issuer
aus seiner Umgebungsvariable `RADISH_KEYCLOAK_BASE_URL` nimmt. Nach Login und Logout
kehrt Keycloak zur eigenen Origin zurueck (`:4200`, `:8000` oder der Server,
siehe [deploy/README.md](../../deploy/README.md)).

Login: `test-user` / `test-user` bzw. `test-user-2` / `test-user-2` (beide
Rolle "Player" -- zwei Spieler, um Lobby und Spielstart durchzuspielen) oder
`radish-admin` /
`radish-admin` (Rolle "Radish-Admin", schaltet zusaetzlich den
Admin-Tab frei -- siehe realm-radish.json). `forum-admin` / `forum-admin` hat nur
die Rolle "Admin-Forum", `armee-admin` / `armee-admin` nur "Admin-Armee" (den
Armee-Katalog im Adminbereich), `fluff-admin` / `fluff-admin` nur "Admin-Fluff" (Texte
und Bilder der Fraktionen).

## Produktivbuild

```bash
npm run build
```

Baut nach `dist/radish-frontend/browser/`. `docker/backend/Dockerfile`
erledigt das automatisch als Teil von `docker compose up --build backend`
(ein eigener Node-Stage baut das Frontend, das Python-Image kopiert das
Ergebnis mit hinein -- siehe dort und `radish/backend/web/interfaces/serving.py`).

## Struktur

- `src/app/core/` -- `AuthService` (PKCE-Flow + Token-Refresh, liest
  ausserdem die Keycloak-Realm-Rollen aus dem Access-Token fuer
  `isAdmin()`), `authGuard`, `adminGuard` (zusaetzlich zu `authGuard`, nur
  mit Rolle "Radish-Admin"), `armyAdminGuard` (ebenso mit "Admin-Armee"), `authInterceptor` (haengt den Bearer-Token an
  `/api/`-Aufrufe), `ApiService` (Matchmaking-Endpunkte, `listServers()` fuer
  den Adminbereich).
- `src/app/pages/landing` -- Startseite unter `/`, ohne Anmeldung. Am Ende stehen
  die News (`news-section.component.ts`) und darunter die Beitraege von "Radish
  sucht" (`community-section.component.ts`): jeweils die drei neuesten, auf
  Knopfdruck alle, die News dann mit Blaettern; ohne Beitraege fehlt der Abschnitt.
- `src/app/pages/impressum`, `datenschutz`, `lizenzen` -- die Rechtsseiten, ohne
  Anmeldung, im Rahmen `pages/legal/legal-shell.component.ts`. Die Werte kommen vom
  Backend (`api/public/impressum/`, `.../datenschutz/`, `.../lizenzen/`) und sind vor dem
  ersten Speichern leer. Mit der Rolle "Radish-Admin" stehen sie in Eingabefeldern, je
  Kachel gespeichert (`api/admin/...`); Lizenzen lassen sich hinzufuegen und nach
  Rueckfrage entfernen. Ueberschriften und Felder stehen im Code, im Datenschutz auch
  alle Texte ausser Name und E-Mail des Datenschutzbeauftragten.
- `src/app/pages/login` -- Login-Seite.
- `src/app/pages/callback` -- Rueckweg von Keycloak, tauscht den Code gegen
  Tokens.
- `src/app/pages/games` -- Rahmen mit Menue (`games-shell.component.ts`) und
  seinen Unterseiten als eigene Kind-Routen (`/games/home`, `/games/play`, `/games/current`, `/games/lobby`,
  `/games/list`, `/games/create`, `/games/join`, `/games/armies`,
  `/games/admin`):
  - `home/` -- der Hub nach dem Login: das eigene Spiel, die drei neuesten News, der
    persoenliche Bereich mit den Kacheln "Spielen", "Community" und fuer Admins "Admin",
    darunter die drei neuesten offenen Threads (`api/forum/threads/newest/`), nur mit
    Zugang zum Forum. News und Threads sind Kacheln mit den ersten 128 Zeichen
    (`teaser-list.component.ts`) und fuehren zum ganzen Text; die News-Seite rollt dafuer
    zur Sprungmarke `#news-<id>`.
  - `play/` -- "Spielen": Kacheln zu `current/`, `list/`, `create/`, `armies/` und `how-to/`.
  - `current/` -- eigenes laufendes Spiel, falls vorhanden (`api/client/game/current/`);
    bettet dafuer `shared/game-canvas/` direkt ein, ohne auf `/game/:name`
    umzuleiten. Steht das Spiel noch nicht auf `running`, leitet die Seite
    auf `lobby/` um; pollt alle 5s, ob der Gegner das Spiel beendet hat.
    Verlassen beendet das Spiel fuer beide Spieler.
  - `lobby/` -- Wartebereich nach Erstellen/Beitreten, pollt
    `api/client/game/current/` alle 2s, auch ohne Spiel (es kann durch eine
    Einladung entstehen). Beide waehlen hier ihre Armee
    (`api/client/game/army/`, `army-picker.component.ts`; Armeen ohne
    Einheiten oder ueber dem Limit sind nicht waehlbar), der Host dazu das
    Punktelimit (`api/client/game/points/`). Der Host waehlt eine Karte aus
    einem Dropdown (`api/client/maps/`) und startet das Spiel per Knopf
    (`api/client/game/start/` mit `{"map": <name>}`), sobald ein Gegner da
    ist. Das Backend gibt die Karte im Startdokument an die Spielinstanz,
    die darauf spielt. Der Aufruf
    ist synchron: er kehrt erst zurueck, wenn die Spielinstanz das Spiel
    aufgesetzt hat, und liefert es dann als `running` -- dann geht es weiter
    auf `current/`. Der zweite Spieler erfaehrt den Start ueber das Polling.
  - `list/` -- offene Spiele (in der Lobby) samt Punktelimit, pollt alle 5s.
  - `create/` -- Spiel erstellen: Name und Passwort, alles Weitere in der Lobby.
  - `join/` -- Spiel beitreten (Name vorbelegt, wenn man aus `list/` kommt), nur
    mit dem Passwort.
  - `social/` -- keine Unterseite, sondern das einklappbare Freunde-Panel unten
    rechts auf allen Seiten unter `/games`, nur mit der Rolle "Player": Spieler
    suchen (ganzer Name), Freundschaften, Ignorieren, Einladungen und Chat. Den
    Zustand haelt `core/social.service.ts`: Es laedt ihn neu, sobald ein Hinweis
    von `social.…` eintrifft und nach jedem Verbinden, dazu alle 60s, weil nicht
    jede Aenderung einen Hinweis ausloest. Ein offenes Gespraech laedt ebenso.
    Einladen und Annehmen fuehren in die Lobby. Ein offenes Gespraech holt
    wartende Nachrichten ab: erst in den Verlauf (`core/chat-history.service.ts`),
    dann bestaetigen, und erst damit loescht das Backend sie. Den Verlauf kennt
    deshalb nur dieser Tab (`sessionStorage`, hoechstens 100 Nachrichten je
    Gespraech): Er uebersteht ein Neuladen und endet mit dem Tab, beim Abmelden
    oder, je Gespraech, beim Ignorieren.
  - `notifications/` -- keine Unterseite, sondern die Hinweise an den Spieler als
    Karten auf allen Seiten unter `/games`, nur mit der Rolle "Player": je
    Absender (Chat, Freundschaft, Einladung) eine, die ergaenzt wird, bis man sie
    schliesst. Sie nennt die neuesten drei Spieler und zaehlt die uebrigen
    Ereignisse (`notification-lines.ts`). `core/notification.service.ts` empfaengt
    die Hinweise ueber `/ws/notifications/` und haelt sie nur im Speicher: Neu
    laden verwirft sie.
  - `armies/` -- eigene Armeen (`api/client/armies/`): Liste mit Loeschen
    (`list/`), Anlegen und Bearbeiten unter `/games/armies/new` bzw.
    `/games/armies/:id` (`edit/`). Der Editor hat zwei Stufen auf einer
    Seite: eine Uebersicht mit einer Zeile je Einheit (Zusammensetzung,
    schwere Waffe, Kosten, Regelverstoesse) und die Detailansicht einer
    Einheit (`?unit=<Nr.>`, `unit-detail.component.ts`) mit einer Zeile je
    Entitaet. Er waehlt nur aus dem Katalog (`api/client/catalog/`) aus
    und rechnet die Kosten (Profil + Waffen + Ausruestung, auch die
    schweren Waffen der Entitaeten) live mit (`army-draft.ts`). Waffen haben
    eine Klasse (Standard, schwer, super-schwer); alle traegt eine einzelne
    Entitaet, in so vielen Slots je Klasse, wie ihr Entitaetsprofil
    vorsieht.
  - `community/` -- der Community-Bereich: Kacheln zu seinen Seiten.
  - `community/news/` -- die News unter `/games/community/news`, seitenweise zu
    20 (`api/public/news/`, geht auch ohne Token). Beim Blaettern ersetzt die neu
    geladene Seite die alte, gemerkt wird nichts. Mit der Rolle "Radish-Admin"
    lassen sich Eintraege hier anlegen, aendern und nach Rueckfrage loeschen
    (`api/admin/news/`). Admins sehen auch geplante Eintraege: Liegt das
    Veroeffentlichungsdatum in der Zukunft, sehen Leser sie erst ab dann
    (`publish-date.ts` rechnet zwischen Formularfeld und API um).
  - `community/forum/` -- das Forum unter `/games/community/forum`: Topics als Kacheln,
    darunter Threads und Posts, seitenweise zu 20; die Regelseite unter `community/forum/regeln`
    mit einem freien Text, den Regeln und den Konsequenzen, beide Listen nach der Nummer, die ein Forum-Admin vergibt. Zugang mit "Player" oder
    "Admin-Forum"; nur mit "Admin-Forum" lassen sich Topics und die Regelseite pflegen, Threads
    schliessen und verschieben und fremde Beitraege loeschen. An seinen Post haengt der Autor bis
    zu fuenf PNGs, einzeln und erst, wenn der Post gespeichert ist. Das Backend liefert nur das ganze
    Bild: Die Vorschau verkleinert der Browser, und geladen wird ein Bild erst, wenn es in Sicht kommt.
  - `community/fraktionen/` -- die Fraktionen unter `/games/community/fraktionen`: je Fraktion
    des Armeekatalogs eine Kachel, dahinter unter `community/fraktionen/<name>` eine Seite mit
    Banner, Inhaltsverzeichnis, Beschreibung und Arsenal (`api/fraktionen/factions/`). Einheiten,
    Waffen und Ausruestung stehen mit den Grundwerten des Katalogs dort, dazu je ein Text und ein Bild.
    Zugang mit "Player" oder "Admin-Fluff" (`factionGuard`); nur mit "Admin-Fluff" lassen sich
    Texte und Bilder pflegen, direkt auf der Seite (`api/fraktionen/admin/articles/`). Text und
    Katalog verbindet nur der Name: Wird im Katalog etwas umbenannt oder geloescht, erscheinen
    die Texte dazu unter den Kacheln als "Ohne Eintrag im Armeekatalog" und lassen sich dort
    neu zuordnen oder loeschen.
  - `community/wanted/` -- "Radish sucht" unter `/games/community/radish-sucht`:
    alle Beitraege, der neueste zuerst (`api/public/wanted/`, geht auch ohne
    Token). Den einzelnen Beitrag zeigt hier wie bei den News `shared/post-card/`. Mit der Rolle
    "Radish-Admin" lassen sich Beitraege hier anlegen, aendern und nach
    Rueckfrage loeschen (`api/admin/wanted/`, Formular wie bei den News `shared/post-form/`).
  - `admin/` -- nur sichtbar/erreichbar mit der Keycloak-Realm-Rolle
    "Radish-Admin" oder "Admin-Armee", mit Unternavigation (`admin-shell.component.ts`).
    "Admin-Armee" oeffnet nur den Armee-Katalog, "Radish-Admin" alles andere; wer beides
    braucht, hat beide Rollen:
    - `/games/admin/servers` -- listet die angemeldeten Game-Server auf
      (`api/admin/servers/`, pollt alle 5s wie `list/`).
    - `/games/admin/catalog` -- pflegt den Armee-Katalog, nur mit der Rolle "Admin-Armee"
      (`api/armies/admin/catalog/`, Modelle in `catalog/catalog-config.ts`): je
      Modell (Spezies, Einheitentypen, Entitaetsprofile, Waffen,
      Ausruestung) eine Seite zum Anlegen (`.../new`) und eine zum Aendern
      (`.../edit`) mit Suche im Namen -- bewusst keine Liste aller
      Eintraege. Alle Werte sind jederzeit aenderbar und jeder Eintrag loeschbar, auch
      wenn Spieler ihn verwenden. Vor dem Loeschen nennt die Rueckfrage die Folgen
      (`catalog/removal-question.ts`, Zahlen aus `.../removal-impact/`).
    - `/games/admin/terrain` -- die Werte der Tile-Typen (`api/admin/terrain/`,
      `terrain/terrain-admin.component.ts`): MV, CV und unbegehbar je Typ in
      einer Tabelle, je Zeile gespeichert. Nichts anzulegen oder zu loeschen
      -- die Typen gehoeren zum Spiel. Gilt ab dem naechsten Spielstart.
    - `/games/admin/maps` -- die Karten (`api/admin/maps/`, `maps/`): die
      Liste der Namen mit Loeschen, dazu ein Editor fuer eine neue
      (`maps/new`) und je Karte (`maps/edit/<name>`). Im Editor Gelaende,
      Hoehe und Siegfelder Feld fuer Feld malen, in den Farben des Clients;
      gespeichert wird die ganze Karte, pruefen tut das Backend
      (`map-draft.ts` haelt den Stand als unveraenderliche Werte).
    - `/games/admin/chats` -- loescht nach Rueckfrage alle noch nicht abgeholten
      Chatnachrichten aller Spieler (`DELETE api/admin/chats/`); lesen lassen sie
      sich hier nicht.
- `src/app/shared/game-canvas` -- `GameCanvasComponent`: Canvas und
  WASM-Client (`client.js`/`client.wasm`), aktuell ohne Verbindung zu einem
  Spielserver (die bisherige WebRTC/Relay-Verbindung ist entfernt, siehe
  Root-`README.md`) -- eingebettet sowohl in `pages/game` (`/game/:name`)
  als auch direkt in `pages/games/current` (kein Seitenwechsel dafuer
  noetig).
- `src/app/pages/game` -- eigenstaendige Seite fuer `/game/:name`: nur noch
  Titel/Zurueck-Link als Rahmen um `GameCanvasComponent`. Nach dem
  Erstellen/Beitreten (`create/`/`join/`) geht es nicht mehr hierher,
  sondern zu `/games/lobby` -- die Route bleibt aber fuer einen direkten
  Aufruf bestehen.

## Code-Qualitaet

Neben dem Compiler -- TypeScript mit `"strict": true` und Angular mit
`strictTemplates` (siehe `tsconfig.json`) -- prueft ESLint den Code. Es gibt
noch keine CI und keine pre-commit-Hooks: die Pruefung wird vor dem Commit
von Hand ausgefuehrt und soll ohne Befund durchgehen.

```bash
npm install
npm run lint
```

### Stil

Der Code orientiert sich an zwei Style Guides:

- [Angular Style Guide](https://angular.dev/style-guide) -- Aufbau, Benennung
  und Dateistruktur von Komponenten, Services und Routen (z.B. eine
  Komponente je Datei, `*.component.ts`, Praefix `app`).
- [Google TypeScript Style Guide](https://google.github.io/styleguide/tsguide.html)
  -- fuer TypeScript allgemein, passend zum Google Python Style Guide im
  Backend und im game-server.

### Ohne zone.js

Die App laeuft zonenlos (`provideZonelessChangeDetection()` in
[`src/app/app.config.ts`](src/app/app.config.ts)); zone.js ist weder
Abhaengigkeit noch Polyfill. Angular zeichnet nur neu, wenn sich ein Signal
aendert, ein Template-Ereignis oder ein Output feuert. Zustand, der sich
asynchron aendert -- HTTP-Antworten, Polling, Timer, WebSocket --, gehoert
deshalb in ein `signal()`. Ein normales Feld, das nur in einem `subscribe()`
oder `.then()` gesetzt wird, erscheint sonst erst beim naechsten Neuzeichnen.

Die Werkzeuge pruefen davon nur einen Teil; der Rest ist Sache des Reviews.
Kommentare sind deutsch, wie im uebrigen Projekt.

### Statische Analyse mit ESLint

Konfiguration: [`eslint.config.js`](eslint.config.js), aufgerufen ueber
`ng lint` (Ziel `lint` in `angular.json`, Builder von angular-eslint).

- Regelsaetze: die empfohlenen von ESLint, `typescript-eslint` (inklusive
  `stylistic`, z.B. `T[]` statt `Array<T>`) und `angular-eslint` fuer
  TypeScript und Templates, dazu dessen Regeln zur Barrierefreiheit in
  Templates.
- Selektoren: Komponenten `app-...` (kebab-case), Direktiven `appName`
  (camelCase), wie das Praefix in `angular.json`.
- Ausnahmen an einzelnen Stellen nur mit Begruendung in der Zeile darueber,
  z.B. `<!-- eslint-disable-next-line ... -->` in Templates.

Die Versionen passen zu Angular 20: `angular-eslint` 20.x unterstuetzt ESLint
8 und 9, nicht 10 -- deshalb ESLint 9.
