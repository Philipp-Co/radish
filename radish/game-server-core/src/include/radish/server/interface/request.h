#ifndef __RAD_SERVER_INTERFACE_REQUEST_H__
#define __RAD_SERVER_INTERFACE_REQUEST_H__

#include <stdint.h>
#include <radish/game/control/command/command.h>
#include <radish/server/interface/codec.h>
#include <radish/logging/logging.h>

///
/// @file request.h
/// @brief Liest, was ein Client schickt: Absender, Anfragen und Kommandos.
///
/// Was ankommt, ist eine NetUserRequest (protobuf/message.proto) mit dem Absender
/// davor. Sie traegt genau einen Zweig: eine Discover-, Reserve- oder
/// Einheiten-Anfrage oder ein Kommando. RAD_ParseRequestFromMessage() entpackt sie
/// einmal und sagt in #RAD_Request_t::kind, welcher es ist.
///
/// @par Ein Kommando je Nachricht.
/// Kaeme spaeter mehr als eines pro Nachricht, waere das eine Erweiterung dieser
/// Schnittstelle und keine Frage des Formats.
///
/// @par Geprueft wird nur die Form.
/// Ob der Absender mitspielt, ob ihm gehoert, was das Kommando anfasst, und ob ein
/// Ausschnitt in der Welt liegt, ist keine Frage der Nachricht. Das beantwortet
/// control/ (radish/server/control/execute.h).
///

///
/// @brief Trennt den Absender von der Nutzlast.
///
/// @par Den Absender setzt das Backend, nicht der Client.
/// Jede Nachricht, die hier ankommt, hat der WebSocket-Consumer des Backends gebaut
/// (radish/backend/api/consumers.py):
///
/// @code{.unparsed}
///     [ Zucchini-Code 8 Byte ][ Spieler-Id 8 Byte ][ NetUserRequest ]
/// @endcode
///
/// Den Code -- geheim, je Spieler und Spiel vom Backend vergeben -- prueft
/// zucchini_server gegen seine Whitelist und schneidet ihn ab. Was hier ankommt,
/// beginnt also mit der Spieler-Id: der gepackten, oeffentlichen Kennung
/// (RAD_ControlUserIdFromIdentifier()), Big-Endian. Weil nur das Backend die Codes
/// kennt, kommt keine Nachricht durch, die es nicht gebaut hat -- die Id ist damit
/// so vertrauenswuerdig wie die Anmeldung beim Backend.
///
/// Ein Kommando selbst nennt keinen Absender (command.proto): er ist @p sender, der
/// Aufrufer setzt ihn als header.user.
///
/// @param[in]  message      Die Nachricht ohne Zucchini-Code; nur gelesen. NULL: kein
///                          Absender.
/// @param[in]  size         Ihre Laenge.
/// @param[out] sender       Die Spieler-Id; bei einem Fehler unberuehrt.
/// @param[out] payload      Zeigt danach in @p message hinter den Absender, auf die
///                          NetUserRequest; bei einem Fehler unberuehrt.
/// @param[out] payload_size Die Laenge der Nutzlast, auch 0; bei einem Fehler
///                          unberuehrt.
///
/// @return #RAD_NET_CODEC_OK, oder #RAD_NET_CODEC_ERROR_NO_SENDER, wenn die
///         Nachricht kuerzer als 8 Byte ist.
///
RAD_NetCodecResult_t RAD_ParseSenderFromMessage(const uint8_t *message, uint16_t size,
                                                 RAD_UserId_t *sender,
                                                 const uint8_t **payload, uint16_t *payload_size);

///
/// @brief Ein Ausschnitt der Welt, den ein Client erkunden will, in Feldern.
///
/// Kein Kommando -- es aendert nichts am Spiel und hat deshalb auch keinen Platz in
/// RAD_Command_t.
///
typedef struct
{
    /// Linke obere Ecke, Spalte.
    uint32_t x;

    /// Linke obere Ecke, Zeile.
    uint32_t y;

    /// Breite.
    uint32_t w;

    /// Hoehe.
    uint32_t h;
} RAD_DiscoverRequest_t;

