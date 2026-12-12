---
name: wasm-client
description: Wie im Wasm-Client von radish (radish/client/, C mit Emscripten und SDL2) gearbeitet wird. Beschreibt die MVC-Schichten mit ihren erlaubten Zugriffen, den Pub/Sub-Weg vom Model zur View, Kapselung, die Grenze für die zyklomatische Komplexität (höchstens 5), Docstrings und Tests. Nutze diesen Skill immer, bevor du Code unter radish/client/ planst, schreibst, änderst, reviewst oder testest. Das gilt auch für kleine Bugfixes, neue Views, Eingaben, Kontextmenüs, Animationen, Rendering, Model-Felder, Observer, Control-Funktionen oder neue Server-Ereignisse im Client, selbst wenn „Wasm“ oder „Client“ nicht ausdrücklich fällt.
---

# Arbeiten im Wasm-Client

Gilt für alles unter `radish/client/`. Bauen, die Brücke zum Frontend und die Assets
stehen in `radish/client/CLAUDE.md`. Stil (Allman, `RAD_`-Präfix, `int32_t`,
Header-Guards) und das Unity-Muster stehen in `radish/game/CLAUDE.md`. Dieser Skill
beschreibt, **wie** man hier Code ändert: welche Schicht was darf, wie Model und View
zusammenhängen und welche Maßstäbe für neuen Code gelten.

## Vorgehen

1. **Erst denken, dann schreiben.** Nenne vor dem ersten Edit kurz:
   - welche Schicht(en) betroffen sind und warum,
   - welche Annahmen du triffst (z.B. „der Server meldet das schon als Ereignis“),
   - mehrere Lesarten der Aufgabe, statt still eine zu wählen,
   - einen einfacheren Weg, wenn es einen gibt.

   Bist du unsicher, frag nach. Das gilt besonders, wenn sich eine Aufgabe nur mit einem
   Zugriff gegen die Schichtregeln lösen lässt: dann soll fast immer etwas an die falsche
   Stelle.
2. **Das Ziel als Prüfung formulieren.** Bei einem Bug kommt zuerst ein Test, der ihn
   zeigt, danach wird er grün. Eine neue Funktion bekommt einen Test, der das gewünschte
   Verhalten beschreibt. Bei einem Refactoring sind die Tests vorher und nachher grün. Was
   sich nicht auf dem Host testen lässt (SDL, Emscripten), braucht ein anderes
   Erfolgskriterium; nenne es (z.B. „Objektdatei übersetzt ohne Warnung“, „im Browser zu
   sehen“).
3. **So wenig Code wie möglich.** Keine Abstraktion auf Vorrat, keine Konfiguration oder
   Flexibilität, nach der niemand gefragt hat, keine Fehlerbehandlung für Fälle, die nicht
   eintreten können. Prüffrage: Würde ein Senior Engineer das überkompliziert nennen? Dann
   vereinfachen, auch neu schreiben, wenn 50 Zeilen statt 200 reichen.
4. **Chirurgisch ändern.** Jede geänderte Zeile muss sich auf den Auftrag zurückführen
   lassen. Nichts umformatieren, nichts nebenbei aufräumen, bestehende Kommentare bleiben,
   der vorhandene Stil gilt. Fällt dir etwas auf (z.B. eine alte Schichtverletzung),
   nenne es am Ende, statt es mitzuändern.

## Architektur: MVC

| Schicht | Verzeichnis | Inhalt |
|---|---|---|
| Model | `src/model/` | Nur Daten: ein Abbild dessen, was der Server geschickt hat. Keine Regeln, keine Simulation. Feste Felder, kein Heap. |
| View | `src/view/` | Anzeige (SDL2) und Eingaben des Benutzers. |
| Control | `src/control/` | Logik: Regeln und Berechnungen; aus Eingaben werden Kommandos. |

Erlaubt sind nur diese Zugriffe:

```
View ──► Control ──► Model
  │                    ▲
  └────────────────────┘
```

- **View → Model:** lesen, an- und abmelden (Pub/Sub).
- **View → Control:** Eingaben verarbeiten lassen.
- **Control → Model:** lesen und ändern.

Das gilt auch für `#include`: das Model kennt weder View noch Control, Control kennt
keine View. Ruft Control die View oder rechnet die View eine Regel aus, gehört der Code
in die andere Schicht.

### Der Kreislauf

1. Der Benutzer gibt in der View etwas ein (Klick, Taste, Kontextmenü).
2. Die View ruft eine Funktion aus `control/` und rechnet selbst nichts aus.
3. Control ändert das Model.
4. Das Model meldet die Änderung über Pub/Sub, die View aktualisiert sich im Callback.

