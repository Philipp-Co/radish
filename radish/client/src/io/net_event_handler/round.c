#include "common.h"

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_ROUND_LOG_NAME "io/net_event_handler/round"

void RAD_IoNetOnRound(void *user_argument, uint32_t round, uint32_t rounds)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    // Mehr als in einen int32 passt, hat kein Spiel.
    RAD_ClientWorldSetRound(context->world,
                            (round > (uint32_t)INT32_MAX) ? INT32_MAX : (int32_t)round,
                            (rounds > (uint32_t)INT32_MAX) ? INT32_MAX : (int32_t)rounds);

    // Ohne den Discover-Vorspann, wie beim Zug: das Ereignis kommt auch nach jedem
    // Abgeben, ohne dass jemand gefragt hat.
    RAD_LogInfo(RAD_ROUND_LOG_NAME, "<- Runde %u/%u", (unsigned)round, (unsigned)rounds);
}
