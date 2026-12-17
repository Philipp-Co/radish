#include <radish/view/deployment_view.h>
#include <radish/control/deploy_target.h>
#include <radish/control/deploy_unit.h>
#include <radish/view/rendering/icon.h>
#include <radish/view/rendering/shapes.h>
#include <radish/view/unit_deployment_view.h>
#include <stdlib.h>
#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_DEPLOYMENT_VIEW_LOG_NAME "view/deployment_view"

///
/// Abstand zwischen Knopf und Liste, in Pixeln.
///
#define RAD_DEPLOYMENT_VIEW_LIST_GAP 8

///
/// Farbe der Felder, auf die die gewaehlte Einheit darf: durchscheinend gruen.
///
#define RAD_DEPLOYMENT_VIEW_ZONE_COLOR ((SDL_Color){ 40, 200, 80, 70 })

///
/// Die Struktur steht hier und nicht im Header, wie bei view/view.c.
///
struct RAD_DeploymentView
{
    /// Der runde Knopf: sein Mittelpunkt und Radius, in Pixeln, und ob die Maus
    /// ueber ihm steht (RAD_DeploymentViewHandleMouseMotion).
    SDL_FPoint button_center;
    float button_radius;
    bool button_hovered;

    RAD_UnitDeploymentView_t *list;
    bool open;

    /// Gehoeren dem Aufrufer, nur gelesen -- die Session auch beschrieben, von
    /// RAD_ControlDeployUnit.
    const RAD_ClientWorld_t *world;
    RAD_IoNetSession_t *session;
    const RAD_IsoMap_t *map;
};


static RAD_ClientPlayerId_t RAD_DeploymentViewOwnPlayer(const RAD_DeploymentView_t *deployment_view)
{
    return (RAD_ClientPlayerId_t)deployment_view->session->own_player_id;
}

static bool RAD_DeploymentViewMayDeploy(const RAD_DeploymentView_t *deployment_view)
{
    return RAD_ControlMayDeploy(deployment_view->world, RAD_DeploymentViewOwnPlayer(deployment_view));
}

static const RAD_ClientUnit_t* RAD_DeploymentViewChosenUnit(const RAD_DeploymentView_t *deployment_view)
{
    return deployment_view->open ? RAD_UnitDeploymentViewSelectedUnit(deployment_view->list) : NULL;
}

static bool RAD_DeploymentViewIsLeftClick(const SDL_MouseButtonEvent *button)
{
    return button->type == SDL_MOUSEBUTTONUP && button->button == SDL_BUTTON_LEFT;
}

static bool RAD_DeploymentViewButtonContains(const RAD_DeploymentView_t *deployment_view, int32_t x, int32_t y)
{
    return RAD_CircleContains(deployment_view->button_center.x, deployment_view->button_center.y,
                              deployment_view->button_radius, x, y);
}

///
/// @brief Wie der Knopf aussieht: gold, solange die Liste offen ist, sonst
///        gedaempft, solange der Spieler nicht deployen darf, sonst oliv unter
///        der Maus.
///
static RAD_IconDiscStyle_t RAD_DeploymentViewButtonStyle(const RAD_DeploymentView_t *deployment_view, bool may_deploy)
{
    if(deployment_view->open)
    {
        return RAD_ICON_DISC_HIGHLIGHTED;
    }
    if(!may_deploy)
    {
        return RAD_ICON_DISC_DIMMED;
    }
    return deployment_view->button_hovered ? RAD_ICON_DISC_HOVERED : RAD_ICON_DISC_NORMAL;
}

