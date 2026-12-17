#include <radish/control/terrain.h>


int32_t RAD_ControlTerrainMovementCost(const RAD_ClientTile_t *tile)
{
    // Ein Feld, das die Reichweite erhoeht, ist nicht umsonst.
    const int32_t cost = 1 - tile->terrain.movement_modifier;
    return (cost > 1) ? cost : 1;
}

bool RAD_ControlTerrainImpassable(const RAD_ClientTile_t *tile)
{
    // Ohne Gelaende auch dann nicht, wenn der Server es nicht als unbegehbar
    // fuehrt -- er lehnt den Weg trotzdem ab (RAD_GameCheckMovePath).
    return tile->terrain.impassable || (tile->type == RAD_CLIENT_TILE_TYPE_VOID);
}