///
/// @brief Welchen Zweig eine NetUserRequest traegt.
///
typedef enum
{
    RAD_REQUEST_DISCOVER = 0,     ///< Ein Ausschnitt der Welt, in #RAD_Request_t::discover.
    RAD_REQUEST_DISCOVER_RESERVE, ///< Die Reserven des Absenders; traegt nichts.
    RAD_REQUEST_DISCOVER_UNITS,   ///< Alle Einheiten, die er sehen darf; traegt nichts.
    RAD_REQUEST_COMMAND           ///< Ein Kommando, in #RAD_Request_t::command.
} RAD_RequestKind_t;

///
/// @brief Eine gelesene Anfrage: ihr Zweig und, wenn er etwas traegt, sein Inhalt.
///
/// Ein struct statt einer union: die Felder sind klein, und ein Feld, das nicht zum
/// Zweig gehoert, ist genullt statt undefiniert.
///
typedef struct
{
    /// Welcher Zweig gesetzt war.
    RAD_RequestKind_t kind;

    /// Der Ausschnitt bei #RAD_REQUEST_DISCOVER, sonst genullt.
    RAD_DiscoverRequest_t discover;

    /// Das Kommando bei #RAD_REQUEST_COMMAND, sonst genullt. Ungenutzte Plaetze eines
    /// Pfades sind 0, dasselbe Kommando ergibt so immer dieselbe Struktur.
    RAD_Command_t command;

    /// Die Correlation-Id, die der Client mitschickt (NetUserRequest.correlation_id),
    /// mit Null abgeschlossen. Leer, wenn die Anfrage keine traegt oder keine im Format
    /// des Logs: genau #RAD_LOG_CORRELATION_ID_LENGTH Hex-Zeichen in Kleinbuchstaben.
    char correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1];
} RAD_Request_t;

///
/// @brief Liest eine Anfrage (NetUserRequest, protobuf/message.proto), gleich welchen
///        Zweigs.
///
/// Die Nachricht wird genau einmal entpackt. Beim Kommando sind move_unit,
/// deploy_unit, end_turn und attack abgebildet -- alles, was protobuf/command.proto
/// kennt. command_request.id geht in header.sequence. Einen Absender traegt das
/// Kommando nicht -- header.user bleibt RAD_USER_NONE, bis der Aufrufer den Absender
/// aus RAD_ParseSenderFromMessage() eintraegt. Die Sequenznummer ist im .proto uint32, im Kommando uint64 -- die
/// Umkehrung der Anmerkung beim Client zum Encodieren (net_codec.h dort), hier also
/// eine Erweiterung.
///
/// Die Correlation-Id kommt vom Client und wird deshalb geprueft: eine, die nicht
/// das Format des Logs hat, zaehlt wie keine (#RAD_Request_t::correlation_id leer),
/// die Anfrage gilt trotzdem.
///
/// @param[in]  message     Die Nutzlast hinter dem Absender; nur gelesen, nicht
///                         nullterminiert.
/// @param[in]  size        Ihre Laenge.
/// @param[out] out_request Die Anfrage; bei einem Fehler unberuehrt.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_DECODE_FAILED fuer Bytes, die keine
///         NetUserRequest sind; #RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE fuer eine ohne
///         Zweig, einen gesetzten Zweig ohne Inhalt oder ein Feld jenseits von int16;
///         #RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE fuer ein Kommando ohne Zweig;
///         #RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT fuer einen Zug mit weniger als 2
///         oder mehr als RAD_PATH_MAX_STEPS Feldern.
///
RAD_NetCodecResult_t RAD_ParseRequestFromMessage(const uint8_t *message, uint16_t size,
                                                  RAD_Request_t *out_request);

#endif
