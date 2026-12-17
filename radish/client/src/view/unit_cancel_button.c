#include <radish/view/unit_cancel_button.h>
#include <radish/view/button_view.h>
#include <radish/view/rendering/icon.h>
#include <radish/view/state/button.h>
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

    /// Sein Verhalten (view/state/button.h); den Mittelpunkt setzt
    /// RAD_UnitCancelButtonPlace.
    RAD_Button_t *button;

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
/// @brief Setzt den Knopf auf die Mitte seines Feldes, samt Kamera.
///
/// @param[in,out] button Der Knopf.
/// @param[out]    center Sein Mittelpunkt; bei false unberuehrt.
///
/// @return false, wenn er versteckt ist oder die Karte das Feld nicht zeichnet.
///
static bool RAD_UnitCancelButtonPlace(RAD_UnitCancelButton_t *button, SDL_FPoint *center)
{
    if(!RAD_UnitCancelButtonCenter(button, center))
    {
        return false;
    }
    RAD_ButtonSetCenter(button->button, center->x, center->y);
    return true;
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
        .button = RAD_CreateButton(0.0f, 0.0f, RAD_UNIT_CANCEL_BUTTON_RADIUS),
        .map = map
    };
    if(button->button == NULL)
    {
        RAD_DestroyUnitCancelButton(&button);
        return NULL;
    }
    return button;
}

///
/// Baut auch einen halb angelegten Knopf ab (RAD_CreateUnitCancelButton im
/// Fehlerfall); RAD_DestroyButton nimmt NULL hin.
///
void RAD_DestroyUnitCancelButton(RAD_UnitCancelButton_t **button)
{
    RAD_UnitCancelButton_t *b = *button;
    if(b == NULL)
    {
        return;
    }
    RAD_DestroyButton(&b->button);
    free(b);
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
    // Ein Druck, der gerade laeuft, verfaellt mit ihm.
    RAD_ButtonOnMouseOut(button->button);
}

bool RAD_UnitCancelButtonHandleMouseButton(RAD_UnitCancelButton_t *button, const SDL_MouseButtonEvent *event, bool *clicked)
{
    SDL_FPoint center;
    if(!RAD_UnitCancelButtonPlace(button, &center) || !RAD_ButtonViewHandleMouseButton(button->button, event))
    {
        return false;
    }
    *clicked = (RAD_ButtonState(button->button) == RAD_BUTTON_STATE_CLICKED);
    return true;
}

void RAD_UnitCancelButtonHandleMouseMotion(RAD_UnitCancelButton_t *button, const SDL_MouseMotionEvent *motion)
{
    SDL_FPoint center;
    if(RAD_UnitCancelButtonPlace(button, &center))
    {
        RAD_ButtonViewHandleMouseMotion(button->button, motion);
    }
}

void RAD_UpdateUnitCancelButton(RAD_UnitCancelButton_t *button, SDL_Renderer *renderer)
{
    SDL_FPoint center;
    if(RAD_UnitCancelButtonPlace(button, &center))
    {
        RAD_RenderIconDisc(renderer, RAD_ICON_CLOSE, center.x, center.y, RAD_UNIT_CANCEL_BUTTON_RADIUS,
                           RAD_ButtonViewDiscStyle(button->button));
    }
}
