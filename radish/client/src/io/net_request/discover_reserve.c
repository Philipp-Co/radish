#include "common.h"

#include <radish/io/net_codec.h>
#include <radish/io/net_request.h>
#include <radish/io/net_transport.h>

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_DISCOVER_RESERVE_LOG_NAME "io/net_request/discover_reserve"

void RAD_IoNetRequestDiscoverReserve(void)
{
    uint8_t message[RAD_IO_NET_REQUEST_MESSAGE_MAX];

    size_t payload_length = 0;
    char correlation_id[RAD_LOG_CORRELATION_ID_LENGTH + 1];
    const RAD_NetCodecResult_t result = RAD_NetEncodeDiscoverReserve(message, sizeof(message), &payload_length, correlation_id);
    if(result != RAD_NET_CODEC_OK)
    {
        RAD_LogWarning(RAD_DISCOVER_RESERVE_LOG_NAME, "Reserve-Anfrage nicht verschickt: %s", RAD_NetCodecResultText(result));
        return;
    }

    RAD_LogSetCorrelationId(correlation_id);
    RAD_IoNetTransmit(message, payload_length);
    RAD_LogDebug(RAD_DISCOVER_RESERVE_LOG_NAME, "-> Reserve-Anfrage");
    RAD_LogClearCorrelationId();
}
