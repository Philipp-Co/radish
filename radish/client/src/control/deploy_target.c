#include <radish/control/deploy_target.h>
#include <radish/control/terrain.h>
#include <radish/control/turn.h>
#include <stddef.h>


static bool RAD_ControlDeployInZone(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own, int32_t x, int32_t y)
{
    return world != NULL && RAD_ClientWorldInDeployZone(world, own, x, y);
}

static const char* RAD_ControlDeployTileRejection(const RAD_ClientTile_t *tile)
{
    if(tile->type == RAD_CLIENT_TILE_TYPE_VOID)
    {
        return "kein Gelaende";
    }
    if(RAD_ControlTerrainImpassable(tile))
    {
        return "unbegehbar";
    }
    if(RAD_ClientTileHasUnit(tile))
    {
        return "besetzt";
    }
    return NULL;
}

static bool RAD_ControlHasReserveUnits(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own)
{
    const RAD_ClientReserve_t *reserve = RAD_ClientWorldReserve(world, own);
    return reserve != NULL && RAD_ClientReserveNumberOfUnits(reserve) > 0;
}

bool RAD_ControlMayDeploy(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own)
{
    return RAD_ControlIsOwnTurn(world, own) && RAD_ControlHasReserveUnits(world, own);
}

bool RAD_ControlDeployZoneCenter(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own, float *grid_x, float *grid_y)
{
    const RAD_ClientDeployZone_t *zone = RAD_ClientWorldDeployZone(world, own);
    if(zone == NULL)
    {
        return false;
    }

    // Die Zone reicht von der linken Ecke ihres ersten Feldes bis zur rechten
    // ihres letzten: von min bis max + 1.
    *grid_x = (float)(zone->min_x + zone->max_x + 1) / 2.0f;
    *grid_y = (float)(zone->min_y + zone->max_y + 1) / 2.0f;
    return true;
}

const char* RAD_ControlDeployRejection(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own, int32_t x, int32_t y)
{
    if(!RAD_ControlDeployInZone(world, own, x, y))
    {
        return "ausserhalb der Aufstellzone";
    }

    const RAD_ClientTile_t *tile = RAD_ClientWorldTileAt(world, x, y);
    if(tile == NULL)
    {
        return "Feld unbekannt";
    }
    return RAD_ControlDeployTileRejection(tile);
}
