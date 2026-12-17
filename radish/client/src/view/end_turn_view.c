#include <radish/view/end_turn_view.h>
#include <radish/control/end_turn.h>
#include <radish/control/turn.h>
#include <radish/view/button_view.h>
#include <radish/view/rendering/icon.h>
#include <radish/view/state/button.h>
#include <stdlib.h>


///
/// @brief Die Struktur steht hier und nicht im Header, wie bei view/view.c.
///
struct RAD_EndTurnView
{
    /// Das Verhalten des Knopfs (view/state/button.h).
    RAD_Button_t *button;

    /// Zum Zeichnen: sein Mittelpunkt, in Fensterpixeln.
    SDL_FPoint center;

    /// Zum Zeichnen: sein Radius, in Pixeln.
    float radius;

    /// Woher sie liest, wer dran ist. Gehoert dem Aufrufer.
    const RAD_ClientWorld_t *world;

    /// Woher sie liest, wer man selbst ist; darueber geht auch das Kommando
    /// hinaus. Gehoert dem Aufrufer.
    RAD_IoNetSession_t *session;
};


///
/// @brief Ob der eigene Spieler am Zug ist (RAD_ControlIsOwnTurn).
///
static bool RAD_EndTurnViewOwnTurn(const RAD_EndTurnView_t *end_turn_view)
{
    return RAD_ControlIsOwnTurn(end_turn_view->world, (RAD_ClientPlayerId_t)end_turn_view->session->own_player_id);
}

RAD_EndTurnView_t* RAD_CreateEndTurnView(int32_t center_x, int32_t center_y, int32_t radius,
                                         const RAD_ClientWorld_t *world, RAD_IoNetSession_t *session)
{
    RAD_EndTurnView_t *end_turn_view = malloc(sizeof(struct RAD_EndTurnView));
    if(end_turn_view == NULL)
    {
        return NULL;
    }

    *end_turn_view = (struct RAD_EndTurnView){
        .button = RAD_CreateButton((float)center_x, (float)center_y, (float)radius),
        .center = { .x = (float)center_x, .y = (float)center_y },
        .radius = (float)radius,
        .world = world,
        .session = session
    };
    if(end_turn_view->button == NULL)
    {
        RAD_DestroyEndTurnView(&end_turn_view);
        return NULL;
    }

    RAD_ButtonSetEnabled(end_turn_view->button, RAD_EndTurnViewOwnTurn(end_turn_view));
    return end_turn_view;
}

///
/// Baut auch eine halb angelegte EndTurnView ab (RAD_CreateEndTurnView im
/// Fehlerfall); RAD_DestroyButton nimmt NULL hin.
///
void RAD_DestroyEndTurnView(RAD_EndTurnView_t **end_turn_view)
{
    RAD_EndTurnView_t *v = *end_turn_view;
    if(v == NULL)
    {
        return;
    }
    RAD_DestroyButton(&v->button);
    free(v);
    *end_turn_view = NULL;
}

bool RAD_EndTurnViewHandleMouseButton(RAD_EndTurnView_t *end_turn_view, const SDL_MouseButtonEvent *button)
{
    const bool taken = RAD_ButtonViewHandleMouseButton(end_turn_view->button, button);

    // Gesperrt wird erst beim naechsten Update: ob man noch dran ist, zaehlt jetzt.
    if(RAD_ButtonState(end_turn_view->button) == RAD_BUTTON_STATE_CLICKED && RAD_EndTurnViewOwnTurn(end_turn_view))
    {
        RAD_ControlEndTurn(end_turn_view->session);
    }
    return taken;
}

void RAD_EndTurnViewHandleMouseMotion(RAD_EndTurnView_t *end_turn_view, const SDL_MouseMotionEvent *motion)
{
    RAD_ButtonViewHandleMouseMotion(end_turn_view->button, motion);
}

void RAD_EndTurnViewHandleMouseLeave(RAD_EndTurnView_t *end_turn_view)
{
    RAD_ButtonOnMouseOut(end_turn_view->button);
}

void RAD_UpdateEndTurnView(RAD_EndTurnView_t *end_turn_view, SDL_Renderer *renderer)
{
    RAD_ButtonSetEnabled(end_turn_view->button, RAD_EndTurnViewOwnTurn(end_turn_view));
    RAD_RenderIconDisc(renderer, RAD_ICON_END_TURN, end_turn_view->center.x, end_turn_view->center.y,
                       end_turn_view->radius, RAD_ButtonViewDiscStyle(end_turn_view->button));
}
