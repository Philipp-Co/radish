#include "common.h"

#include <radish/io/net_codec.h>
#include <radish/io/net_request.h>
#include <radish/io/net_transport.h>

#include <emscripten/emscripten.h>
#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_ATTACK_LOG_NAME "io/net_request/attack"

bool RAD_IoNetRequestAttack(RAD_IoNetSession_t *session, const RAD_NetAttackRequest_t *request)
{
    uint8_t message[RAD_IO_NET_REQUEST_MESSAGE_MAX];

    size_t payload_length = 0;
    char correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1];
    const RAD_NetCodecResult_t result = RAD_NetEncodeAttackRequest(
        request, message, sizeof(message), &payload_length, correlation_id);

    if(result != RAD_NET_CODEC_OK)
    {
        RAD_LogWarning(RAD_ATTACK_LOG_NAME, "Kommando nicht verschickt: %s", RAD_NetCodecResultText(result));
        return false;
    }

    RAD_LogSetCorrelationId(correlation_id);
    RAD_IoNetTransmit(message, payload_length);

    session->last_send_time_ms = emscripten_get_now();
    session->awaiting_sequence = request->sequence;

    RAD_LogInfo(RAD_ATTACK_LOG_NAME, "-> #%llu attack %d auf (%d, %d)",
                (unsigned long long)request->sequence, (int)request->entity,
                (int)request->target.x, (int)request->target.y);
    RAD_LogClearCorrelationId();
    return true;
}
