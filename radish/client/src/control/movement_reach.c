#include <radish/control/movement_reach.h>
#include <radish/control/terrain.h>
#include <radish/control/turn.h>
#include <string.h>

#define RAD_CONTROL_REACH_UNREACHED INT32_MAX

///
/// Eintraege in "via" ausser den Nachbarn 0 bis 3: in diesem Schritt nicht
/// guenstiger geworden, bzw. noch gar nicht erreicht.
///
#define RAD_CONTROL_REACH_VIA_KEPT 4
#define RAD_CONTROL_REACH_VIA_NONE 5

///
/// Was eine Suche von Schicht zu Schicht mitnimmt: die Regeln, das Ergebnis und
/// welcher Schritt gerade dran ist.
///
typedef struct
{
    const RAD_ClientWorld_t *world;
    const RAD_NetPath_t *path;
    int32_t budget;
    RAD_ControlMovementReach_t *reach;
    int32_t layer;
} RAD_ControlReachSearch_t;

static const int32_t RAD_CONTROL_REACH_NEIGHBOURS[4][2] = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } };


static void RAD_ControlReachReset(RAD_ControlMovementReach_t *reach, int32_t origin_x, int32_t origin_y)
{
    reach->origin_x = origin_x;
    reach->origin_y = origin_y;
    reach->layers = 0;
    for(int32_t j = 0; j < RAD_CONTROL_MOVEMENT_REACH_SIDE; j++)
    {
        for(int32_t i = 0; i < RAD_CONTROL_MOVEMENT_REACH_SIDE; i++)
        {
            reach->cost[j][i] = RAD_CONTROL_REACH_UNREACHED;
        }
    }
}

static bool RAD_ControlReachIndex(const RAD_ControlMovementReach_t *reach, int32_t x, int32_t y, int32_t *i, int32_t *j)
{
    *i = x - reach->origin_x + RAD_CONTROL_MOVEMENT_REACH_RADIUS;
    *j = y - reach->origin_y + RAD_CONTROL_MOVEMENT_REACH_RADIUS;
    return *i >= 0 && *j >= 0 && *i < RAD_CONTROL_MOVEMENT_REACH_SIDE && *j < RAD_CONTROL_MOVEMENT_REACH_SIDE;
}

static bool RAD_ControlReachPathContains(const RAD_NetPath_t *path, int32_t x, int32_t y)
{
    for(int8_t step = 0; step < path->number_of_steps; step++)
    {
        if(path->steps_to[step].x == x && path->steps_to[step].y == y)
        {
            return true;
        }
    }
    return false;
}

static bool RAD_ControlReachMayEnter(const RAD_NetPath_t *path, const RAD_ClientTile_t *tile)
{
    return tile != NULL && !RAD_ControlReachPathContains(path, tile->x, tile->y) && !RAD_ClientTileHasUnit(tile)
           && !RAD_ControlTerrainImpassable(tile);
}

static bool RAD_ControlReachLower(int32_t *cost, int32_t candidate, int32_t budget)
{
    const bool lower = candidate <= budget && candidate < *cost;
    if(lower)
    {
        *cost = candidate;
    }
    return lower;
}

static void RAD_ControlReachOffer(const RAD_ControlReachSearch_t *search, int32_t x, int32_t y, int32_t cost_so_far,
                                  uint8_t from)
{
    int32_t i = 0, j = 0;
    const RAD_ClientTile_t *tile = RAD_ClientWorldTileAt(search->world, x, y);
    if(!RAD_ControlReachIndex(search->reach, x, y, &i, &j) || !RAD_ControlReachMayEnter(search->path, tile))
    {
        return;
    }

    if(RAD_ControlReachLower(&search->reach->cost[j][i], cost_so_far + RAD_ControlTerrainMovementCost(tile), search->budget))
    {
        search->reach->via[search->layer][j][i] = from;
    }
}

static void RAD_ControlReachRelax(const RAD_ControlReachSearch_t *search,
                                  const int32_t before[RAD_CONTROL_MOVEMENT_REACH_SIDE][RAD_CONTROL_MOVEMENT_REACH_SIDE],
                                  int32_t i, int32_t j)
{
    if(before[j][i] == RAD_CONTROL_REACH_UNREACHED)
    {
        return;
    }

    const int32_t x = search->reach->origin_x + i - RAD_CONTROL_MOVEMENT_REACH_RADIUS;
    const int32_t y = search->reach->origin_y + j - RAD_CONTROL_MOVEMENT_REACH_RADIUS;
    for(uint8_t n = 0; n < 4; n++)
    {
        RAD_ControlReachOffer(search, x + RAD_CONTROL_REACH_NEIGHBOURS[n][0], y + RAD_CONTROL_REACH_NEIGHBOURS[n][1],
                              before[j][i], n);
    }
}

static void RAD_ControlReachKeepLayer(const RAD_ControlReachSearch_t *search,
                                      const int32_t before[RAD_CONTROL_MOVEMENT_REACH_SIDE][RAD_CONTROL_MOVEMENT_REACH_SIDE])
{
    for(int32_t j = 0; j < RAD_CONTROL_MOVEMENT_REACH_SIDE; j++)
    {
        for(int32_t i = 0; i < RAD_CONTROL_MOVEMENT_REACH_SIDE; i++)
        {
            search->reach->via[search->layer][j][i] = (before[j][i] == RAD_CONTROL_REACH_UNREACHED)
                ? RAD_CONTROL_REACH_VIA_NONE
                : RAD_CONTROL_REACH_VIA_KEPT;
        }
    }
}

