#include <radish/control/movement_reach.h>
#include <radish/control/terrain.h>
#include <stdlib.h>

#define RAD_CONTROL_REACH_UNREACHED INT32_MAX

///
/// Was eine Suche unveraendert von Schicht zu Schicht mitnimmt.
///
typedef struct
{
    const RAD_ClientWorld_t *world;
    const RAD_NetPath_t *path;
    int32_t budget;
} RAD_ControlReachRules_t;

static const int32_t RAD_CONTROL_REACH_NEIGHBOURS[4][2] = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } };


static void RAD_ControlReachReset(RAD_ControlMovementReach_t *reach, int32_t origin_x, int32_t origin_y)
{
    reach->origin_x = origin_x;
    reach->origin_y = origin_y;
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

static const char* RAD_ControlReachBlocked(const RAD_NetPath_t *path, const RAD_ClientTile_t *tile)
{
    if(RAD_ControlReachPathContains(path, tile->x, tile->y))
    {
        return "schon im Weg";
    }
    if(RAD_ClientTileHasUnit(tile))
    {
        return "besetzt";
    }
    if(RAD_ControlTerrainImpassable(tile))
    {
        return "unbegehbar";
    }
    return NULL;
}

static bool RAD_ControlReachIsNextToEnd(const RAD_NetPath_t *path, const RAD_ClientTile_t *tile)
{
    const RAD_NetPosition_t end = path->steps_to[path->number_of_steps - 1];
    return abs(tile->x - end.x) + abs(tile->y - end.y) == 1;
}

static const char* RAD_ControlReachOverLimit(const RAD_NetPath_t *path, int32_t budget, const RAD_ClientTile_t *tile)
{
    if(path->number_of_steps >= RAD_NET_PATH_MAX_STEPS)
    {
        return "Weg ist voll";
    }
    if(RAD_ControlTerrainMovementCost(tile) > budget)
    {
        return "Reichweite reicht nicht";
    }
    return NULL;
}

static bool RAD_ControlReachMayEnter(const RAD_ControlReachRules_t *rules, const RAD_ClientTile_t *tile)
{
    return tile != NULL && RAD_ControlReachBlocked(rules->path, tile) == NULL;
}

static void RAD_ControlReachLower(int32_t *cost, int32_t candidate, int32_t budget)
{
    if(candidate <= budget && candidate < *cost)
    {
        *cost = candidate;
    }
}

static void RAD_ControlReachOffer(const RAD_ControlReachRules_t *rules, RAD_ControlMovementReach_t *reach,
                                  int32_t x, int32_t y, int32_t cost_so_far)
{
    int32_t i = 0, j = 0;
    const RAD_ClientTile_t *tile = RAD_ClientWorldTileAt(rules->world, x, y);
    if(!RAD_ControlReachIndex(reach, x, y, &i, &j) || !RAD_ControlReachMayEnter(rules, tile))
    {
        return;
    }

    RAD_ControlReachLower(&reach->cost[j][i], cost_so_far + RAD_ControlTerrainMovementCost(tile), rules->budget);
}

static void RAD_ControlReachRelax(const RAD_ControlReachRules_t *rules, const RAD_ControlMovementReach_t *before,
                                  RAD_ControlMovementReach_t *reach, int32_t i, int32_t j)
{
    if(before->cost[j][i] == RAD_CONTROL_REACH_UNREACHED)
    {
        return;
    }

    const int32_t x = before->origin_x + i - RAD_CONTROL_MOVEMENT_REACH_RADIUS;
    const int32_t y = before->origin_y + j - RAD_CONTROL_MOVEMENT_REACH_RADIUS;
    for(int32_t n = 0; n < 4; n++)
    {
        RAD_ControlReachOffer(rules, reach, x + RAD_CONTROL_REACH_NEIGHBOURS[n][0], y + RAD_CONTROL_REACH_NEIGHBOURS[n][1],
                              before->cost[j][i]);
    }
}

///
/// Ein Schritt weiter. Gelesen wird der Stand davor, damit jedes Feld je Schicht
/// nur einen Schritt weiter kommt: nach k Schichten steht in "cost", was ein Feld
/// mit hoechstens k Schritten mindestens kostet.
///
static void RAD_ControlReachLayer(const RAD_ControlReachRules_t *rules, RAD_ControlMovementReach_t *reach)
{
    const RAD_ControlMovementReach_t before = *reach;
    for(int32_t j = 0; j < RAD_CONTROL_MOVEMENT_REACH_SIDE; j++)
    {
        for(int32_t i = 0; i < RAD_CONTROL_MOVEMENT_REACH_SIDE; i++)
        {
            RAD_ControlReachRelax(rules, &before, reach, i, j);
        }
    }
}

const char* RAD_ControlMovementStepRejection(const RAD_NetPath_t *path, int32_t budget, const RAD_ClientTile_t *tile)
{
    const char *blocked = RAD_ControlReachBlocked(path, tile);
    if(blocked != NULL)
    {
        return blocked;
    }
    if(!RAD_ControlReachIsNextToEnd(path, tile))
    {
        return "kein Nachbar des letzten Feldes";
    }
    return RAD_ControlReachOverLimit(path, budget, tile);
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

    const RAD_ControlReachRules_t rules = { .world = world, .path = path, .budget = budget };
    for(int32_t steps = path->number_of_steps; steps < RAD_NET_PATH_MAX_STEPS; steps++)
    {
        RAD_ControlReachLayer(&rules, reach);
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
