#include "common.h"

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_WORLD_SIZE_LOG_NAME "io/net_event_handler/world_size"

void RAD_IoNetOnWorldSize(void *user_argument, uint32_t width, uint32_t height)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    RAD_ClientWorldSetSize(context->world, width, height);
    char answer[RAD_IO_NET_DISCOVER_ANSWER_TEXT_SIZE];
    RAD_LogDebug(RAD_WORLD_SIZE_LOG_NAME, "%s: Spielfeld = %u x %u Felder",
                 RAD_IoNetDiscoverAnswerText(context, answer), (unsigned)width, (unsigned)height);
}
