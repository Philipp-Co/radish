#include <radish/view/attack_view.h>
#include <radish/control/attack_target.h>
#include <radish/control/attack_unit.h>
#include <radish/view/rendering/shapes.h>
#include <radish/view/unit_cancel_button.h>
#include <stdlib.h>
#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_ATTACK_VIEW_LOG_NAME "view/attack_view"

///
/// Farben der Markierung: die Felder, die die Einheit treffen kann,
/// durchscheinend rot, die mit einer gegnerischen Einheit kraeftiger.
///
#define RAD_ATTACK_VIEW_RANGE_COLOR ((SDL_Color){ 220, 40, 40, 70 })
#define RAD_ATTACK_VIEW_TARGET_COLOR ((SDL_Color){ 220, 40, 40, 190 })

///
/// Die Struktur steht hier und nicht im Header, wie bei view/view.c.
///
struct RAD_AttackView
{
    ///
    /// Die ausgewaehlte Einheit, RAD_CLIENT_UNIT_ID_NONE fuer keine, ihr Feld und
    /// wie weit ihre Waffen reichen, gelesen bei der Auswahl -- keine, wenn sie
    /// da nicht angreifen durfte.
    ///
    RAD_ClientUnitId_t unit;
    RAD_ClientPosition_t from;
    RAD_ControlAttackRanges_t ranges;

    /// Wer bei der Auswahl am Zug war (RAD_AttackViewDropIfStale).
    RAD_ClientPlayerId_t turn;

    /// Der Knopf mit dem X ueber der ausgewaehlten Einheit.
    RAD_UnitCancelButton_t *cancel_button;

    /// Gehoeren dem Aufrufer.
    const RAD_ClientWorld_t *world;
    RAD_IoNetSession_t *session;
    const RAD_IsoMap_t *map;
};


static RAD_ClientPlayerId_t RAD_AttackViewOwnPlayer(const RAD_AttackView_t *attack_view)
{
    return (RAD_ClientPlayerId_t)attack_view->session->own_player_id;
}

static bool RAD_AttackViewIsFrom(const RAD_AttackView_t *attack_view, const RAD_ClientTile_t *tile)
{
    return tile->x == attack_view->from.x && tile->y == attack_view->from.y;
}

///
/// Die ausgewaehlte Einheit, solange sie noch auf ihrem Feld steht; sonst NULL.
///
static const RAD_ClientUnit_t* RAD_AttackViewSelectedUnit(const RAD_AttackView_t *attack_view)
{
    const RAD_ClientTile_t *tile = RAD_ClientWorldTileAt(attack_view->world, attack_view->from.x, attack_view->from.y);
    const bool there = tile != NULL && tile->unit != NULL && tile->unit->id == attack_view->unit;
    return there ? tile->unit : NULL;
}

static void RAD_AttackViewReset(RAD_AttackView_t *attack_view)
{
    attack_view->unit = RAD_CLIENT_UNIT_ID_NONE;
    attack_view->ranges.count = 0;
    RAD_UnitCancelButtonHide(attack_view->cancel_button);
}

static void RAD_AttackViewFire(RAD_AttackView_t *attack_view, const RAD_ClientTile_t *tile)
{
    const RAD_ClientPosition_t target = { .x = tile->x, .y = tile->y };
    const char *rejected = RAD_ControlUnitAttackRejection(attack_view->world, RAD_AttackViewOwnPlayer(attack_view),
                                                          &attack_view->ranges, attack_view->from, target);
    if(rejected != NULL)
    {
        RAD_LogDebug(RAD_ATTACK_VIEW_LOG_NAME, "Feld (%d, %d) kein Ziel: %s", (int)tile->x, (int)tile->y, rejected);
        return;
    }

    RAD_LogDebug(RAD_ATTACK_VIEW_LOG_NAME, "Einheit %d greift Einheit %d auf (%d, %d) an",
                 (int)attack_view->unit, (int)tile->unit->id, (int)tile->x, (int)tile->y);
    RAD_ControlAttackUnit(attack_view->session, (RAD_NetEntityId_t)attack_view->unit, (int16_t)tile->x, (int16_t)tile->y);
    RAD_AttackViewReset(attack_view);
}

