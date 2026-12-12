#ifndef __RAD_SERVER_INTERFACE_CODEC_INTERNAL_H__
#define __RAD_SERVER_INTERFACE_CODEC_INTERNAL_H__

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <radish/server/interface/codec.h>

// Generierter Code aus protobuf/*.proto (Ziel radish_protobuf).
#include "message.pb-c.h"

///
/// @file codec_internal.h
/// @brief Was request.c, response.c und event.c gemeinsam brauchen.
///
/// @par Privat, mit protobuf-c.
/// Der Header liegt neben den Quellen und nicht unter src/include/: er zeigt die
/// generierten NetXxx-Typen, die nach aussen verborgen bleiben (codec.h). Nur die
/// .c-Dateien unter src/interface/ binden ihn ein.
///

///
/// @brief Prueft die Anzahl der Felder eines Pfades.
///
/// Ein Feld ist der Standort und kein Zug; mehr als RAD_PATH_MAX_STEPS passen nicht
/// in RAD_Path_t. Dieselbe Grenze gilt beim Client (net_codec.c dort).
///
/// @param[in] number_of_steps Die Anzahl, wie sie in der Nachricht oder im Pfad steht.
///
/// @return true, wenn sie in [2, RAD_PATH_MAX_STEPS] liegt.
///
bool RAD_NetStepCountValid(int64_t number_of_steps);

///
/// @brief Packt eine NetServerMessage in einen Puffer.
///
/// Die Groesse wird vorher ueber net_server_message__get_packed_size bestimmt: was
/// nicht passt, wird gar nicht erst geschrieben.
///
/// @param[in]  server_message Die Nachricht, fertig gefuellt; nur gelesen.
/// @param[out] out_message    Nimmt die Bytes auf; bei einem Fehler unberuehrt.
/// @param[in]  capacity       Der Platz in @p out_message.
/// @param[out] out_size       Die geschriebene Laenge; bei einem Fehler unberuehrt.
///
/// @return #RAD_NET_CODEC_OK, oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn
///         @p capacity nicht reicht.
///
RAD_NetCodecResult_t RAD_NetPackServerMessage(const NetServerMessage *server_message,
                                              uint8_t *out_message,
                                              uint16_t capacity,
                                              uint16_t *out_size);

#endif
