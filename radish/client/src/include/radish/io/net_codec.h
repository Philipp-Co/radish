#ifndef __RAD_IO_NET_CODEC_H__
#define __RAD_IO_NET_CODEC_H__

#include <stddef.h>
#include <stdint.h>
#include <radish/io/net_types.h>
#include <radish/io/net_event_manager.h>
#include <radish/io/net_inbox.h>
#include <radish/logging/logging.h>

///
/// Abstraktionsschicht zwischen dem WASM-Client und der generierten Protobuf-
/// Implementierung (protobuf/*.proto, uebersetzt nach
/// build/protobuf/generated/*.pb-c.* -- siehe protobuf/CMakeLists.txt). Aufrufer
/// in main.c sehen nur die Typen aus io/net_types.h und die Verteilung aus
/// io/net_event_manager.h, keinen der generierten NetXxx-Typen und kein
/// protobuf-c-Symbol. Die *.pb-c.h landen ausschliesslich in
/// net_codec.c.
///
/// **Der Server spricht dasselbe Format.** game-server-core/src/interface/
/// (request.c, response.c, event.c) ist das Gegenstueck: dieselben protobuf/*.proto, nur ueber
/// NetUserRequest gelesen und NetServerMessage geschrieben statt umgekehrt. Ein
/// hier gepacktes Kommando laesst sich damit gegen den laufenden Server
/// verschicken -- die Abschneidung der Sequenznummer auf 32 Bit unten bei
/// RAD_NetEncodeMoveRequest ist deshalb keine hypothetische Einschraenkung,
/// sondern wirkt auf der echten Strecke.
///
/// **Beim Kommando sind Zug, Deployment, Abgeben und Angriff abgebildet** --
/// alles, was protobuf/command.proto kennt. Der Angriff (NetAttackCommand)
/// zielt auf ein Feld, wie der Client es waehlt.
///
/// **Spiel- und Tile-Ereignisse sind dagegen vollstaendig abgebildet.**
/// protobuf/event.proto/game.proto/tile.proto kennen keine nicht modellierten
/// Varianten wie command.proto -- jede Variante von NetGameEvent/NetTileEvent
/// hat ein Gegenstueck in io/net_event_manager.h und wird dorthin
/// veroeffentlicht.
///
typedef enum
{
    RAD_NET_CODEC_OK = 0,

    /// Die Kommandoart ist im Client nicht abgebildet (siehe oben): eine
    /// Antwort, deren eingebettetes NetCommandRequest gar keinen Zweig traegt
    /// (commands_case NOT_SET).
    RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE,

    /// Die Anzahl der Felder eines Pfades liegt nicht in
    /// [2, RAD_NET_PATH_MAX_STEPS] (net_types.h).
    RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT,

    /// net_user_request__pack wuerde mehr Bytes schreiben, als der uebergebene
    /// Puffer fasst.
    RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL,

    /// net_server_message__unpack konnte die Bytes nicht als NetServerMessage
    /// lesen -- kaputte oder fremde Daten.
    RAD_NET_CODEC_ERROR_DECODE_FAILED,

    /// Die NetServerMessage (oder eine ihrer eingebetteten Nachrichten) ist
    /// strukturell nicht das, was ihr data_case/event_case behauptet -- ein
    /// als gesetzt markierter Zweig, dessen Zeiger trotzdem NULL ist, oder gar
    /// kein Zweig gesetzt (*__NOT_SET).
    RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE,
    /// Fuer die Kopie einer eingehenden Nachricht war kein Speicher da
    /// (RAD_NetEnqueueServerMessage) -- sie ist verloren.
    RAD_NET_CODEC_ERROR_OUT_OF_MEMORY,
    /// RAD_NetDispatchServerMessage fand keine Nachricht in der Inbox.
    RAD_NET_CODEC_ERROR_INBOX_EMPTY
} RAD_NetCodecResult_t;

///
/// Macht daraus einen Text zum Loggen, nach demselben Muster wie
/// RAD_ControlResultText (game-server-core). Immer ein gueltiger Zeiger, auch
/// bei einem Wert ausserhalb der Aufzaehlung.
///
const char* RAD_NetCodecResultText(RAD_NetCodecResult_t result);

