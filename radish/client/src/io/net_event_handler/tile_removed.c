#include <radish/io/net_event_handler.h>

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_TILE_REMOVED_LOG_NAME "io/net_event_handler/tile_removed"

void RAD_IoNetOnTileRemoved(void *user_argument, uint32_t x, uint32_t y)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    RAD_LogDebug(RAD_TILE_REMOVED_LOG_NAME, "<- Tile entfernt (%u, %u)", x, y);
    RAD_ClientWorldRemoveTile(context->world, x, y);
}
