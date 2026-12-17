#include <radish/view/unit_cancel_button.h>
#include <radish/view/rendering/icon.h>
#include <radish/view/rendering/shapes.h>
#include <stdlib.h>

///
/// Radius des Knopfs, in Pixeln: so klein, dass er auf dem Feld der Einheit
/// bleibt.
///
#define RAD_UNIT_CANCEL_BUTTON_RADIUS 32

///
/// Die Struktur steht hier und nicht im Header, wie bei view/view.c.
///
struct RAD_UnitCancelButton
{
    /// Ob er zu sehen sein soll, und auf welchem Feld.
    bool shown;
    int32_t x;
    int32_t y;

    /// Ob die Maus ueber ihm steht (RAD_UnitCancelButtonHandleMouseMotion).
    bool hovered;

    /// Gehoert dem Aufrufer.
    const RAD_IsoMap_t *map;
};


///
/// @brief Wo er gerade auf dem Bildschirm steht: die Mitte seines Feldes, samt
///        Kamera.
///
/// @param[in]  button Der Knopf.
/// @param[out] center Sein Mittelpunkt; bei false unberuehrt.
///
/// @return false, wenn er versteckt ist oder die Karte das Feld nicht zeichnet.
///
static bool RAD_UnitCancelButtonCenter(const RAD_UnitCancelButton_t *button, SDL_FPoint *center)
{
    int32_t center_x = 0, center_y = 0;
    if(!button->shown || !RAD_IsoMapTileScreenCenter(button->map, button->x, button->y, &center_x, &center_y))
    {
        return false;
    }
    *center = (SDL_FPoint){ .x = (float)center_x, .y = (float)center_y };
    return true;
}

///
/// @brief Ob der Punkt (x, y) ihn trifft; versteckt nie.
///
static bool RAD_UnitCancelButtonContains(const RAD_UnitCancelButton_t *button, int32_t x, int32_t y)
{
    SDL_FPoint center;
    return RAD_UnitCancelButtonCenter(button, &center)
           && RAD_CircleContains(center.x, center.y, RAD_UNIT_CANCEL_BUTTON_RADIUS, x, y);
}

static bool RAD_UnitCancelButtonIsLeftClick(const SDL_MouseButtonEvent *event)
{
    return event->type == SDL_MOUSEBUTTONUP && event->button == SDL_BUTTON_LEFT;
}

RAD_UnitCancelButton_t* RAD_CreateUnitCancelButton(const RAD_IsoMap_t *map)
{
    RAD_UnitCancelButton_t *button = malloc(sizeof(struct RAD_UnitCancelButton));
    if(button == NULL)
    {
        return NULL;
    }

    *button = (struct RAD_UnitCancelButton){
        .shown = false,
        .x = 0,
        .y = 0,
        .hovered = false,
        .map = map
    };
    return button;
}

void RAD_DestroyUnitCancelButton(RAD_UnitCancelButton_t **button)
{
    free(*button);
    *button = NULL;
}

void RAD_UnitCancelButtonShowAt(RAD_UnitCancelButton_t *button, int32_t x, int32_t y)
{
    button->shown = true;
    button->x = x;
    button->y = y;
}

void RAD_UnitCancelButtonHide(RAD_UnitCancelButton_t *button)
{
    button->shown = false;
}

bool RAD_UnitCancelButtonHandleMouseButton(RAD_UnitCancelButton_t *button, const SDL_MouseButtonEvent *event, bool *clicked)
{
    if(!RAD_UnitCancelButtonContains(button, event->x, event->y))
    {
        return false;
    }
    *clicked = RAD_UnitCancelButtonIsLeftClick(event);
    return true;
}

void RAD_UnitCancelButtonHandleMouseMotion(RAD_UnitCancelButton_t *button, const SDL_MouseMotionEvent *motion)
{
    button->hovered = RAD_UnitCancelButtonContains(button, motion->x, motion->y);
}

void RAD_UpdateUnitCancelButton(RAD_UnitCancelButton_t *button, SDL_Renderer *renderer)
{
    SDL_FPoint center;
    if(RAD_UnitCancelButtonCenter(button, &center))
    {
        RAD_RenderIconDisc(renderer, RAD_ICON_CLOSE, center.x, center.y, RAD_UNIT_CANCEL_BUTTON_RADIUS,
                           button->hovered ? RAD_ICON_DISC_HOVERED : RAD_ICON_DISC_NORMAL);
    }
}
