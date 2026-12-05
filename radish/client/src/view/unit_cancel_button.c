#include <radish/view/unit_cancel_button.h>
#include <radish/view/context_menu/context_menu_item.h>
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
    RAD_ContextMenuItem_t *item;

    /// Ob er zu sehen sein soll, und auf welchem Feld.
    bool shown;
    int32_t x;
    int32_t y;

    /// Gehoert dem Aufrufer.
    const RAD_IsoMap_t *map;
};


///
/// Setzt ihn auf sein Feld, samt Kamera. false, wenn er versteckt ist oder die
/// Karte das Feld nicht zeichnet.
///
static bool RAD_UnitCancelButtonPlace(RAD_UnitCancelButton_t *button)
{
    int32_t center_x = 0, center_y = 0;
    if(!button->shown || !RAD_IsoMapTileScreenCenter(button->map, button->x, button->y, &center_x, &center_y))
    {
        return false;
    }
    RAD_ContextMenuItemSetCenter(button->item, (float)center_x, (float)center_y);
    return true;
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
        .item = RAD_CreateContextMenuItem(0.0f, RAD_UNIT_CANCEL_BUTTON_RADIUS),
        .shown = false,
        .x = 0,
        .y = 0,
        .map = map
    };
    if(button->item == NULL)
    {
        RAD_DestroyUnitCancelButton(&button);
        return NULL;
    }

    RAD_ContextMenuItemSetAction(button->item, RAD_CONTEXT_MENU_ITEM_ACTION_CLOSE);
    return button;
}

///
/// Baut auch einen halb angelegten Knopf ab (RAD_CreateUnitCancelButton im
/// Fehlerfall).
///
void RAD_DestroyUnitCancelButton(RAD_UnitCancelButton_t **button)
{
    RAD_UnitCancelButton_t *b = *button;
    if(b == NULL)
    {
        return;
    }
    if(b->item != NULL)
    {
        RAD_DestroyContextMenuItem(&b->item);
    }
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
}

bool RAD_UnitCancelButtonHandleMouseButton(RAD_UnitCancelButton_t *button, const SDL_MouseButtonEvent *event, bool *clicked)
{
    if(!RAD_UnitCancelButtonPlace(button) || !RAD_ContextMenuItemHandleMouseButton(button->item, event))
    {
        return false;
    }
    *clicked = RAD_UnitCancelButtonIsLeftClick(event);
    return true;
}

void RAD_UnitCancelButtonHandleMouseMotion(RAD_UnitCancelButton_t *button, const SDL_MouseMotionEvent *motion)
{
    if(RAD_UnitCancelButtonPlace(button))
    {
        RAD_ContextMenuItemHandleMouseMotion(button->item, motion);
    }
}

void RAD_UpdateUnitCancelButton(RAD_UnitCancelButton_t *button, SDL_Renderer *renderer)
{
    if(RAD_UnitCancelButtonPlace(button))
    {
        RAD_UpdateContextMenuItem(button->item, renderer);
    }
}