///
/// @brief Ob die Auswahl noch gilt: die Einheit steht noch auf ihrem Feld, am Zug
///        ist noch derselbe wie bei der Auswahl, und das Spiel laeuft.
///
static bool RAD_AttackViewStillValid(const RAD_AttackView_t *attack_view)
{
    return RAD_AttackViewSelectedUnit(attack_view) != NULL
           && RAD_ClientWorldCurrentPlayer(attack_view->world) == attack_view->turn
           && !RAD_ClientWorldIsFinished(attack_view->world);
}

static void RAD_AttackViewDropIfStale(RAD_AttackView_t *attack_view)
{
    if(RAD_AttackViewIsActive(attack_view) && !RAD_AttackViewStillValid(attack_view))
    {
        RAD_LogDebug(RAD_ATTACK_VIEW_LOG_NAME, "Auswahl von Einheit %d verworfen: Zug gewechselt oder Einheit fort",
                     (int)attack_view->unit);
        RAD_AttackViewReset(attack_view);
    }
}

static void RAD_AttackViewMarkIfTarget(const RAD_AttackView_t *attack_view, SDL_Renderer *renderer, int32_t x, int32_t y)
{
    const RAD_ClientPosition_t target = { .x = x, .y = y };
    if(RAD_ControlAttackRejection(attack_view->world, RAD_AttackViewOwnPlayer(attack_view), &attack_view->ranges,
                                  attack_view->from, target) != NULL)
    {
        return;
    }

    // Was die Regel annimmt, ist bekannt; eine Einheit darauf ist eine gegnerische.
    const bool enemy = RAD_ClientTileHasUnit(RAD_ClientWorldTileAt(attack_view->world, x, y));
    RAD_RenderMarkIsoTile(renderer, attack_view->map, x, y, enemy ? RAD_ATTACK_VIEW_TARGET_COLOR : RAD_ATTACK_VIEW_RANGE_COLOR);
}

///
/// Abgesucht wird die Raute bis zur groessten Reichweite um die Einheit; was die
/// Karte nicht zeichnet, faellt weg (RAD_RenderMarkIsoTile).
///
static void RAD_AttackViewDrawRange(const RAD_AttackView_t *attack_view, SDL_Renderer *renderer)
{
    const int32_t reach = RAD_ControlAttackMaxRange(&attack_view->ranges);
    for(int32_t dy = -reach; dy <= reach; dy++)
    {
        for(int32_t dx = -reach; dx <= reach; dx++)
        {
            if(abs(dx) + abs(dy) <= reach)
            {
                RAD_AttackViewMarkIfTarget(attack_view, renderer, attack_view->from.x + dx, attack_view->from.y + dy);
            }
        }
    }
}

RAD_AttackView_t* RAD_CreateAttackView(const RAD_ClientWorld_t *world, RAD_IoNetSession_t *session, const RAD_IsoMap_t *map)
{
    RAD_AttackView_t *attack_view = malloc(sizeof(struct RAD_AttackView));
    if(attack_view == NULL)
    {
        return NULL;
    }

    *attack_view = (struct RAD_AttackView){
        .unit = RAD_CLIENT_UNIT_ID_NONE,
        .from = { .x = 0, .y = 0 },
        .ranges = { .count = 0 },
        .turn = RAD_CLIENT_PLAYER_NONE,
        .cancel_button = RAD_CreateUnitCancelButton(map),
        .world = world,
        .session = session,
        .map = map
    };
    if(attack_view->cancel_button == NULL)
    {
        RAD_DestroyAttackView(&attack_view);
        return NULL;
    }
    return attack_view;
}

///
/// Baut auch eine halb angelegte AttackView ab (RAD_CreateAttackView im
/// Fehlerfall).
///
void RAD_DestroyAttackView(RAD_AttackView_t **attack_view)
{
    RAD_AttackView_t *v = *attack_view;
    if(v == NULL)
    {
        return;
    }
    RAD_DestroyUnitCancelButton(&v->cancel_button);
    free(v);
    *attack_view = NULL;
}

bool RAD_AttackViewIsActive(const RAD_AttackView_t *attack_view)
{
    return attack_view->unit != RAD_CLIENT_UNIT_ID_NONE;
}

