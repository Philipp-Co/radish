---
name: c-doxygen
description: Wie C-Code in radish dokumentiert wird – Doxygen-Kommentare mit `///` und `@`-Befehlen, auf Deutsch, in ASCII. Beschreibt Dateikopf (@file, @brief, @par), Funktionen (@param[in/out], @return), Typen, Felder, Aufzählungen und Makros, was in den Header und was in die .c-Datei gehört, wann static-Funktionen einen Kommentar brauchen und wie man das Ergebnis mit Doxygen prüft. Nutze diesen Skill immer, bevor du in radish/game/, radish/game-server-core/, radish/client/ oder sonst in C-Code unter radish/ einen Kommentar, Docstring oder Header schreibst oder änderst – auch bei einer neuen Funktion, einem neuen Modul, einem Review von Kommentaren oder wenn der Nutzer „dokumentieren“, „Doku“, „Docstring“, „Kommentar“ oder „Doxygen“ sagt, selbst wenn es nur um eine einzelne Funktion geht.
---

# C-Code dokumentieren (Doxygen)

Gilt für eigenen C-Code unter `radish/`: `game/`, `game-server-core/`, `client/` und die
eigenen Quellen in `protobuf/`. **Nicht** für generierten Code (`*.pb-c.c/.h`) und nicht
für Fremdcode (jsmn, zucchini, Unity, SDL).

Das Vorbild im Repo ist das Log-Modul:
`radish/game-server-core/src/include/radish/server/utils/logging/logging.h` und
`radish/game-server-core/src/utils/logging/logging.c`. Im Zweifel dort nachsehen.

## Worum es geht

Ein Kommentar beschreibt den **Vertrag** und das **Warum** – nicht, was der Code Zeile
für Zeile tut. Wer eine Funktion aufruft, soll aus dem Kommentar wissen: was sie tut,
was sie mit den Parametern macht (gelesen, geschrieben, kopiert, aufbewahrt, darf NULL
sein?), was sie zurückgibt, wann sie ablehnt und was dann gilt. Wer das Modul ändert,
soll aus dem Dateikopf wissen, warum es so gebaut ist und nicht anders.

Namen tragen das Was. Ein Kommentar, der nur den Funktionsnamen in Worten wiederholt
(„Setzt die Id.“ über `set_id`), ist Rauschen – dann lieber den Vertrag dazuschreiben
(„Wird kopiert; eine längere wird gekürzt. NULL: wie Löschen.“).

## Form

- **`///`-Blöcke**, wie im ganzen Projekt, keine `/** */`. Ein Block beginnt und endet
  mit einer leeren `///`-Zeile:

  ```c
  ///
  /// @brief Schliesst die Datei des Logs.
  ///
  /// Danach geht jede Zeile wieder nach stdout. Ohne offene Datei tut es nichts;
  /// zweimal rufen schadet nicht.
  ///
  void RAD_LogClose(void);
  ```
- **`@`-Befehle**, nicht `\`-Befehle.
- **Deutsch, in ASCII:** In `.c`- und `.h`-Dateien stehen keine Umlaute – `ae`, `oe`,
  `ue`, `ss` (`zurueck`, `Groesse`, `schliesst`). So ist es überall im C-Code, und so
  bleibt es auch in Compiler-Meldungen und Terminals lesbar.
- Zeilen bis etwa 90 Zeichen, wie der umgebende Code.
- `@brief` ist **ein** Satz, mit Punkt. Was mehr ist, kommt als eigener Absatz nach einer
  leeren `///`-Zeile.

## Befehle

| Befehl | Wofür |
|---|---|
| `@file name.h` | Erste Zeile des Dateikopfs |
| `@brief` | Ein Satz: was es ist bzw. tut |
| `@param[in] name` | Parameter, der nur gelesen wird |
| `@param[out] name` | Parameter, in den geschrieben wird – sagen, was bei Fehler damit ist |
| `@param[in,out] name` | Beides |
| `@param[in] ...` | Die variablen Argumente einer printf-artigen Funktion |
| `@return` | Rückgabe, mit allen Fällen (auch Fehler, auch „immer ein gültiger Zeiger“) |
| `@par Titel.` | Ein benannter Absatz für eine Designentscheidung – der Titel ist der Grundsatz, der Absatz die Begründung |
| `@note` | Ein Hinweis, der leicht übersehen wird |
| `@warning` | Was schiefgeht, wenn man es falsch benutzt (z.B. „nicht aus einem Signal-Handler“) |
| `@todo` | Bewusst Offenes, mit dem, was fehlt |
| `@code{.unparsed}` … `@endcode` | Beispiele: Zeilenformate, Aufrufe, Dateiinhalte |
| `@p name` | Verweis auf einen Parameter im Fließtext |
| `RAD_Foo()` | Verweis auf eine Funktion – mit `()`, dann verlinkt Doxygen |
| `#RAD_MAKRO`, `#RAD_ENUM_WERT` | Verweis auf ein Makro oder einen Aufzählungswert |
| `RAD_Typ_t::feld` | Verweis auf ein Feld |
| `///<` | Kommentar hinter einem Aufzählungswert in derselben Zeile |