///
/// Oeffnen liest die eigene Reserve neu.
///
static void RAD_DeploymentViewSetOpen(RAD_DeploymentView_t *deployment_view, bool open)
{
    if(open)
    {
        const RAD_ClientPlayerId_t own = RAD_DeploymentViewOwnPlayer(deployment_view);
        RAD_UnitDeploymentViewSetReserve(deployment_view->list, RAD_ClientWorldReserve(deployment_view->world, own),
                                         RAD_ClientWorldUnits(deployment_view->world));
    }
    RAD_UnitDeploymentViewSetVisible(deployment_view->list, open);
    deployment_view->open = open;
    RAD_LogDebug(RAD_DEPLOYMENT_VIEW_LOG_NAME, "%s", open ? "geoeffnet" : "geschlossen");
}

///
/// Offen schliesst ein Klick, geschlossen oeffnet er -- aber nur, wenn der
/// Spieler deployen darf.
///
static void RAD_DeploymentViewOnButtonClicked(RAD_DeploymentView_t *deployment_view)
{
    if(deployment_view->open || RAD_DeploymentViewMayDeploy(deployment_view))
    {
        RAD_DeploymentViewSetOpen(deployment_view, !deployment_view->open);
    }
}

static void RAD_DeploymentViewMarkZone(const RAD_DeploymentView_t *deployment_view, SDL_Renderer *renderer,
                                       const RAD_ClientDeployZone_t *zone)
{
    const RAD_ClientPlayerId_t own = RAD_DeploymentViewOwnPlayer(deployment_view);
    for(int32_t y = zone->min_y; y <= zone->max_y; y++)
    {
        for(int32_t x = zone->min_x; x <= zone->max_x; x++)
        {
            if(RAD_ControlDeployRejection(deployment_view->world, own, x, y) == NULL)
            {
                RAD_RenderMarkIsoTile(renderer, deployment_view->map, x, y, RAD_DEPLOYMENT_VIEW_ZONE_COLOR);
            }
        }
    }
}

RAD_DeploymentView_t* RAD_CreateDeploymentView(int32_t center_x, int32_t center_y, int32_t radius,
                                               int32_t list_width, int32_t list_height, const RAD_Font_t *font,
                                               const RAD_ClientWorld_t *world, RAD_IoNetSession_t *session,
                                               const RAD_IsoMap_t *map)
{
    RAD_DeploymentView_t *deployment_view = malloc(sizeof(struct RAD_DeploymentView));
    if(deployment_view == NULL)
    {
        return NULL;
    }

    *deployment_view = (struct RAD_DeploymentView){
        .button_center = { .x = (float)center_x, .y = (float)center_y },
        .button_radius = (float)radius,
        .button_hovered = false,
        .list = RAD_CreateUnitDeploymentView(center_x - radius, center_y - radius - RAD_DEPLOYMENT_VIEW_LIST_GAP - list_height,
                                             list_width, list_height, font),
        .open = false,
        .world = world,
        .session = session,
        .map = map
    };
    if(deployment_view->list == NULL)
    {
        RAD_DestroyDeploymentView(&deployment_view);
        return NULL;
    }

    return deployment_view;
}

///
/// Baut auch eine halb angelegte DeploymentView ab (RAD_CreateDeploymentView im
/// Fehlerfall).
///
void RAD_DestroyDeploymentView(RAD_DeploymentView_t **deployment_view)
{
    RAD_DeploymentView_t *v = *deployment_view;
    if(v == NULL)
    {
        return;
    }
    if(v->list != NULL)
    {
        RAD_DestroyUnitDeploymentView(&v->list);
    }
    free(v);
    *deployment_view = NULL;
}

bool RAD_DeploymentViewIsOpen(const RAD_DeploymentView_t *deployment_view)
{
    return deployment_view->open;
}

void RAD_DeploymentViewClose(RAD_DeploymentView_t *deployment_view)
{
    if(deployment_view->open)
    {
        RAD_DeploymentViewSetOpen(deployment_view, false);
    }
}

