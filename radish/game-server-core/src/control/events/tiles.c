#include <radish/server/control/events/tiles.h>
#include <radish/server/utils/logging/logging.h>

///
/// Die Feld-Ereignisse des Spiels, nur ins Log und auf DEBUG: beim Anlegen einer
/// Welt kommt eines je Feld, das waere auf INFO eine Zeile je Feld.
///

/// Unter diesem Namen meldet die Datei ins Log (Feld name).
#define RAD_TILES_LOG_NAME "control/events/tiles"

void RAD_OnTileAddedToGame(void *user_argument, const RAD_Tile_t *tile)
{
    (void)user_argument;
    RAD_LogDebug(RAD_TILES_LOG_NAME, "Feld (%d,%d) angelegt", (int)tile->x, (int)tile->y);
}

void RAD_OnTileRemovedFromGame(void *user_argument, const RAD_Tile_t *tile)
{
    (void)user_argument;
    RAD_LogDebug(RAD_TILES_LOG_NAME, "Feld (%d,%d) entfernt", (int)tile->x, (int)tile->y);
}

void RAD_OnTileStateChanged(void *user_argument, const RAD_Tile_t *tile)
{
    (void)user_argument;
    RAD_LogDebug(RAD_TILES_LOG_NAME, "Feld (%d,%d) geaendert", (int)tile->x, (int)tile->y);
}