Fett (`**…**`) im Fließtext ist erlaubt. Ein fetter Absatzanfang wie
`/// **Ein Log je Prozess.** Der Zustand liegt …` – der bisherige Stil für
Designentscheidungen – wird zu `@par Ein Log je Prozess.` mit dem Rest als Absatz.

## Was wohin gehört

### Header (`include/radish/…/*.h`)

Der Header ist die Dokumentation des Moduls. Dort steht:

1. **Dateikopf** direkt nach den `#include`s:
   `@file`, `@brief` mit einem Satz zum Modul, dann die Begründungen als `@par`-Absätze,
   am Ende `@note`/`@warning`, wenn nötig. Hier gehört hin, *warum* das Modul so gebaut
   ist: wem es gehört, was es nicht tut, welche Schicht es benutzen darf.
2. **Jede öffentliche Funktion** mit `@brief`, `@param` für jeden Parameter und `@return`,
   wenn sie etwas zurückgibt.
3. **Jeder öffentliche Typ**: `@brief` über dem `typedef`; bei `struct` ein `///` über
   jedem Feld; bei `enum` ein `///` über jedem Wert oder `///<` dahinter.
4. **Jedes öffentliche Makro** mit `@brief`, bei Grenzen auch, was beim Überschreiten
   passiert.

### Quelldatei (`*.c`)

- Ein **Dateikopf** mit `@file` und `@brief`, wenn es zur Umsetzung etwas zu sagen gibt,
  das nicht in den Header gehört (z.B. „ein Dateideskriptor statt FILE, weil …“). Sonst
  keiner.
- **Öffentliche Funktionen** bekommen in der `.c`-Datei **keinen** zweiten Kommentar – der
  im Header gilt. Doppelte Kommentare laufen auseinander.
- **`static`-Funktionen, private Typen und Makros** bekommen einen Kommentar nur, wenn
  der Name nicht reicht: wenn es einen Vertrag gibt, den man nicht sieht (Puffergrößen,
  NULL, was mit `errno` passiert), oder ein Warum. Dann im selben Stil wie öffentliche –
  `@brief`, `@param`, `@return`. Ein `static bool is_empty(const char *text)` braucht
  keinen; ein Helfer, der `errno` erhält oder einen Puffer kürzt, schon.
- **Inline-Kommentare** (`//`) im Funktionsrumpf bleiben gewöhnliche Kommentare, kein
  Doxygen, und stehen nur dort, wo das Warum nicht aus dem Code hervorgeht.

## Muster

Ein Header, verkürzt:

```c
#ifndef __RAD_SERVER_UTILS_LOGGING_LOGGING_H__
#define __RAD_SERVER_UTILS_LOGGING_LOGGING_H__

#include <stdbool.h>

///
/// @file logging.h
/// @brief Das Log des Servers: eine Zeile je Meldung.
///
/// utils/ liegt unter interface/, control/ und model/: jede Schicht darf hierher
/// greifen, utils/ selbst kennt keine von ihnen.
///
/// @par Ein Log je Prozess, ohne Handle.
/// Der Zustand liegt im Modul und nicht in einem Objekt, das man herumreicht:
/// sonst braeuchte jede Funktion, die etwas melden will, einen Parameter mehr.
///
/// @warning Nicht aus einem Signal-Handler rufen.
///

///
/// @brief Wie lang eine Zeile hoechstens wird, Kopf und Zeilenumbruch eingeschlossen.
///
/// Was laenger ist, wird abgeschnitten und endet mit "...".
///
#define RAD_LOG_LINE_LENGTH 1024

///
/// @brief Stellt das Log ein und oeffnet seine Datei.
///
/// @param[in] path     Der Pfad der Datei. NULL: das Log schreibt nach stdout.
/// @param[in] instance Steht in jeder Zeile. Wird kopiert. NULL oder leer: "-".
/// @param[in] level    Die Schwelle als Text. Unbekannt: INFO, mit einer Warnung.
///
/// @return true, wenn das Log schreibt. false, wenn sich die Datei nicht oeffnen
///         laesst; dann geht es nach stdout, und errno sagt, warum.
///
bool RAD_LogInitialize(const char *path, const char *instance, const char *level);

#endif
```

