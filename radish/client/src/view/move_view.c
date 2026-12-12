#include <radish/view/move_view.h>
#include <radish/control/move_unit.h>
#include <radish/control/movement_reach.h>
#include <radish/view/rendering/shapes.h>
#include <radish/view/unit_cancel_button.h>
#include <stdlib.h>
#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_MOVE_VIEW_LOG_NAME "view/move_view"

///
/// Farben der Markierung: der Weg durchscheinend gelb, sein Ende kraeftiger, die
/// Felder, die die Einheit von dort noch erreicht, blau.
///
#define RAD_MOVE_VIEW_PATH_COLOR ((SDL_Color){ 255, 220, 0, 90 })
#define RAD_MOVE_VIEW_PATH_END_COLOR ((SDL_Color){ 255, 220, 0, 200 })
#define RAD_MOVE_VIEW_REACH_COLOR ((SDL_Color){ 60, 140, 255, 70 })

///
/// Die Struktur steht hier und nicht im Header, wie bei view/view.c.
///
struct RAD_MoveView
{
    ///
    /// Die ausgewaehlte Einheit, RAD_CLIENT_UNIT_ID_NONE fuer keine, und ihr
    /// Weg: steps_to[0] ist ihr Feld.
    ///
    RAD_ClientUnitId_t unit;
    RAD_NetPath_t path;

    ///
    /// Ihre Bewegungsreichweite bei der Auswahl, und was der Weg davon schon
    /// kostet.
    ///
    int32_t budget;
    int32_t spent;

    /// Der Knopf mit dem X ueber der ausgewaehlten Einheit.
    RAD_UnitCancelButton_t *cancel_button;

    /// Gehoeren dem Aufrufer.
    const RAD_ClientWorld_t *world;
    RAD_IoNetSession_t *session;
    const RAD_IsoMap_t *map;
};


static RAD_ClientPlayerId_t RAD_MoveViewOwnPlayer(const RAD_MoveView_t *move_view)
{
    return (RAD_ClientPlayerId_t)move_view->session->own_player_id;
}

static bool RAD_MoveViewIsAt(RAD_NetPosition_t position, const RAD_ClientTile_t *tile)
{
    return position.x == tile->x && position.y == tile->y;
}

static bool RAD_MoveViewIsPathEnd(const RAD_MoveView_t *move_view, const RAD_ClientTile_t *tile)
{
    return move_view->path.number_of_steps >= 2
           && RAD_MoveViewIsAt(move_view->path.steps_to[move_view->path.number_of_steps - 1], tile);
}

///
/// Die ausgewaehlte Einheit, solange sie noch auf dem Anfang ihres Weges steht;
/// sonst NULL.
///
static const RAD_ClientUnit_t* RAD_MoveViewSelectedUnit(const RAD_MoveView_t *move_view)
{
    const RAD_NetPosition_t start = move_view->path.steps_to[0];
    const RAD_ClientTile_t *tile = RAD_ClientWorldTileAt(move_view->world, start.x, start.y);
    const bool there = tile != NULL && tile->unit != NULL && tile->unit->id == move_view->unit;
    return there ? tile->unit : NULL;
}

static void RAD_MoveViewReset(RAD_MoveView_t *move_view)
{
    move_view->unit = RAD_CLIENT_UNIT_ID_NONE;
    move_view->path.number_of_steps = 0;
    move_view->budget = 0;
    move_view->spent = 0;
    RAD_UnitCancelButtonHide(move_view->cancel_button);
}

static void RAD_MoveViewSelect(RAD_MoveView_t *move_view, const RAD_ClientTile_t *tile)
{
    if(!RAD_ControlMayMove(move_view->world, RAD_MoveViewOwnPlayer(move_view), tile->unit))
    {
        return;
    }

    move_view->unit = tile->unit->id;
    move_view->path.steps_to[0] = (RAD_NetPosition_t){ .x = (int16_t)tile->x, .y = (int16_t)tile->y };
    move_view->path.number_of_steps = 1;
    move_view->budget = tile->unit->movement;
    move_view->spent = 0;
    RAD_UnitCancelButtonShowAt(move_view->cancel_button, tile->x, tile->y);
    RAD_LogDebug(RAD_MOVE_VIEW_LOG_NAME, "%s (Id %d) auf (%d, %d) ausgewaehlt, Reichweite %d",
                 tile->unit->name, (int)tile->unit->id, (int)tile->x, (int)tile->y, (int)move_view->budget);
}

