#ifndef __RAD_IO_CORRELATION_ID_H__
#define __RAD_IO_CORRELATION_ID_H__

#include <stdbool.h>
#include <radish/logging/logging.h>

///
/// @file correlation_id.h
/// @brief Erzeugt die Correlation-Id einer Anfrage an den Server.
///
/// Die Id verbindet die Zeilen, die zu einer Anfrage gehoeren, im Log des
/// Clients und spaeter auch im Log des Servers (docs/logging.md). Sie hat das
/// Format des Log-Feldes: #RAD_LOG_CORRELATION_ID_LENGTH Hex-Zeichen in
/// Kleinbuchstaben, dasselbe wie uuid4().hex im Backend.
///
/// @par Zufall statt Zaehler.
/// Der Server zaehlt seine Ids hoch, weil er sie als einziger Prozess vergibt.
/// Clients gibt es viele, und keiner weiss von den anderen: erst 128 Bit Zufall
/// machen eine Kollision zwischen ihnen praktisch unmoeglich. Der Zufall kommt
/// aus getentropy(), unter Emscripten also aus crypto.getRandomValues() des
/// Browsers.
///
/// @par Nur erzeugen.
/// Das Modul setzt die Id nicht ins Log und packt sie nicht in eine Nachricht;
/// das tut, wer die Anfrage verschickt. So kommt es ohne SDL und Emscripten aus
/// und laesst sich auf dem Host testen.
///

///
/// @brief Erzeugt eine neue, zufaellige Correlation-Id.
///
/// @param[out] out Bekommt die Id, mit Null abgeschlossen. Ist kein Zufall zu
///                 haben, ist @p out danach leer.
///
/// @return true mit einer neuen Id in @p out. false, wenn getentropy() keinen
///         Zufall liefert; die Anfrage geht dann ohne Id hinaus.
///
bool RAD_NewCorrelationId(char out[RAD_LOG_CORRELATION_ID_LENGTH + 1]);

#endif
