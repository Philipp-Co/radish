#ifndef __RAD_SERVER_INTERFACE_CODEC_H__
#define __RAD_SERVER_INTERFACE_CODEC_H__

///
/// @file codec.h
/// @brief Das gemeinsame Ergebnis der Uebersetzung zwischen Nachrichten und Spiel.
///
/// interface/ ist die Aussengrenze des Servers. request.h macht aus einer Nachricht
/// eine Anfrage oder ein Kommando, event.h und response.h machen aus Ereignissen
/// und Antworten wieder Nachrichten. Was dazwischen liegt -- zu entscheiden, ob das
/// Kommando gilt, und es auszufuehren --, gehoert nach control/.
///
/// @code{.unparsed}
///     Nachricht --->| interface/ |---> RAD_Command_t --------->| control/ |---> game/
///     Nachricht <---|            |<--- RAD_CommandResponse_t <-+
/// @endcode
///
/// @par Nur Bytes, kein Zustand.
/// Das Modul aendert nie einen Spielzustand und deutet ein Kommando auch nicht.
///
/// @par Protobuf bleibt in den Quelldateien.
/// Das Byteformat ist Protobuf (radish/protobuf/*.proto, uebersetzt nach
/// message.pb-c.h ueber das Ziel radish_protobuf). Wie beim Client
/// (client/src/io/net_codec.h) sehen nur die .c-Dateien unter src/interface/ die
/// generierten NetXxx-Typen und die protobuf-c-Symbole. Die Header zeigen nur Typen
/// aus game/ und #RAD_NetCodecResult_t.
///
/// @par Zucchini bleibt draussen.
/// Das Modul bekommt einen Bytebereich und schreibt in einen -- wer die Bytes
/// gebracht hat, ist ihm gleich. Damit laesst es sich ohne Shared Memory pruefen,
/// und die Strecke waere austauschbar. Das 8-Byte-Codefeld vor jedem Paket wertet
/// zucchini_server selbst aus (Whitelist) und schneidet es ab.
///

///
/// @brief Wie eine Uebersetzung ausging.
///
typedef enum
{
    /// Uebersetzt.
    RAD_NET_CODEC_OK = 0,

    /// Die Kommandoart ist in command.proto nicht abgebildet: beim Lesen ein
    /// eingebettetes NetCommandRequest ganz ohne gesetzten Zweig (commands_case
    /// NOT_SET), beim Schreiben eine Antwort auf ein anderes Kommando als
    /// move_unit, deploy_unit, end_turn oder attack.
    RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE,

    /// Die Anzahl der Felder eines Pfades liegt nicht in [2, RAD_PATH_MAX_STEPS].
    RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT,

    /// Die gepackte Nachricht waere laenger, als der uebergebene Puffer fasst.
    RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL,

    /// Die Bytes liessen sich nicht als NetUserRequest lesen -- kaputte oder fremde
    /// Daten.
    RAD_NET_CODEC_ERROR_DECODE_FAILED,

    /// Die NetUserRequest (oder eine ihrer eingebetteten Nachrichten) ist
    /// strukturell nicht das, was ihr data_case/commands_case behauptet: ein als
    /// gesetzt markierter Zweig, dessen Zeiger trotzdem NULL ist, ein anderer Zweig
    /// als der erwartete, oder ein Wert, der nicht in das Spiel passt.
    RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE,

    /// Die Nachricht ist kuerzer als die 8 Byte Absender, die ihr das Backend
    /// voranstellt (RAD_ParseSenderFromMessage()).
    RAD_NET_CODEC_ERROR_NO_SENDER,

    /// Ein Wert aus dem Spiel passt nicht auf die Strecke: eine negative Koordinate,
    /// oder mehr Felder oder Spieler, als eine Nachricht traegt (event.h). Er geht
    /// nicht verfaelscht hinaus, sondern gar nicht.
    RAD_NET_CODEC_ERROR_OUT_OF_RANGE
} RAD_NetCodecResult_t;

///
/// @brief Macht aus einem Ergebnis einen Text zum Loggen, wie RAD_ControlResultText().
///
/// @param[in] result Das Ergebnis, auch ein Wert ausserhalb der Aufzaehlung.
///
/// @return Immer ein gueltiger Zeiger auf einen festen Text; fuer einen Wert
///         ausserhalb der Aufzaehlung "unbekanntes Ergebnis".
///
const char* RAD_NetCodecResultText(RAD_NetCodecResult_t result);

#endif