///
/// @brief Packt einen Zug als NetUserRequest (protobuf/message.proto) in @p buffer.
///
/// request->sequence geht in NetCommandRequest.id. Die Sequenznummer ist im .proto
/// uint32, im Client uint64 -- sie wird auf 32 Bit abgeschnitten, und der Server
/// erweitert sie beim Empfang wieder. Einen Absender traegt das Kommando nicht: ihn
/// setzt das Backend vor die Nachricht.
///
/// Wie jede Anfrage bekommt der Zug eine neue Correlation-Id (RAD_NewCorrelationId()),
/// die in der Nachricht steht und in @p out_correlation_id herauskommt.
///
/// @param[in]  request            Der Zug.
/// @param[out] buffer             Bekommt die gepackten Bytes; nur bei #RAD_NET_CODEC_OK beschrieben.
/// @param[in]  buffer_size        Die Kapazitaet von @p buffer.
/// @param[out] out_length         Bekommt die geschriebene Laenge; nur bei #RAD_NET_CODEC_OK beschrieben.
/// @param[out] out_correlation_id Bekommt die Correlation-Id der Nachricht, leer, wenn sie
///                                keine traegt; nur bei #RAD_NET_CODEC_OK beschrieben.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT bei einer
///         Schrittzahl ausserhalb von [2, #RAD_NET_PATH_MAX_STEPS];
///         #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn @p buffer zu klein ist.
///
RAD_NetCodecResult_t RAD_NetEncodeMoveRequest(const RAD_NetMoveRequest_t *request,
                                               uint8_t *buffer,
                                               size_t buffer_size,
                                               size_t *out_length,
                                               char out_correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1]);

///
/// @brief Packt ein Deployment als NetUserRequest (protobuf/message.proto, Zweig
///        command_request mit NetDeployCommand) in @p buffer.
///
/// Wie RAD_NetEncodeMoveRequest() einen Zug: Sequenznummer auf 32 Bit gekuerzt, der
/// Absender ungekuerzt. Die Koordinaten gehen als uint32 hinaus; eine negative
/// wird dabei riesig, und der Server lehnt sie ab.
///
/// @param[in]  request            Das Deployment.
/// @param[out] buffer             Wie bei RAD_NetEncodeMoveRequest().
/// @param[in]  buffer_size        Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_length         Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_correlation_id Wie bei RAD_NetEncodeMoveRequest().
///
/// @return #RAD_NET_CODEC_OK, oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn
///         @p buffer zu klein ist.
///
RAD_NetCodecResult_t RAD_NetEncodeDeployRequest(const RAD_NetDeployRequest_t *request,
                                                 uint8_t *buffer,
                                                 size_t buffer_size,
                                                 size_t *out_length,
                                                 char out_correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1]);

///
/// @brief Packt einen Angriff als NetUserRequest (protobuf/message.proto, Zweig
///        command_request mit NetAttackCommand) in @p buffer.
///
/// Wie RAD_NetEncodeDeployRequest() ein Deployment: das Zielfeld als uint32, eine
/// negative Koordinate lehnt der Server ab.
///
/// @param[in]  request            Der Angriff.
/// @param[out] buffer             Wie bei RAD_NetEncodeMoveRequest().
/// @param[in]  buffer_size        Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_length         Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_correlation_id Wie bei RAD_NetEncodeMoveRequest().
///
/// @return #RAD_NET_CODEC_OK, oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn
///         @p buffer zu klein ist.
///
RAD_NetCodecResult_t RAD_NetEncodeAttackRequest(const RAD_NetAttackRequest_t *request,
                                                 uint8_t *buffer,
                                                 size_t buffer_size,
                                                 size_t *out_length,
                                                 char out_correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1]);

