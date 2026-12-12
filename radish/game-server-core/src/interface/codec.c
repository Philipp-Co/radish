#include <radish/server/interface/codec.h>
#include <radish/game/model/path/path.h>

#include "codec_internal.h"

const char* RAD_NetCodecResultText(RAD_NetCodecResult_t result)
{
    switch(result)
    {
        case RAD_NET_CODEC_OK:                             return "in Ordnung";
        case RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE:  return "Kommandoart nicht in command.proto abgebildet";
        case RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT:        return "unmoegliche Anzahl von Schritten";
        case RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL:          return "Puffer zu klein fuer die gepackte Nachricht";
        case RAD_NET_CODEC_ERROR_DECODE_FAILED:             return "Bytes liessen sich nicht als NetUserRequest lesen";
        case RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE:        return "NetUserRequest ist strukturell nicht das, was ihr Zweig behauptet";
        case RAD_NET_CODEC_ERROR_NO_SENDER:                 return "Nachricht ohne Absender";
        case RAD_NET_CODEC_ERROR_OUT_OF_RANGE:              return "Wert passt nicht auf die Strecke";
        default:                                            return "unbekanntes Ergebnis";
    }
}

bool RAD_NetStepCountValid(int64_t number_of_steps)
{
    return (number_of_steps >= 2) && (number_of_steps <= RAD_PATH_MAX_STEPS);
}

RAD_NetCodecResult_t RAD_NetPackServerMessage(const NetServerMessage *server_message,
                                              uint8_t *out_message,
                                              uint16_t capacity,
                                              uint16_t *out_size)
{
    const size_t packed_size = net_server_message__get_packed_size(server_message);
    if(packed_size > capacity)
    {
        return RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL;
    }

    *out_size = (uint16_t)net_server_message__pack(server_message, out_message);
    return RAD_NET_CODEC_OK;
}