Die View zeichnet nach einer Eingabe also nicht auf Verdacht neu, sondern erst, wenn das
Model meldet. So zeigt sie immer den Stand des Models, gleich wer es geändert hat.

### Die Verbindung (`src/io/`)

`io` steht neben den drei Schichten und gehört zur Control-Seite:

- Control verschickt Kommandos über `io/net_request/` (z.B. `RAD_ControlMoveUnit` →
  `RAD_IoNetRequestMove`). Was der Server entscheidet (Zug, Angriff, Aufstellen),
  schreibt Control **nicht** selbst ins Model.
- Was der Server meldet, schreibt `io/net_event_handler/` (je Ereignis eine Datei) ins
  Model, auch die Bestätigung eines Kommandos (`command_response.c`). Für das Model ist
  das ein weiterer Schreiber auf der Control-Seite; die View erfährt es wie jede Änderung
  über Pub/Sub.
- Die View ruft keine `RAD_IoNet…`-Funktion. Die Session (`io/net_session.h`) reicht sie
  nur an Control durch.

## Pub/Sub zwischen Model und View

Der generische Kern steht in `src/include/radish/model/events/observable.h`; außerhalb
des Models nennt ihn niemand. Jedes Model-Objekt legt eine typisierte Schicht darüber.
Ein neues beobachtbares Objekt oder Ereignis folgt dem Muster von `model/unit.h`:

- Das Objekt trägt ein Feld `RAD_ModelObservable_t observable;`, das nur über
  `Subscribe` angefasst wird.
- Dazu ein Ereignis-Enum (`RAD_Client<X>Event_t`) und ein Beobachter-Struct mit
  `user_argument` und je Ereignis einem Callback. Ein `NULL`-Callback heißt: dieses
  Ereignis nicht.
- `RAD_Client<X>Subscribe(const X *, Observer)` und
  `RAD_Client<X>Unsubscribe(const X *, const void *user_argument)` nehmen das Objekt
  `const`, denn die Beobachterliste ist kein Zustand des Models.
- Jede ändernde Model-Funktion meldet, was sich geändert hat. Lehnt sie ab, meldet sie
  nichts.
- Was **neu** in einem Behälter entsteht, meldet der Behälter (Welt, Reserve): vorher
  kann sich niemand am Objekt anmelden.
- Nach `removed` ist der Beobachter abgemeldet.
- Grenzen: `RAD_MODEL_OBSERVERS_MAX` (4) Beobachter je Objekt, `RAD_MODEL_EVENTS_MAX`
  (10) Ereignisse je Modell. Reicht das nicht, frag, bevor du eine Grenze anhebst.
- Ein beobachtbares Objekt nie mit `*a = *b` ersetzen, das überschreibt seine
  Beobachter und meldet nichts. Eine Einheit ersetzt `RAD_ClientUnitAssign`.

In der View: anmelden, sobald sie das Objekt kennt (beim Anlegen oder im
`created`-Callback des Behälters), abmelden, bevor sie zerstört wird. Das
`user_argument` ist die View selbst.

```c
if(!RAD_ClientTileSubscribe(tile, (RAD_ClientTileObserver_t){
    .user_argument = iso_map_view,
    .changed = RAD_IsoMapViewOnTileChanged,
    .removed = RAD_IsoMapViewOnTileRemoved
}))
{
    RAD_LogWarning(RAD_ISO_MAP_VIEW_LOG_NAME, "Feld (%d, %d) nicht beobachtbar", (int)tile->x, (int)tile->y);
}
```

## Wo gehört es hin?

| Aufgabe | Ort |
|---|---|
| Neue Information vom Server festhalten | Feld im Model und eine ändernde Funktion, die meldet |
| Neues Server-Ereignis verarbeiten | `io/net_event_handler/<ereignis>.c`, schreibt ins Model |
| Protobuf in eigene Typen übersetzen | nur `io/net_codec.c` (Kette in `radish/protobuf/CLAUDE.md`) |
| Regel, Berechnung, Entscheidung | `control/`, möglichst als reine Funktion |
| Eingabe wird Kommando an den Server | `control/<kommando>.c` über `io/net_request/` |
| Zeichnen, Animation, Eingabe annehmen | `view/` |
| Darstellungstypen (`RAD_Iso*`) | `view/rendering/`, getrennt vom Model |

Neue `.c`-Dateien gehören in `radish/client/CMakeLists.txt` (dort gibt es keinen Glob).

## Kapselung

Was ein Benutzer eines Moduls nicht verwenden darf, sieht er auch nicht:

- Helfer innerhalb einer `.c` sind `static` (auch sie mit `RAD_`-Präfix).
- Der Header unter `src/include/radish/<schicht>/` enthält nur, was andere Module
  brauchen.