///
/// @brief Packt ein Abgeben als NetUserRequest (protobuf/message.proto, Zweig
///        command_request mit NetEndTurnCommand) in @p buffer.
///
/// Wie RAD_NetEncodeDeployRequest() ein Deployment.
///
/// @param[in]  request            Das Abgeben.
/// @param[out] buffer             Wie bei RAD_NetEncodeMoveRequest().
/// @param[in]  buffer_size        Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_length         Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_correlation_id Wie bei RAD_NetEncodeMoveRequest().
///
/// @return #RAD_NET_CODEC_OK, oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn
///         @p buffer zu klein ist.
///
RAD_NetCodecResult_t RAD_NetEncodeEndTurnRequest(const RAD_NetEndTurnRequest_t *request,
                                                  uint8_t *buffer,
                                                  size_t buffer_size,
                                                  size_t *out_length,
                                                  char out_correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1]);

///
/// @brief Packt eine Discover-Anfrage als NetUserRequest (protobuf/message.proto,
///        Zweig discover_request) in @p buffer.
///
/// Gefragt wird nach dem Ausschnitt der Welt mit linker oberer Ecke (@p x, @p y),
/// Breite @p w und Hoehe @p h, in Feldern. Kein Kommando -- sie traegt weder
/// Sequenznummer noch Absender, wohl aber eine Correlation-Id.
///
/// @param[in]  x                  Linker Rand des Ausschnitts.
/// @param[in]  y                  Oberer Rand des Ausschnitts.
/// @param[in]  w                  Breite des Ausschnitts.
/// @param[in]  h                  Hoehe des Ausschnitts.
/// @param[out] buffer             Wie bei RAD_NetEncodeMoveRequest().
/// @param[in]  buffer_size        Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_length         Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_correlation_id Wie bei RAD_NetEncodeMoveRequest().
///
/// @return #RAD_NET_CODEC_OK, oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn
///         @p buffer zu klein ist.
///
RAD_NetCodecResult_t RAD_NetEncodeDiscover(uint32_t x,
                                            uint32_t y,
                                            uint32_t w,
                                            uint32_t h,
                                            uint8_t *buffer,
                                            size_t buffer_size,
                                            size_t *out_length,
                                            char out_correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1]);

///
/// @brief Packt die Anfrage nach den Reserven als NetUserRequest (Zweig
///        discover_reserve_request, protobuf/discover.proto) in @p buffer.
///
/// Sie traegt ausser der Correlation-Id nichts. Der Server antwortet mit einem
/// NetReserveUnitEvent je Einheit (RAD_NetEventManagerPublishReserveUnit()).
///
/// @param[out] buffer             Wie bei RAD_NetEncodeMoveRequest().
/// @param[in]  buffer_size        Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_length         Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_correlation_id Wie bei RAD_NetEncodeMoveRequest().
///
/// @return #RAD_NET_CODEC_OK, oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn
///         @p buffer zu klein ist.
///
RAD_NetCodecResult_t RAD_NetEncodeDiscoverReserve(uint8_t *buffer,
                                                   size_t buffer_size,
                                                   size_t *out_length,
                                                   char out_correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1]);

///
/// @brief Packt die Anfrage nach allen Einheiten der Spieler als NetUserRequest
///        (Zweig discover_units_request, protobuf/discover.proto) in @p buffer.
///
/// Wie RAD_NetEncodeDiscoverReserve() die nach den Reserven. Der Server antwortet
/// mit einem NetUnitEvent je Einheit (RAD_NetEventManagerPublishUnit()).
///
/// @param[out] buffer             Wie bei RAD_NetEncodeMoveRequest().
/// @param[in]  buffer_size        Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_length         Wie bei RAD_NetEncodeMoveRequest().
/// @param[out] out_correlation_id Wie bei RAD_NetEncodeMoveRequest().
///
/// @return #RAD_NET_CODEC_OK, oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn
///         @p buffer zu klein ist.
///
RAD_NetCodecResult_t RAD_NetEncodeDiscoverUnits(uint8_t *buffer,
                                                 size_t buffer_size,
                                                 size_t *out_length,
                                                 char out_correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1]);

///
/// Legt eine eingehende Nachricht vom Server ungelesen in "inbox"
/// (io/net_inbox.h), als Kopie der "length" Bytes ab "data". main.c ruft das aus
/// RAD_OnMessageReceived, sobald die Bytes eintreffen; gelesen und
/// veroeffentlicht werden sie erst mit RAD_NetDispatchServerMessage.
///
/// Liefert RAD_NET_CODEC_ERROR_OUT_OF_MEMORY, wenn fuer die Kopie kein Speicher
/// da ist.
///
RAD_NetCodecResult_t RAD_NetEnqueueServerMessage(RAD_IoNetInbox_t *inbox,
                                                  const uint8_t *data,
                                                  size_t length);

