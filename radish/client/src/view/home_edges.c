#include <radish/view/home_edges.h>
#include <radish/control/home_edge.h>
#include <radish/view/rendering/entity.h>
#include <radish/view/rendering/shapes.h>

///
/// Breite des Bandes in Pixeln. Es liegt nur auf dem schwarzen Grund neben der
/// Karte, also voll deckend -- nicht durchscheinend wie der Ring unter den Figuren.
///
#define RAD_HOME_EDGES_WIDTH 8.0f


static void RAD_HomeEdgesDraw(SDL_Renderer *renderer, const RAD_IsoMap_t *map, const RAD_ClientWorld_t *world, int32_t player_index)
{
    int32_t grid_x = 0;
    SDL_Color color;
    if(!RAD_ControlHomeEdge(world, world->players[player_index], &grid_x) || !RAD_IsoPlayerColor(player_index, &color))
    {
        return;
    }
    color.a = 255;

    // Das Band liegt rechts der Strecke (RAD_RenderFillBand): am Westrand von
    // oben nach unten gezogen ist das unten links, am Ostrand von unten nach oben
    // oben rechts -- beide Male ausserhalb der Karte.
    const float height = (float)world->height;
    const float from_y = (grid_x == 0) ? 0.0f : height;
    float x1 = 0.0f, y1 = 0.0f, x2 = 0.0f, y2 = 0.0f;
    RAD_IsoMapGridScreen(map, (float)grid_x, from_y, &x1, &y1);
    RAD_IsoMapGridScreen(map, (float)grid_x, height - from_y, &x2, &y2);
    RAD_RenderFillBand(renderer, x1, y1, x2, y2, RAD_HOME_EDGES_WIDTH, color);
}

void RAD_RenderHomeEdges(SDL_Renderer *renderer, const RAD_IsoMap_t *map, const RAD_ClientWorld_t *world)
{
    for(int32_t i = 0; i < world->number_of_players; i++)
    {
        RAD_HomeEdgesDraw(renderer, map, world, i);
    }
}
