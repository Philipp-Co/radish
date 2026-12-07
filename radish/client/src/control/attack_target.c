#include <radish/control/attack_target.h>
#include <radish/control/line_of_sight.h>
#include <radish/control/turn.h>
#include <radish/control/visibility.h>
#include <stdlib.h>


static bool RAD_ControlWeaponMayFire(const RAD_ClientWeapon_t *weapon, bool prepared)
{
    return !weapon->requires_preparation || prepared;
}

static void RAD_ControlReadMemberRanges(const RAD_ClientMember_t *member, bool prepared, RAD_ControlAttackRanges_t *ranges)
{
    for(uint32_t w = 0; w < member->number_of_weapons && w < RAD_CLIENT_MEMBER_WEAPONS_MAX; w++)
    {
        const RAD_ClientWeapon_t *weapon = &member->weapons[w];
        if(RAD_ControlWeaponMayFire(weapon, prepared))
        {
            ranges->ranges[ranges->count++] = (RAD_ControlWeaponRange_t){
                .min_range = weapon->min_range,
                .max_range = weapon->max_range,
                .indirect = weapon->indirect_fire
            };
        }
    }
}

static bool RAD_ControlWeaponReaches(const RAD_ControlWeaponRange_t *range, int32_t distance, bool only_indirect)
{
    return (range->indirect || !only_indirect) && distance >= range->min_range && distance <= range->max_range;
}

static bool RAD_ControlAttackInRange(const RAD_ControlAttackRanges_t *ranges, int32_t distance, bool only_indirect)
{
    for(int32_t i = 0; i < ranges->count; i++)
    {
        if(RAD_ControlWeaponReaches(&ranges->ranges[i], distance, only_indirect))
        {
            return true;
        }
    }
    return false;
}

static bool RAD_ControlSamePosition(RAD_ClientPosition_t a, RAD_ClientPosition_t b)
{
    return a.x == b.x && a.y == b.y;
}

static bool RAD_ControlAttackHitsOwnUnit(const RAD_ClientTile_t *tile, RAD_ClientPlayerId_t own)
{
    return tile->unit != NULL && own != RAD_CLIENT_PLAYER_NONE && tile->unit->owner == own;
}

static const char* RAD_ControlAttackFieldRejection(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own,
                                                   RAD_ClientPosition_t from, RAD_ClientPosition_t target)
{
    if(RAD_ControlSamePosition(from, target))
    {
        return "Feld der Einheit";
    }

    const RAD_ClientTile_t *tile = RAD_ClientWorldTileAt(world, target.x, target.y);
    if(tile == NULL)
    {
        return "Feld unbekannt";
    }
    if(RAD_ControlAttackHitsOwnUnit(tile, own))
    {
        return "eigene Einheit";
    }
    return NULL;
}

static bool RAD_ControlAttackSeesOrFiresIndirect(const RAD_ClientWorld_t *world, const RAD_ControlAttackRanges_t *ranges,
                                                 RAD_ClientPosition_t from, RAD_ClientPosition_t target, int32_t distance)
{
    return RAD_ControlHasLineOfSight(world, from.x, from.y, target.x, target.y)
           || RAD_ControlAttackInRange(ranges, distance, true);
}

///
/// In der Reihenfolge von RAD_GameCheckAttack: erst die Reichweite, dann die
/// Sichtlinie der Einheit -- ohne sie nur indirekt --, zuletzt der Nebel.
///
static const char* RAD_ControlAttackFireRejection(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own,
                                                  const RAD_ControlAttackRanges_t *ranges,
                                                  RAD_ClientPosition_t from, RAD_ClientPosition_t target)
{
    const int32_t distance = abs(target.x - from.x) + abs(target.y - from.y);
    if(!RAD_ControlAttackInRange(ranges, distance, false))
    {
        return "keine Waffe reicht so weit";
    }
    if(!RAD_ControlAttackSeesOrFiresIndirect(world, ranges, from, target, distance))
    {
        return "nicht in Sicht";
    }
    if(!RAD_ControlTileVisible(world, own, target.x, target.y))
    {
        return "im Nebel";
    }
    return NULL;
}

static bool RAD_ControlUnitMayStillAttack(const RAD_ClientUnit_t *unit)
{
    return !unit->deployed && !unit->attacked;
}

bool RAD_ControlMayAttack(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own, const RAD_ClientUnit_t *unit)
{
    return unit != NULL && unit->owner == own && RAD_ControlIsOwnTurn(world, own) && RAD_ControlUnitMayStillAttack(unit);
}

void RAD_ControlReadAttackRanges(const RAD_ClientUnit_t *unit, RAD_ControlAttackRanges_t *ranges)
{
    ranges->count = 0;
    if(unit == NULL)
    {
        return;
    }

    for(uint32_t m = 0; m < unit->number_of_members && m < RAD_CLIENT_UNIT_MEMBERS_MAX; m++)
    {
        RAD_ControlReadMemberRanges(&unit->members[m], unit->prepared, ranges);
    }
}

int32_t RAD_ControlAttackMaxRange(const RAD_ControlAttackRanges_t *ranges)
{
    int32_t max_range = 0;
    for(int32_t i = 0; i < ranges->count; i++)
    {
        if(ranges->ranges[i].max_range > max_range)
        {
            max_range = ranges->ranges[i].max_range;
        }
    }
    return max_range;
}

const char* RAD_ControlAttackRejection(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own,
                                       const RAD_ControlAttackRanges_t *ranges,
                                       RAD_ClientPosition_t from, RAD_ClientPosition_t target)
{
    const char *field = RAD_ControlAttackFieldRejection(world, own, from, target);
    if(field != NULL)
    {
        return field;
    }
    return RAD_ControlAttackFireRejection(world, own, ranges, from, target);
}

const char* RAD_ControlUnitAttackRejection(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own,
                                           const RAD_ControlAttackRanges_t *ranges,
                                           RAD_ClientPosition_t from, RAD_ClientPosition_t target)
{
    const RAD_ClientTile_t *tile = RAD_ClientWorldTileAt(world, target.x, target.y);
    if(tile != NULL && !RAD_ClientTileHasUnit(tile))
    {
        return "keine Einheit";
    }
    return RAD_ControlAttackRejection(world, own, ranges, from, target);
}