///
/// @brief Nimmt die aelteste Nachricht aus @p inbox, liest sie als NetServerMessage
///        (protobuf/message.proto) und veroeffentlicht sie ueber @p events
///        (io/net_event_manager.h).
///
/// Das ist der einzige Weg, eine eingehende Nachricht vom Server zu lesen; main.c
/// ruft ihn je Frame, solange die Darstellung bereit ist (RAD_ViewIsBusy).
///
/// @par Die Nachricht ist danach aus der Inbox, auch bei einem Fehler.
/// Sonst stuende eine kaputte Nachricht fuer immer vorne.
///
/// @par Die Correlation-Id des Servers gilt fuer das Verteilen.
/// Ist die Nachricht gelesen, setzt die Funktion NetServerMessage.correlation_id ins
/// Log (RAD_LogSetCorrelationId()) und nimmt sie am Ende wieder weg. Alles, was die
/// Handler, das Model und die View-Callbacks dabei schreiben, traegt die Id der
/// Anfrage, aus der die Nachricht stammt -- bei einem Ereignis also auch die eines
/// anderen Spielers. Schickt der Server keine, gilt keine. Das setzt der Codec
/// selbst und nicht wie beim Senden io/net_request/: nur hier ist die Nachricht
/// entpackt.
///
/// @warning Ein Handler darf waehrend des Verteilens keine Anfrage schicken: deren
///          RAD_LogClearCorrelationId() naehme die Id des Servers weg.
///
/// Je nach Zweig ruft sie genau eine der RAD_NetEventManagerPublish...-Funktionen
/// auf @p events auf:
///
/// @code{.unparsed}
///   command_response (nur move, siehe oben)        -> RAD_NetEventManagerPublishCommandResponse
///   command_response mit deploy                    -> RAD_NetEventManagerPublishDeployResponse
///   command_response mit end_turn                  -> RAD_NetEventManagerPublishEndTurnResponse
///   event.game.created                             -> RAD_NetEventManagerPublishGameCreated
///   event.game.finished                            -> RAD_NetEventManagerPublishGameFinished
///   event.game.round                               -> RAD_NetEventManagerPublishRound
///   event.game.current_player                      -> RAD_NetEventManagerPublishCurrentPlayer
///   event.game.players                             -> RAD_NetEventManagerPublishPlayers
///   event.game.world_size                          -> RAD_NetEventManagerPublishWorldSize
///   event.game.deploy_zone                         -> RAD_NetEventManagerPublishDeployZone
///   event.game.reserve_unit                        -> RAD_NetEventManagerPublishReserveUnit
///   event.game.unit_deployed                       -> RAD_NetEventManagerPublishUnitDeployed
///   event.game.unit                                -> RAD_NetEventManagerPublishUnit
///   event.tile.created                             -> RAD_NetEventManagerPublishTileCreated
///   event.tile.removed                             -> RAD_NetEventManagerPublishTileRemoved
///   event.tile.changed                             -> RAD_NetEventManagerPublishTileChanged
/// @endcode
///
/// Von NetCommandResponse kommt "success" mit (RAD_NetCommandResponse_t);
/// "description" geht verloren.
///
/// @param[in,out] events Der Verteiler, an dessen Abonnenten die Nachricht geht.
/// @param[in,out] inbox  Die Inbox; die aelteste Nachricht wird herausgenommen.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_INBOX_EMPTY auf einer leeren
///         Inbox. Bei einem Fehler wird nichts veroeffentlicht -- weder bei einem
///         unlesbaren Kommandozweig (#RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE,
///         #RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT) noch bei kaputten oder
///         strukturell unerwarteten Bytes (#RAD_NET_CODEC_ERROR_DECODE_FAILED,
///         #RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE).
///
RAD_NetCodecResult_t RAD_NetDispatchServerMessage(RAD_NetEventManager_t *events,
                                                   RAD_IoNetInbox_t *inbox);

#endif
