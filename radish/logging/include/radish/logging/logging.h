#ifndef __RAD_LOGGING_LOGGING_H__
#define __RAD_LOGGING_LOGGING_H__

#include <stdbool.h>

///
/// @file logging.h
/// @brief Das Log von radish: eine Zeile je Meldung, mit Zeit, Stufe,
///        Correlation-Id, Instanz und dem Modul, das meldet.
///
/// radish_logging ist eine eigene Bibliothek (radish/logging/) und kennt keinen
/// ihrer Nutzer. Es benutzen sie der Server (game-server-core) und die
/// Spielbibliothek (radish_game). Sie braucht libc und POSIX (open, write,
/// clock_gettime) und sonst nichts.
///
/// Jede Meldung ist genau eine Zeile:
///
/// @code{.unparsed}
/// [zeitstempel][loglevel][correlation-id][instanz][name]: text
///
/// [2026-12-10T14:03:12.001Z][INFO   ][-][game-instance-1][main]: Spielstart eingerichtet, Welt 12 x 12 Felder, 2 Mitspieler.
/// [2026-12-10T14:03:12.345Z][INFO   ][3f2a9c0e5b7d41e800000000000002a1][game-instance-1][game/control/move_unit]: Einheit 4 zieht nicht: die Einheit gibt es nicht
/// [2026-12-10T14:03:12.346Z][WARNING][3f2a9c0e5b7d41e800000000000002a1][game-instance-1][main]: -> unit nicht abgeschickt -- Ringpuffer voll?
/// @endcode
///
/// @par Die Felder.
///   - zeitstempel: ISO 8601 in UTC mit Millisekunden und "Z". Server, Container
///     und Backend stehen nicht unbedingt in derselben Zeitzone, und so laesst
///     sich die Spalte als Text sortieren.
///   - loglevel: DEBUG, INFO, WARNING oder ERROR, mit Leerzeichen auf sieben
///     Zeichen aufgefuellt -- der Text beginnt untereinander an derselben Stelle.
///   - correlation-id: die aus RAD_LogSetCorrelationId(), sonst "-".
///   - instanz: die aus RAD_LogInitialize(), im Server der Zucchini-Name; sonst "-".
///   - name: das Modul, das meldet, wie der Aufrufer es angibt (RAD_LogInfo()
///     usw.) -- etwa "main", "control/execute" oder "interface/game_report".
///
/// @par Kein Feld faellt weg.
/// Fehlt ein Wert, steht "-" in den Klammern. So liegt jedes Feld in jeder Zeile
/// an derselben Stelle, und ein Ausdruck, der die Zeile zerlegt, muss nicht raten.
/// Aus demselben Grund wird ein "]" oder ein Zeilenumbruch in Correlation-Id,
/// Instanz oder Name zu "_".
///
/// @par Das Modul besitzt seine Datei.
/// RAD_LogInitialize() oeffnet sie, RAD_LogClose() schliesst sie; niemand sonst
/// fasst sie an. Vor RAD_LogInitialize() und nach RAD_LogClose() geht jede Zeile
/// nach stdout -- so erscheint auch eine Meldung, die kommt, bevor main so weit
/// ist (etwa ein falscher Aufruf), oder eine beim Herunterfahren.
///
/// @par Eine Zeile steht fuer sich.
/// Jede Zeile traegt ihren ganzen Kopf; Folgezeilen ohne Kopf gibt es nicht.
/// Den Zeilenumbruch setzt das Modul; ein "\n" im Text wird zum Leerzeichen.
///
/// @par Ein Schreibvorgang je Zeile.
/// Die Zeile wird erst ganz gebaut und dann auf einmal geschrieben, hoechstens
/// #RAD_LOG_LINE_LENGTH Bytes. Bis PIPE_BUF (unter Linux 4096) schreibt write in
/// eine Pipe am Stueck -- schreiben mehrere Prozesse in denselben Strom, laufen
/// ihre Zeilen nicht ineinander.
///
/// @par Ein Strom fuer alle Stufen.
/// Fehler gehen nicht getrennt nach stderr: zwei Stroeme kommen im Container in
/// beliebiger Reihenfolge an, und dann stuende eine Warnung vor dem Kommando, das
/// sie ausgeloest hat. Die Stufe steht in der Zeile.
///
/// @par Ein Log je Prozess, ohne Handle.
/// Der Zustand (Datei, Instanz, Schwelle, Correlation-Id) liegt im Modul und nicht
/// in einem Objekt, das man herumreicht: sonst braeuchte jede Funktion, die etwas
/// melden will, einen Parameter mehr -- quer durch Server und Spielbibliothek.
/// Gedacht ist es fuer Programme mit einem Thread wie den Server; das Modul
/// sperrt nichts.
///
/// @par Stufen, aufsteigend.
/// Eine Meldung erscheint, wenn ihre Stufe mindestens die Schwelle ist. Im
/// Server heisst das:
///   - DEBUG: jede Nachricht, jedes Ereignis -- zum Nachvollziehen eines Spiels.
///   - INFO: Start, Ende, Spielstart, Spieler verbunden, Spielende.
///   - WARNING: etwas ging nicht, der Server laeuft weiter (verworfene Nachricht,
///     Ringpuffer voll, Spielende nicht gemeldet).
///   - ERROR: der Server kann nicht weiter oder steht ohne Spiel da.
///
/// @par Wozu die Instanz.
/// Im Container laufen vier Server-Prozesse nebeneinander, jeder mit seinem
/// Log. Schreiben sie in denselben Strom -- ueber supervisord nach stdout, und der
/// stellt nichts davor (docker/game-server/supervisord.conf) --, sagt erst das
/// Feld instanz, von welchem eine Zeile kommt.
///
/// @warning Nicht aus einem Signal-Handler rufen. Formatieren und Schreiben sind
///          nicht async-signal-safe. Im Server setzen die Handler nur ein Flag
///          (game-server-core/src/main.c), gemeldet wird in der Schleife.
///

