#include "common.h"

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_TILE_CREATED_LOG_NAME "io/net_event_handler/tile_created"

void RAD_IoNetOnTileCreated(void *user_argument, const RAD_NetTile_t *tile)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    char text[RAD_IO_NET_TILE_TEXT_SIZE];
    RAD_LogDebug(RAD_TILE_CREATED_LOG_NAME, "<- Tile erstellt: %s", RAD_IoNetTileText(tile, text));
    RAD_IoNetApplyTile(context, tile);
}
