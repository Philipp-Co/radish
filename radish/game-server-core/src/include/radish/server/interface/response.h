#ifndef __RAD_SERVER_INTERFACE_RESPONSE_H__
#define __RAD_SERVER_INTERFACE_RESPONSE_H__

#include <stdbool.h>
#include <stdint.h>
#include <radish/game/control/command/command.h>
#include <radish/server/interface/codec.h>

///
/// @file response.h
/// @brief Schreibt die Antwort auf ein Kommando als Nachricht an seinen Absender.
///
/// @par Erfolg und Text statt eines Werts.
/// NetCommandResponse (protobuf/command.proto) kennt kein "value"-Feld, sondern
/// einen Erfolg (bool) und einen Text. Was daraus wird, entscheidet dieses Modul
/// nicht -- es kennt RAD_ControlResult_t nicht (codec.h: "deutet ein Kommando auch
/// nicht"). main.c fuellt beides aus response->value und RAD_ControlResultText()
/// davon.
///

///
/// @brief Schreibt eine Antwort (NetServerMessage mit command_response).
///
/// Das Kommando geht zurueck, wie es ausgefuehrt werden sollte: move_unit,
/// deploy_unit, end_turn oder attack.
///
/// @param[in]  response    Die Antwort; response->command traegt das Kommando.
/// @param[in]  success     Ob das Kommando galt.
/// @param[in]  description Der Text dazu; nur gelesen. NULL: ein leerer Text.
/// @param[in]  correlation_id Die Correlation-Id der Anfrage
///                         (#RAD_Request_t::correlation_id), die mit der Antwort
///                         zurueckgeht; nur gelesen und nicht geprueft. NULL oder leer:
///                         die Antwort traegt keine.
/// @param[out] out_message Nimmt die Bytes auf; bei einem Fehler unberuehrt.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge; bei einem Fehler unberuehrt.
///
/// @return #RAD_NET_CODEC_OK; #RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE fuer eine
///         Kommandoart, die command.proto nicht kennt (remove_unit, create_tile,
///         remove_tile, use); #RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT fuer einen Zug
///         mit weniger als 2 oder mehr als RAD_PATH_MAX_STEPS Feldern;
///         #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn @p capacity nicht reicht --
///         erkannt, bevor geschrieben wird.
///
RAD_NetCodecResult_t RAD_SerializeCommandResponseToMessage(const RAD_CommandResponse_t *response,
                                                             bool success,
                                                             const char *description,
                                                             const char *correlation_id,
                                                             uint8_t *out_message,
                                                             uint16_t capacity,
                                                             uint16_t *out_size);

#endif