static void RAD_MoveViewExtend(RAD_MoveView_t *move_view, const RAD_ClientTile_t *tile)
{
    int32_t cost = 0;
    if(!RAD_ControlMovementExtendTo(move_view->world, &move_view->path, move_view->budget - move_view->spent,
                                    tile->x, tile->y, &cost))
    {
        RAD_LogDebug(RAD_MOVE_VIEW_LOG_NAME, "Feld (%d, %d) nicht erreichbar, verbraucht %d von %d",
                     (int)tile->x, (int)tile->y, (int)move_view->spent, (int)move_view->budget);
        return;
    }

    move_view->spent += cost;
    RAD_LogDebug(RAD_MOVE_VIEW_LOG_NAME, "Weg bis (%d, %d), %d Schritte, verbraucht %d von %d",
                 (int)tile->x, (int)tile->y, (int)move_view->path.number_of_steps - 1,
                 (int)move_view->spent, (int)move_view->budget);
}

static void RAD_MoveViewConfirm(RAD_MoveView_t *move_view)
{
    const RAD_NetPosition_t end = move_view->path.steps_to[move_view->path.number_of_steps - 1];
    RAD_LogDebug(RAD_MOVE_VIEW_LOG_NAME, "Einheit %d zieht nach (%d, %d), %d Schritte",
                 (int)move_view->unit, (int)end.x, (int)end.y, (int)move_view->path.number_of_steps - 1);
    RAD_ControlMoveUnit(move_view->session, (RAD_NetEntityId_t)move_view->unit, &move_view->path);
    RAD_MoveViewReset(move_view);
}

///
/// Mit ausgewaehlter Einheit: ihr Feld bricht ab, das Ende des Weges bestaetigt
/// ihn, jedes andere Feld verlaengert ihn.
///
static void RAD_MoveViewContinue(RAD_MoveView_t *move_view, const RAD_ClientTile_t *tile)
{
    if(RAD_MoveViewIsAt(move_view->path.steps_to[0], tile))
    {
        RAD_MoveViewCancel(move_view);
        return;
    }
    if(RAD_MoveViewIsPathEnd(move_view, tile))
    {
        RAD_MoveViewConfirm(move_view);
        return;
    }
    RAD_MoveViewExtend(move_view, tile);
}

static void RAD_MoveViewDropIfStale(RAD_MoveView_t *move_view)
{
    if(RAD_MoveViewIsActive(move_view)
       && !RAD_ControlMayMove(move_view->world, RAD_MoveViewOwnPlayer(move_view), RAD_MoveViewSelectedUnit(move_view)))
    {
        RAD_LogDebug(RAD_MOVE_VIEW_LOG_NAME, "Einheit %d darf nicht mehr ziehen, Auswahl verworfen", (int)move_view->unit);
        RAD_MoveViewReset(move_view);
    }
}

static void RAD_MoveViewDrawReach(const RAD_MoveView_t *move_view, SDL_Renderer *renderer)
{
    RAD_ControlMovementReach_t reach;
    RAD_ControlMovementReach(move_view->world, &move_view->path, move_view->budget - move_view->spent, &reach);

    const int32_t radius = RAD_CONTROL_MOVEMENT_REACH_RADIUS;
    for(int32_t y = reach.origin_y - radius; y <= reach.origin_y + radius; y++)
    {
        for(int32_t x = reach.origin_x - radius; x <= reach.origin_x + radius; x++)
        {
            if(RAD_ControlMovementReachContains(&reach, x, y))
            {
                RAD_RenderMarkIsoTile(renderer, move_view->map, x, y, RAD_MOVE_VIEW_REACH_COLOR);
            }
        }
    }
}

static void RAD_MoveViewDrawPath(const RAD_MoveView_t *move_view, SDL_Renderer *renderer)
{
    const int8_t last = (int8_t)(move_view->path.number_of_steps - 1);

    // Ab 1: das Feld der Einheit bleibt unmarkiert.
    for(int8_t i = 1; i <= last; i++)
    {
        const RAD_NetPosition_t step = move_view->path.steps_to[i];
        RAD_RenderMarkIsoTile(renderer, move_view->map, step.x, step.y,
                              (i == last) ? RAD_MOVE_VIEW_PATH_END_COLOR : RAD_MOVE_VIEW_PATH_COLOR);
    }
}