///
/// @brief Die eigene Einheit auf "tile"; NULL, wenn dort keine steht, "tile"
///        NULL ist oder der Client sich selbst noch nicht kennt.
///
static const RAD_ClientUnit_t* RAD_AttackViewOwnUnitOn(const RAD_AttackView_t *attack_view, const RAD_ClientTile_t *tile)
{
    const RAD_ClientPlayerId_t own = RAD_AttackViewOwnPlayer(attack_view);
    const RAD_ClientUnit_t *unit = (tile != NULL) ? tile->unit : NULL;
    return (unit != NULL && own != RAD_CLIENT_PLAYER_NONE && unit->owner == own) ? unit : NULL;
}

bool RAD_AttackViewStart(RAD_AttackView_t *attack_view, const RAD_ClientTile_t *tile)
{
    const RAD_ClientUnit_t *unit = RAD_AttackViewOwnUnitOn(attack_view, tile);
    if(unit == NULL)
    {
        return false;
    }

    attack_view->unit = unit->id;
    attack_view->from = (RAD_ClientPosition_t){ .x = tile->x, .y = tile->y };
    attack_view->turn = RAD_ClientWorldCurrentPlayer(attack_view->world);
    // Ohne Waffen trifft sie nichts: keine roten Felder, kein Ziel.
    attack_view->ranges.count = 0;
    if(RAD_ControlMayAttack(attack_view->world, RAD_AttackViewOwnPlayer(attack_view), unit))
    {
        RAD_ControlReadAttackRanges(unit, &attack_view->ranges);
    }
    RAD_UnitCancelButtonShowAt(attack_view->cancel_button, tile->x, tile->y);
    RAD_LogDebug(RAD_ATTACK_VIEW_LOG_NAME, "%s (Id %d) auf (%d, %d) ausgewaehlt, %d Waffen",
                 tile->unit->name, (int)tile->unit->id, (int)tile->x, (int)tile->y, (int)attack_view->ranges.count);
    return true;
}

void RAD_AttackViewCancel(RAD_AttackView_t *attack_view)
{
    if(RAD_AttackViewIsActive(attack_view))
    {
        RAD_LogDebug(RAD_ATTACK_VIEW_LOG_NAME, "Angriff von Einheit %d abgebrochen", (int)attack_view->unit);
    }
    RAD_AttackViewReset(attack_view);
}

void RAD_AttackViewOnTileSelected(RAD_AttackView_t *attack_view, const RAD_ClientTile_t *tile)
{
    if(tile == NULL || !RAD_AttackViewIsActive(attack_view))
    {
        return;
    }
    if(RAD_AttackViewIsFrom(attack_view, tile))
    {
        RAD_AttackViewCancel(attack_view);
        return;
    }
    RAD_AttackViewFire(attack_view, tile);
}

bool RAD_AttackViewHandleMouseButton(RAD_AttackView_t *attack_view, const SDL_MouseButtonEvent *button)
{
    bool clicked = false;
    if(!RAD_UnitCancelButtonHandleMouseButton(attack_view->cancel_button, button, &clicked))
    {
        return false;
    }
    if(clicked)
    {
        RAD_AttackViewCancel(attack_view);
    }
    return true;
}

void RAD_AttackViewHandleMouseMotion(RAD_AttackView_t *attack_view, const SDL_MouseMotionEvent *motion)
{
    RAD_UnitCancelButtonHandleMouseMotion(attack_view->cancel_button, motion);
}

void RAD_UpdateAttackView(RAD_AttackView_t *attack_view, SDL_Renderer *renderer)
{
    RAD_UpdateUnitCancelButton(attack_view->cancel_button, renderer);
}

void RAD_UpdateAttackViewOverlay(RAD_AttackView_t *attack_view, SDL_Renderer *renderer)
{
    RAD_AttackViewDropIfStale(attack_view);
    if(!RAD_AttackViewIsActive(attack_view))
    {
        return;
    }

    // Mit Alpha gemischt, damit die Karte durchscheint; danach den Blend-Modus
    // des Aufrufers wiederherstellen.
    SDL_BlendMode previous_blend_mode = SDL_BLENDMODE_NONE;
    SDL_GetRenderDrawBlendMode(renderer, &previous_blend_mode);
    SDL_SetRenderDrawBlendMode(renderer, SDL_BLENDMODE_BLEND);
    RAD_AttackViewDrawRange(attack_view, renderer);
    SDL_SetRenderDrawBlendMode(renderer, previous_blend_mode);
}