///
/// @brief Wie lang eine Zeile hoechstens wird, Kopf und Zeilenumbruch eingeschlossen.
///
/// Was laenger ist, wird abgeschnitten und endet mit "...".
///
#define RAD_LOG_LINE_LENGTH 1024

///
/// @brief Wie lang eine Correlation-Id ist, in Bytes ohne die abschliessende Null.
///
#define RAD_LOG_CORRELATION_ID_LENGTH 32

///
/// @brief Stellt das Log ein und oeffnet seine Datei.
///
/// Die Datei wird angehaengt, nicht ueberschrieben: startet supervisord den
/// Server neu, bleibt stehen, was vorher geschrieben wurde. Ist schon eine Datei
/// offen, wird sie vorher geschlossen. Darf mehrmals gerufen werden; es gilt der
/// letzte Aufruf.
///
/// Die Umgebung liest das Modul nicht: main holt @p level aus RADISH_LOG_LEVEL
/// und reicht es durch.
///
/// @param[in] path     Der Pfad der Datei. NULL: das Log schreibt nach stdout.
/// @param[in] instance Steht in jeder Zeile im Feld instanz, im Server der
///                     Zucchini-Name. Wird kopiert; ein zu langer wird gekuerzt.
///                     NULL oder leer: "-".
/// @param[in] level    Die Schwelle als Text: "debug", "info", "warning" oder
///                     "error", gross oder klein geschrieben. NULL, leer oder
///                     unbekannt: INFO -- bei unbekanntem Text mit einer WARNING
///                     im Log, die ihn nennt.
///
/// @return true, wenn das Log in die Datei bzw. nach stdout schreibt. false, wenn
///         sich die Datei nicht oeffnen laesst; das Log schreibt dann nach
///         stdout, Instanz und Schwelle gelten trotzdem, und errno sagt, warum.
///
bool RAD_LogInitialize(const char *path, const char *instance, const char *level);