RAD_MoveView_t* RAD_CreateMoveView(const RAD_ClientWorld_t *world, RAD_IoNetSession_t *session, const RAD_IsoMap_t *map)
{
    RAD_MoveView_t *move_view = malloc(sizeof(struct RAD_MoveView));
    if(move_view == NULL)
    {
        return NULL;
    }

    *move_view = (struct RAD_MoveView){
        .unit = RAD_CLIENT_UNIT_ID_NONE,
        .path = { .number_of_steps = 0 },
        .budget = 0,
        .spent = 0,
        .cancel_button = RAD_CreateUnitCancelButton(map),
        .world = world,
        .session = session,
        .map = map
    };
    if(move_view->cancel_button == NULL)
    {
        RAD_DestroyMoveView(&move_view);
        return NULL;
    }
    return move_view;
}

///
/// Baut auch eine halb angelegte MoveView ab (RAD_CreateMoveView im Fehlerfall).
///
void RAD_DestroyMoveView(RAD_MoveView_t **move_view)
{
    RAD_MoveView_t *v = *move_view;
    if(v == NULL)
    {
        return;
    }
    RAD_DestroyUnitCancelButton(&v->cancel_button);
    free(v);
    *move_view = NULL;
}

bool RAD_MoveViewIsActive(const RAD_MoveView_t *move_view)
{
    return move_view->unit != RAD_CLIENT_UNIT_ID_NONE;
}

void RAD_MoveViewCancel(RAD_MoveView_t *move_view)
{
    if(RAD_MoveViewIsActive(move_view))
    {
        RAD_LogDebug(RAD_MOVE_VIEW_LOG_NAME, "Zug von Einheit %d abgebrochen", (int)move_view->unit);
    }
    RAD_MoveViewReset(move_view);
}

void RAD_MoveViewOnTileSelected(RAD_MoveView_t *move_view, const RAD_ClientTile_t *tile)
{
    if(tile == NULL)
    {
        return;
    }
    if(RAD_MoveViewIsActive(move_view))
    {
        RAD_MoveViewContinue(move_view, tile);
        return;
    }
    RAD_MoveViewSelect(move_view, tile);
}

bool RAD_MoveViewHandleMouseButton(RAD_MoveView_t *move_view, const SDL_MouseButtonEvent *button)
{
    bool clicked = false;
    if(!RAD_UnitCancelButtonHandleMouseButton(move_view->cancel_button, button, &clicked))
    {
        return false;
    }
    if(clicked)
    {
        RAD_MoveViewCancel(move_view);
    }
    return true;
}

void RAD_MoveViewHandleMouseMotion(RAD_MoveView_t *move_view, const SDL_MouseMotionEvent *motion)
{
    RAD_UnitCancelButtonHandleMouseMotion(move_view->cancel_button, motion);
}

void RAD_UpdateMoveView(RAD_MoveView_t *move_view, SDL_Renderer *renderer)
{
    RAD_UpdateUnitCancelButton(move_view->cancel_button, renderer);
}

void RAD_UpdateMoveViewOverlay(RAD_MoveView_t *move_view, SDL_Renderer *renderer)
{
    RAD_MoveViewDropIfStale(move_view);
    if(!RAD_MoveViewIsActive(move_view))
    {
        return;
    }

    // Mit Alpha gemischt, damit die Karte durchscheint; danach den Blend-Modus
    // des Aufrufers wiederherstellen. Der Weg liegt ueber den erreichbaren
    // Feldern.
    SDL_BlendMode previous_blend_mode = SDL_BLENDMODE_NONE;
    SDL_GetRenderDrawBlendMode(renderer, &previous_blend_mode);
    SDL_SetRenderDrawBlendMode(renderer, SDL_BLENDMODE_BLEND);
    RAD_MoveViewDrawReach(move_view, renderer);
    RAD_MoveViewDrawPath(move_view, renderer);
    SDL_SetRenderDrawBlendMode(renderer, previous_blend_mode);
}
