#include <radish/view/unit_status_view.h>
#include <radish/control/attack_target.h>
#include <radish/control/movement_reach.h>
#include <radish/view/rendering/icon.h>
#include <radish/view/rendering/iso_definitions.h>
#include <stdlib.h>

///
/// Die drei Symbole, in der Reihenfolge der Reihe.
///
#define RAD_UNIT_STATUS_VIEW_SYMBOLS 3

///
/// Radius eines Symbols und Abstand ihrer Mittelpunkte, in Pixeln; wie weit die
/// Reihe unter der Mitte der Raute liegt -- auf ihrer vorderen Haelfte.
///
#define RAD_UNIT_STATUS_VIEW_RADIUS 16
#define RAD_UNIT_STATUS_VIEW_SPACING (2 * RAD_UNIT_STATUS_VIEW_RADIUS + 4)
#define RAD_UNIT_STATUS_VIEW_OFFSET_Y (RAD_ISO_TILE_HEIGHT / 4)

static const RAD_Icon_t RAD_UNIT_STATUS_VIEW_ICONS[RAD_UNIT_STATUS_VIEW_SYMBOLS] = {
    RAD_ICON_MOVE,
    RAD_ICON_ATTACK,
    RAD_ICON_PREPARED
};

///
/// Die Struktur steht hier und nicht im Header, wie bei view/view.c.
///
struct RAD_UnitStatusView
{
    /// Gehoeren dem Aufrufer.
    RAD_IsoMap_t *map;
    const RAD_ClientWorld_t *world;
    const RAD_IoNetSession_t *session;
};


///
/// Die Einheit der Figur "entity", wenn sie dem Spieler dieses Clients gehoert;
/// sonst NULL -- auch fuer ein Wrack, dessen Einheit die Welt schon vergessen hat.
///
static const RAD_ClientUnit_t* RAD_UnitStatusViewOwnUnit(const RAD_UnitStatusView_t *unit_status_view,
                                                         const RAD_IsoEntity_t *entity)
{
    const RAD_ClientPlayerId_t own = (RAD_ClientPlayerId_t)unit_status_view->session->own_player_id;
    const RAD_ClientUnit_t *unit = RAD_ClientUnitRepositoryFindConst(RAD_ClientWorldUnits(unit_status_view->world),
                                                                     (RAD_ClientUnitId_t)entity->id);
    return (unit != NULL && unit->owner == own) ? unit : NULL;
}

static void RAD_UnitStatusViewDrawRow(const RAD_UnitStatusView_t *unit_status_view, SDL_Renderer *renderer,
                                      const RAD_ClientUnit_t *unit, int32_t center_x, int32_t center_y)
{
    const RAD_ClientPlayerId_t own = unit->owner;
    const bool lit[RAD_UNIT_STATUS_VIEW_SYMBOLS] = {
        RAD_ControlMayMove(unit_status_view->world, own, unit),
        RAD_ControlMayAttack(unit_status_view->world, own, unit),
        unit->prepared
    };

    for(int32_t i = 0; i < RAD_UNIT_STATUS_VIEW_SYMBOLS; i++)
    {
        RAD_RenderIconDisc(renderer, RAD_UNIT_STATUS_VIEW_ICONS[i],
                           (float)(center_x + (i - 1) * RAD_UNIT_STATUS_VIEW_SPACING),
                           (float)(center_y + RAD_UNIT_STATUS_VIEW_OFFSET_Y), RAD_UNIT_STATUS_VIEW_RADIUS,
                           lit[i] ? RAD_ICON_DISC_NORMAL : RAD_ICON_DISC_DIMMED);
    }
}

RAD_UnitStatusView_t* RAD_CreateUnitStatusView(RAD_IsoMap_t *map, const RAD_ClientWorld_t *world,
                                               const RAD_IoNetSession_t *session)
{
    RAD_UnitStatusView_t *unit_status_view = malloc(sizeof(struct RAD_UnitStatusView));
    if(unit_status_view == NULL)
    {
        return NULL;
    }

    *unit_status_view = (struct RAD_UnitStatusView){
        .map = map,
        .world = world,
        .session = session
    };
    return unit_status_view;
}

void RAD_DestroyUnitStatusView(RAD_UnitStatusView_t **unit_status_view)
{
    free(*unit_status_view);
    *unit_status_view = NULL;
}

void RAD_UpdateUnitStatusView(RAD_UnitStatusView_t *unit_status_view, SDL_Renderer *renderer)
{
    for(int32_t i = 0; i < RAD_IsoMapEntityCount(unit_status_view->map); i++)
    {
        const RAD_IsoEntity_t *entity = RAD_IsoMapEntityAtIndex(unit_status_view->map, i);
        const RAD_ClientUnit_t *unit = RAD_UnitStatusViewOwnUnit(unit_status_view, entity);
        if(unit == NULL)
        {
            continue;
        }

        int32_t center_x = 0, center_y = 0;
        RAD_IsoMapEntityScreenCenter(unit_status_view->map, entity, &center_x, &center_y);
        RAD_UnitStatusViewDrawRow(unit_status_view, renderer, unit, center_x, center_y);
    }
}
