#include "common.h"

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_TILES_LOG_NAME "io/net_event_handler/tiles"

void RAD_IoNetOnTiles(void *user_argument, const RAD_NetTile_t *tiles, size_t number_of_tiles)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    if(number_of_tiles == 0)
    {
        char answer[RAD_IO_NET_DISCOVER_ANSWER_TEXT_SIZE];
        RAD_LogDebug(RAD_TILES_LOG_NAME, "%s: keine Felder", RAD_IoNetDiscoverAnswerText(context, answer));
        return;
    }

    for(size_t i = 0; i < number_of_tiles; ++i)
    {
        char answer[RAD_IO_NET_DISCOVER_ANSWER_TEXT_SIZE];
        char tile[RAD_IO_NET_TILE_TEXT_SIZE];
        RAD_LogDebug(RAD_TILES_LOG_NAME, "%s: %s",
                     RAD_IoNetDiscoverAnswerText(context, answer), RAD_IoNetTileText(&tiles[i], tile));
        RAD_IoNetApplyTile(context, &tiles[i]);
    }
}