///
/// @brief Schliesst die Datei des Logs.
///
/// Danach geht jede Zeile wieder nach stdout; Instanz, Schwelle und
/// Correlation-Id bleiben, damit auch Meldungen beim Herunterfahren zuzuordnen sind. Ohne offene
/// Datei tut es nichts; zweimal rufen schadet nicht.
///
void RAD_LogClose(void);

///
/// @brief Setzt die Correlation-Id fuer alle folgenden Zeilen.
///
/// Im Server um die Bearbeitung einer Nachricht herum: alles, was zu ihr
/// geschrieben wird, traegt dieselbe Id, auch wenn Zeilen anderer Prozesse
/// dazwischen stehen. Gilt, bis RAD_LogClearCorrelationId() oder der naechste
/// Aufruf kommt.
///
/// @param[in] id Die Id, #RAD_LOG_CORRELATION_ID_LENGTH Bytes lang. Wird kopiert;
///               eine laengere wird gekuerzt. NULL oder leer: wie
///               RAD_LogClearCorrelationId().
///
void RAD_LogSetCorrelationId(const char *id);

///
/// @brief Nimmt die Correlation-Id weg; ab jetzt steht "-" im Feld.
///
void RAD_LogClearCorrelationId(void);

///
/// @brief Liefert die Correlation-Id, die gerade gilt.
///
/// So, wie sie im Feld steht: gekuerzt und bereinigt wie bei
/// RAD_LogSetCorrelationId(). Damit kann, wer waehrend der Bearbeitung einer
/// Nachricht etwas verschickt, dieselbe Id mitgeben, ohne sie herumzureichen.
///
/// @return Die Id, mit Null abgeschlossen; ein leerer Text, wenn keine gesetzt ist.
///         Nie NULL. Der Text gehoert dem Log und gilt bis zum naechsten
///         RAD_LogSetCorrelationId() oder RAD_LogClearCorrelationId(); wer ihn
///         laenger braucht, kopiert ihn.
///
const char *RAD_LogCorrelationId(void);

///
/// @brief Schreibt eine Zeile mit Stufe DEBUG.
///
/// @param[in] name   Das Modul, das meldet, etwa "control/execute". Ein zu
///                   langer wird gekuerzt. NULL oder leer: "-".
/// @param[in] format Der Text wie bei printf, ohne "\n" am Ende -- den setzt das Modul.
/// @param[in] ...    Die Argumente zu @p format.
///
void RAD_LogDebug(const char *name, const char *format, ...)
    __attribute__((format(printf, 2, 3)));

///
/// @brief Schreibt eine Zeile mit Stufe INFO.
///
/// @param[in] name   Das Modul, das meldet, etwa "control/execute". Ein zu
///                   langer wird gekuerzt. NULL oder leer: "-".
/// @param[in] format Der Text wie bei printf, ohne "\n" am Ende -- den setzt das Modul.
/// @param[in] ...    Die Argumente zu @p format.
///
void RAD_LogInfo(const char *name, const char *format, ...)
    __attribute__((format(printf, 2, 3)));

///
/// @brief Schreibt eine Zeile mit Stufe WARNING.
///
/// @param[in] name   Das Modul, das meldet, etwa "control/execute". Ein zu
///                   langer wird gekuerzt. NULL oder leer: "-".
/// @param[in] format Der Text wie bei printf, ohne "\n" am Ende -- den setzt das Modul.
/// @param[in] ...    Die Argumente zu @p format.
///
void RAD_LogWarning(const char *name, const char *format, ...)
    __attribute__((format(printf, 2, 3)));

///
/// @brief Schreibt eine Zeile mit Stufe ERROR.
///
/// @param[in] name   Das Modul, das meldet, etwa "control/execute". Ein zu
///                   langer wird gekuerzt. NULL oder leer: "-".
/// @param[in] format Der Text wie bei printf, ohne "\n" am Ende -- den setzt das Modul.
/// @param[in] ...    Die Argumente zu @p format.
///
void RAD_LogError(const char *name, const char *format, ...)
    __attribute__((format(printf, 2, 3)));

#endif