///
/// Ein Schritt weiter. Gelesen wird der Stand davor, damit jedes Feld je Schicht
/// nur einen Schritt weiter kommt: nach k Schichten steht in "cost", was ein Feld
/// mit hoechstens k Schritten mindestens kostet.
///
static void RAD_ControlReachLayer(const RAD_ControlReachSearch_t *search)
{
    int32_t before[RAD_CONTROL_MOVEMENT_REACH_SIDE][RAD_CONTROL_MOVEMENT_REACH_SIDE];
    memcpy(before, search->reach->cost, sizeof(before));
    RAD_ControlReachKeepLayer(search, before);
    for(int32_t j = 0; j < RAD_CONTROL_MOVEMENT_REACH_SIDE; j++)
    {
        for(int32_t i = 0; i < RAD_CONTROL_MOVEMENT_REACH_SIDE; i++)
        {
            RAD_ControlReachRelax(search, before, i, j);
        }
    }
}

///
/// Geht von (i, j) die Schichten rueckwaerts bis zum Ende des Weges und schreibt
/// die Felder dabei nach "route" -- vom Ziel her, ohne das Ende des Weges. Die
/// Anzahl kommt zurueck.
///
static int32_t RAD_ControlReachTrace(const RAD_ControlMovementReach_t *reach, int32_t i, int32_t j, RAD_NetPosition_t *route)
{
    int32_t count = 0;
    for(int32_t layer = reach->layers - 1; layer >= 0; layer--)
    {
        const uint8_t from = reach->via[layer][j][i];
        if(from == RAD_CONTROL_REACH_VIA_KEPT)
        {
            continue;
        }
        route[count++] = (RAD_NetPosition_t){
            .x = (int16_t)(reach->origin_x + i - RAD_CONTROL_MOVEMENT_REACH_RADIUS),
            .y = (int16_t)(reach->origin_y + j - RAD_CONTROL_MOVEMENT_REACH_RADIUS)
        };
        i -= RAD_CONTROL_REACH_NEIGHBOURS[from][0];
        j -= RAD_CONTROL_REACH_NEIGHBOURS[from][1];
    }
    return count;
}

static bool RAD_ControlUnitMayStillMove(const RAD_ClientUnit_t *unit)
{
    return !unit->deployed && !unit->moved;
}

bool RAD_ControlMayMove(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own, const RAD_ClientUnit_t *unit)
{
    return unit != NULL && unit->owner == own && RAD_ControlIsOwnTurn(world, own) && RAD_ControlUnitMayStillMove(unit);
}

void RAD_ControlMovementReach(const RAD_ClientWorld_t *world, const RAD_NetPath_t *path, int32_t budget,
                              RAD_ControlMovementReach_t *reach)
{
    if(path->number_of_steps <= 0)
    {
        RAD_ControlReachReset(reach, 0, 0);
        return;
    }

    const RAD_NetPosition_t end = path->steps_to[path->number_of_steps - 1];
    RAD_ControlReachReset(reach, end.x, end.y);
    reach->cost[RAD_CONTROL_MOVEMENT_REACH_RADIUS][RAD_CONTROL_MOVEMENT_REACH_RADIUS] = 0;

    reach->layers = RAD_NET_PATH_MAX_STEPS - path->number_of_steps;
    RAD_ControlReachSearch_t search = { .world = world, .path = path, .budget = budget, .reach = reach, .layer = 0 };
    for(; search.layer < reach->layers; search.layer++)
    {
        RAD_ControlReachLayer(&search);
    }
}

bool RAD_ControlMovementReachContains(const RAD_ControlMovementReach_t *reach, int32_t x, int32_t y)
{
    int32_t i = 0, j = 0;
    if(!RAD_ControlReachIndex(reach, x, y, &i, &j))
    {
        return false;
    }

    // Nur das Ende des Weges kostet 0.
    return reach->cost[j][i] != RAD_CONTROL_REACH_UNREACHED && reach->cost[j][i] > 0;
}

bool RAD_ControlMovementExtendTo(const RAD_ClientWorld_t *world, RAD_NetPath_t *path, int32_t budget,
                                 int32_t x, int32_t y, int32_t *cost)
{
    RAD_ControlMovementReach_t reach;
    RAD_ControlMovementReach(world, path, budget, &reach);
    if(!RAD_ControlMovementReachContains(&reach, x, y))
    {
        return false;
    }

    int32_t i = 0, j = 0;
    RAD_ControlReachIndex(&reach, x, y, &i, &j);
    RAD_NetPosition_t route[RAD_CONTROL_MOVEMENT_REACH_LAYERS];
    const int32_t steps = RAD_ControlReachTrace(&reach, i, j, route);
    for(int32_t step = steps - 1; step >= 0; step--)
    {
        path->steps_to[path->number_of_steps++] = route[step];
    }
    *cost = reach.cost[j][i];
    return true;
}