bool RAD_DeploymentViewHandleMouseButton(RAD_DeploymentView_t *deployment_view, const SDL_MouseButtonEvent *button)
{
    if(RAD_UnitDeploymentViewHandleMouseButton(deployment_view->list, button))
    {
        return true;
    }
    if(!RAD_DeploymentViewButtonContains(deployment_view, button->x, button->y))
    {
        return false;
    }

    if(RAD_DeploymentViewIsLeftClick(button))
    {
        RAD_DeploymentViewOnButtonClicked(deployment_view);
    }
    return true;
}

bool RAD_DeploymentViewHandleMouseMotion(RAD_DeploymentView_t *deployment_view, const SDL_MouseMotionEvent *motion)
{
    deployment_view->button_hovered = RAD_DeploymentViewButtonContains(deployment_view, motion->x, motion->y);
    return RAD_UnitDeploymentViewHandleMouseMotion(deployment_view->list, motion);
}

void RAD_DeploymentViewOnTileSelected(RAD_DeploymentView_t *deployment_view, const RAD_ClientTile_t *tile)
{
    const RAD_ClientUnit_t *unit = RAD_DeploymentViewChosenUnit(deployment_view);
    if(unit == NULL)
    {
        RAD_LogDebug(RAD_DEPLOYMENT_VIEW_LOG_NAME, "Erst eine Einheit waehlen, dann ein Feld");
        return;
    }
    if(tile == NULL)
    {
        return;
    }

    const char *rejected = RAD_ControlDeployRejection(deployment_view->world, RAD_DeploymentViewOwnPlayer(deployment_view),
                                                      tile->x, tile->y);
    if(rejected != NULL)
    {
        RAD_LogDebug(RAD_DEPLOYMENT_VIEW_LOG_NAME, "%s nicht auf (%d, %d): %s", unit->name, (int)tile->x, (int)tile->y, rejected);
        return;
    }

    RAD_LogDebug(RAD_DEPLOYMENT_VIEW_LOG_NAME, "%s (Id %d) auf (%d, %d)", unit->name, (int)unit->id, (int)tile->x, (int)tile->y);
    RAD_ControlDeployUnit(deployment_view->session, (RAD_NetEntityId_t)unit->id, (int16_t)tile->x, (int16_t)tile->y);
    RAD_DeploymentViewSetOpen(deployment_view, false);
}

void RAD_UpdateDeploymentView(RAD_DeploymentView_t *deployment_view, SDL_Renderer *renderer)
{
    const bool may_deploy = RAD_DeploymentViewMayDeploy(deployment_view);
    if(deployment_view->open && !may_deploy)
    {
        RAD_DeploymentViewSetOpen(deployment_view, false);
    }

    RAD_RenderIconDisc(renderer, RAD_ICON_DEPLOY, deployment_view->button_center.x, deployment_view->button_center.y,
                       deployment_view->button_radius, RAD_DeploymentViewButtonStyle(deployment_view, may_deploy));
    RAD_UpdateUnitDeploymentView(deployment_view->list, renderer);
}

void RAD_UpdateDeploymentViewOverlay(RAD_DeploymentView_t *deployment_view, SDL_Renderer *renderer)
{
    const RAD_ClientDeployZone_t *zone = RAD_ClientWorldDeployZone(deployment_view->world,
                                                                   RAD_DeploymentViewOwnPlayer(deployment_view));
    if(RAD_DeploymentViewChosenUnit(deployment_view) == NULL || zone == NULL)
    {
        return;
    }

    // Mit Alpha gemischt, damit die Karte durchscheint; danach den Blend-Modus
    // des Aufrufers wiederherstellen.
    SDL_BlendMode previous_blend_mode = SDL_BLENDMODE_NONE;
    SDL_GetRenderDrawBlendMode(renderer, &previous_blend_mode);
    SDL_SetRenderDrawBlendMode(renderer, SDL_BLENDMODE_BLEND);
    RAD_DeploymentViewMarkZone(deployment_view, renderer, zone);
    SDL_SetRenderDrawBlendMode(renderer, previous_blend_mode);
}
