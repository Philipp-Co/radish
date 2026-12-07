#include <radish/control/home_edge.h>
#include <stddef.h>


bool RAD_ControlHomeEdge(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t player, int32_t *grid_x)
{
    const RAD_ClientDeployZone_t *zone = RAD_ClientWorldDeployZone(world, player);
    if(zone == NULL)
    {
        return false;
    }
    if(zone->min_x == 0)
    {
        *grid_x = 0;
        return true;
    }
    if(zone->max_x == (int32_t)world->width - 1)
    {
        *grid_x = (int32_t)world->width;
        return true;
    }
    return false;
}
