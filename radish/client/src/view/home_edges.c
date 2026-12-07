#include <radish/view/home_edges.h>
#include <radish/control/home_edge.h>
#include <radish/view/rendering/entity.h>


void RAD_AddHomeEdge(RAD_IsoMap_t *map, const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t player)
{
    int32_t grid_x = 0;
    SDL_Color color;
    if(!RAD_ControlHomeEdge(world, player, &grid_x)
       || !RAD_IsoPlayerColor(RAD_ClientWorldPlayerIndex(world, player), &color))
    {
        return;
    }
    // Voll deckend, nicht durchscheinend wie der Ring unter den Figuren.
    color.a = 255;

    // Am Ostrand liegt die Kante an der Breite, ihre Felder eine Spalte davor.
    const int32_t column = (grid_x == 0) ? 0 : grid_x - 1;
    for(int32_t y = 0; y < (int32_t)world->height; ++y)
    {
        RAD_IsoMapAddEdge(map, column, y, color);
    }
}
