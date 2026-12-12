#include "common.h"

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_TILE_CHANGED_LOG_NAME "io/net_event_handler/tile_changed"

void RAD_IoNetOnTileChanged(void *user_argument, const RAD_NetTile_t *tile)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    char text[RAD_IO_NET_TILE_TEXT_SIZE];
    RAD_LogDebug(RAD_TILE_CHANGED_LOG_NAME, "<- Tile geaendert: %s", RAD_IoNetTileText(tile, text));
    RAD_IoNetApplyTile(context, tile);
}