- Was mehrere Dateien eines Moduls teilen, sonst aber niemand, steht in einem Header
  neben den Quellen (wie `src/io/net_event_handler/common.h` oder
  `src/view/rendering/iso_tile/common.h`) und nicht unter `src/include/`.
- Komponenten mit eigenem Zustand (Views) sind unvollständige Typen:
  `typedef struct RAD_FooView RAD_FooView_t;` im Header, das Struct in der `.c`, Zugriff
  nur über Funktionen.
- Model-Structs sind offen (feste Felder, kein Heap). Geändert wird trotzdem nur über
  die Funktionen des Models, damit jede Änderung gemeldet wird.

## Code-Qualität

**Zyklomatische Komplexität höchstens 5, so niedrig wie möglich.** Gemessen wird mit
`lizard` (installiert):

```bash
lizard -C 5 -w radish/client/src/control/move_unit.c
```

`-w` gibt nur die Funktionen über 5 aus. Jedes `if`, `for`, `while`, `case`, `&&`, `||`
und `?:` zählt eins. Was hilft: früh zurückkehren, `static`-Helfer mit sprechenden
Namen, Tabellen statt langer `switch`-Blöcke.

Im bestehenden Code liegen viele Funktionen darüber. Neue Funktionen halten die Grenze.
Eine bestehende Funktion, die du für den Auftrag änderst, darf nicht komplexer werden.
Zerlegt wird sie nur, wenn der Auftrag sie ohnehin umbaut; sonst nennen und fragen.

**Namen statt Kommentare.** Variablen-, Funktions- und Modulnamen sagen, was geschieht.
Ein Inline-Kommentar steht nur dort, wo das Warum nicht aus dem Code hervorgeht, und ist
dann kurz.

**Docstrings an jeder öffentlichen Funktion**, im Header, mit `///`, auf Deutsch: was
sie tut, was sie zurückgibt, was sie meldet und wann sie ablehnt. `static`-Funktionen
brauchen keinen, wenn ihr Name reicht. Form und Doxygen-Befehle stehen im Skill
`c-doxygen`.

## Tests

- **Bestehende Tests nur mit Erlaubnis ändern.** Muss ein Test angepasst werden, halt
  an, sag welcher und warum, und frag.
- **Neue Funktionen bekommen Tests.** Wenige Tests, die viel abdecken: einer je
  Verhalten über die öffentliche Schnittstelle, nicht einer je Funktion oder Zweig. Ein
  Test „Mitglied anhängen meldet changed und zählt mit“ prüft Model-Funktion und Meldung
  zusammen.
- Auf dem Host getestet wird, was ohne SDL und Emscripten auskommt: das Model,
  rechnende Control-Funktionen (`visibility.c`, `line_of_sight.c`, `terrain.c`) und die
  Leser in `view/rendering/`. `io/net_request/`, `net_transport.c` und einige Handler
  brauchen Emscripten. Schreib neue Logik deshalb als umgebungsfreie Funktion, dann ist
  sie testbar.
- Aufbau: `radish/client/test/test_<modul>.c`. Die Datei und die getesteten Quellen in
  `test_client` eintragen (`test/CMakeLists.txt`), Prototyp und `RUN_TEST` in
  `test/main.c` (Unity ohne Generator). Testnamen auf Deutsch und als Verhalten, z.B.
  `test_unit_mitglied_anhaengen_meldet_changed`.

```bash
cmake --build build-host --target test_client
ctest --test-dir build-host -R '^client$' --output-on-failure
```

Code, der nur unter Emscripten läuft, wenigstens übersetzen, ohne `client` zu linken:
der Link-Schritt überschreibt `radish/web/` (siehe `radish/client/CLAUDE.md`).

## Vor dem Abschluss

- Jede geänderte Zeile gehört zum Auftrag.
- Keine Zugriffe außer View → Model, View → Control und Control → Model. Beide Befehle
  geben nichts aus:

  ```bash
  grep -rn '#include <radish/\(view\|control\|io\)' radish/client/src/model radish/client/src/include/radish/model
  grep -rn '#include <radish/view' radish/client/src/control radish/client/src/include/radish/control
  ```
- Model-Änderungen werden über Pub/Sub gemeldet, die View reagiert im Callback.
- `lizard -C 5 -w` meldet keine neue oder geänderte Funktion.
- Öffentliche Funktionen haben einen `///`-Docstring, Helfer sind `static`.
- Neue Funktionen sind getestet, bestehende Tests unverändert (oder die Änderung ist
  erlaubt), `ctest -R '^client$'` ist grün.
- Annahmen und Auffälligkeiten sind dem Nutzer genannt.
