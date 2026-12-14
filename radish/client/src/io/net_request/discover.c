#include "common.h"

#include <radish/io/net_codec.h>
#include <radish/io/net_request.h>
#include <radish/io/net_transport.h>

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_DISCOVER_LOG_NAME "io/net_request/discover"

void RAD_IoNetRequestDiscover(RAD_IoNetSession_t *session, uint32_t x, uint32_t y, uint32_t w, uint32_t h)
{
    uint8_t message[RAD_IO_NET_REQUEST_MESSAGE_MAX];

    size_t payload_length = 0;
    char correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1];
    const RAD_NetCodecResult_t result = RAD_NetEncodeDiscover(
        x, y, w, h, message, sizeof(message), &payload_length, correlation_id);

    if(result != RAD_NET_CODEC_OK)
    {
        RAD_LogWarning(RAD_DISCOVER_LOG_NAME, "Discover nicht verschickt: %s", RAD_NetCodecResultText(result));
        return;
    }

    RAD_LogSetCorrelationId(correlation_id);
    RAD_IoNetTransmit(message, payload_length);

    session->last_discover_request = (RAD_IoNetDiscoverRequest_t){ .sent = true, .x = x, .y = y, .w = w, .h = h };

    RAD_LogDebug(RAD_DISCOVER_LOG_NAME, "-> Discover: Ausschnitt x=%u y=%u w=%u h=%u", (unsigned)x, (unsigned)y, (unsigned)w, (unsigned)h);
    RAD_LogClearCorrelationId();
}