Eine Struktur und eine Aufzählung:

```c
///
/// @brief Wie wichtig eine Meldung ist, aufsteigend.
///
typedef enum
{
    RAD_LOG_LEVEL_DEBUG = 0, ///< Jede Nachricht, jedes Ereignis.
    RAD_LOG_LEVEL_INFO,      ///< Start, Ende, Spielstart.
    RAD_LOG_LEVEL_WARNING,   ///< Etwas ging nicht, der Server laeuft weiter.
    RAD_LOG_LEVEL_ERROR      ///< Der Server kann nicht weiter.
} RAD_LogLevel_t;

///
/// @brief Was gemeldet wird: Sieger und Verlierer als Kennung.
///
typedef struct
{
    /// Die Kennung des Siegers; leer bei einem Unentschieden.
    char winner[RAD_GAME_START_IDENTIFIER_LENGTH + 1];

    /// Die Kennung des Verlierers; leer bei einem Unentschieden.
    char loser[RAD_GAME_START_IDENTIFIER_LENGTH + 1];
} RAD_GameReport_t;
```

Eine `static`-Funktion, die einen Kommentar braucht:

```c
///
/// @brief Kopiert einen Feldwert und bereinigt ihn dabei.
///
/// Ein "]" oder ein Zeilenumbruch wird zu "_"; was nicht passt, wird abgeschnitten.
///
/// @param[out] out  Das Ziel, danach immer mit Null abgeschlossen.
/// @param[in]  size Die Groesse von @p out samt Null, mindestens 1.
/// @param[in]  in   Der Wert. NULL zaehlt wie leer.
///
static void copy_field(char *out, size_t size, const char *in)
```

## Bestehende Kommentare

Der meiste Code in `game/` und `client/` hat `///`-Kommentare ohne Doxygen-Befehle. Sie
werden **nicht** in einem Rutsch umgestellt:

- Wer eine Funktion ändert, stellt **ihren** Kommentar auf Doxygen um – und nur ihren.
  Inhalt dabei erhalten: Begründungen werden `@par`, Parameterbeschreibungen `@param`,
  Rückgabesätze `@return`. Nichts weglassen, was ein Leser brauchte.
- Wer ein Modul neu anlegt, schreibt es von Anfang an vollständig in Doxygen.
- Ein ganzes Modul umstellen nur, wenn der Nutzer darum bittet.
- Stimmt ein bestehender Kommentar nicht mehr mit dem Code überein, sag es, statt ihn
  still zu korrigieren – vielleicht ist der Code falsch und nicht der Kommentar.

## Prüfen

Im Repo liegt (noch) keine `Doxyfile`. Zum Prüfen eine im Scratchpad anlegen und nur die
geänderten Dateien hineingeben:

```
INPUT                = <geänderte .h und .c>
OUTPUT_DIRECTORY     = <scratchpad>/doxy-out
GENERATE_LATEX       = NO
OPTIMIZE_OUTPUT_FOR_C = YES
EXTRACT_STATIC       = YES
WARN_IF_UNDOCUMENTED = YES
WARN_NO_PARAMDOC     = YES
QUIET                = YES
OUTPUT_LANGUAGE      = German
ENABLE_PREPROCESSING = YES
MACRO_EXPANSION      = YES
EXPAND_ONLY_PREDEF   = YES
PREDEFINED           = "__attribute__(x)="
```

```bash
doxygen <scratchpad>/Doxyfile
```

`PREDEFINED` ist nötig, sobald eine Deklaration `__attribute__((format(printf, …)))`
trägt: sonst ordnet Doxygen Deklaration im Header und Definition in der `.c`-Datei nicht
einander zu und meldet die Funktion als undokumentiert.

Erwartet: keine Ausgabe. Eine Warnung über eine undokumentierte `static`-Funktion ist in
Ordnung, wenn ihr Name reicht (siehe oben); alles andere beheben.

## Vor dem Abschluss

- Jede neue oder geänderte öffentliche Funktion, jeder Typ und jedes Makro hat im Header
  einen Kommentar mit `@brief`, `@param` für jeden Parameter und `@return`, wenn es eine
  Rückgabe gibt.
- `@param[out]` sagt, was bei einem Fehler mit dem Ziel ist; `@return` nennt alle Fälle.
- Keine öffentliche Funktion ist in Header und `.c` doppelt kommentiert.
- `static`-Funktionen haben einen Kommentar genau dann, wenn der Name nicht reicht.
- Keine Umlaute in `.c`/`.h`.
- Doxygen läuft über die geänderten Dateien ohne Warnung (bis auf bewusst unkommentierte
  `static`-Funktionen).
