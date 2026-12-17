#include <radish/view/button_view.h>

///
/// @brief Meldet dem Knopf, ob (x, y) ihn trifft: hinein oder hinaus.
///
/// @param[in,out] button Der Knopf.
/// @param[in]     x      Der Punkt, waagerecht, in Fensterpixeln.
/// @param[in]     y      Der Punkt, senkrecht, in Fensterpixeln.
///
/// @return true, wenn der Punkt ihn trifft.
///
static bool RAD_ButtonViewLocate(RAD_Button_t *button, int32_t x, int32_t y)
{
    const bool inside = RAD_ButtonContains(button, x, y);
    if(inside)
    {
        RAD_ButtonOnMouseIn(button);
    }
    else
    {
        RAD_ButtonOnMouseOut(button);
    }
    return inside;
}

void RAD_ButtonViewHandleMouseMotion(RAD_Button_t *button, const SDL_MouseMotionEvent *motion)
{
    RAD_ButtonViewLocate(button, motion->x, motion->y);
}

bool RAD_ButtonViewHandleMouseButton(RAD_Button_t *button, const SDL_MouseButtonEvent *event)
{
    const bool inside = RAD_ButtonViewLocate(button, event->x, event->y);
    if(event->button != SDL_BUTTON_LEFT)
    {
        return inside;
    }

    if(event->type == SDL_MOUSEBUTTONDOWN)
    {
        RAD_ButtonOnButtonDown(button);
    }
    else
    {
        RAD_ButtonOnButtonUp(button);
    }
    return inside;
}

RAD_IconDiscStyle_t RAD_ButtonViewDiscStyle(const RAD_Button_t *button)
{
    // In der Reihenfolge von RAD_ButtonState_t.
    static const RAD_IconDiscStyle_t styles[] = {
        [RAD_BUTTON_STATE_NORMAL] = RAD_ICON_DISC_NORMAL,
        [RAD_BUTTON_STATE_HOVERED] = RAD_ICON_DISC_HOVERED,
        [RAD_BUTTON_STATE_PRESSED] = RAD_ICON_DISC_HOVERED,
        [RAD_BUTTON_STATE_CLICKED] = RAD_ICON_DISC_HOVERED,
        [RAD_BUTTON_STATE_DISABLED] = RAD_ICON_DISC_DIMMED
    };
    return styles[RAD_ButtonState(button)];
}
