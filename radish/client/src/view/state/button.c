#include <radish/view/state/button.h>
#include <stdlib.h>

///
/// @file button.c
/// @brief Die Zustandsmaschine als Tabelle: je Ereignis und Zustand der naechste
///        Zustand (#RAD_BUTTON_TRANSITIONS).
///
/// Sperren und Freigeben stehen nicht in der Tabelle (RAD_ButtonSetEnabled()):
/// wohin es danach geht, haengt davon ab, wo die Maus steht, und das merkt sich
/// der Knopf auch gesperrt (RAD_Button::inside).
///

///
/// @brief Was der Halter meldet; die Zeilen von #RAD_BUTTON_TRANSITIONS.
///
typedef enum
{
    RAD_BUTTON_EVENT_MOUSE_IN = 0, ///< RAD_ButtonOnMouseIn()
    RAD_BUTTON_EVENT_MOUSE_OUT,    ///< RAD_ButtonOnMouseOut()
    RAD_BUTTON_EVENT_BUTTON_DOWN,  ///< RAD_ButtonOnButtonDown()
    RAD_BUTTON_EVENT_BUTTON_UP,    ///< RAD_ButtonOnButtonUp()
    RAD_BUTTON_EVENT_COUNT         ///< Wie viele es sind.
} RAD_ButtonEvent_t;

/// @brief Wie viele Zustaende es gibt: die Spalten von #RAD_BUTTON_TRANSITIONS.
#define RAD_BUTTON_STATE_COUNT (RAD_BUTTON_STATE_DISABLED + 1)

// Kurz, damit die Tabelle lesbar bleibt.
#define N RAD_BUTTON_STATE_NORMAL   ///< Kurz fuer #RAD_BUTTON_STATE_NORMAL.
#define H RAD_BUTTON_STATE_HOVERED  ///< Kurz fuer #RAD_BUTTON_STATE_HOVERED.
#define P RAD_BUTTON_STATE_PRESSED  ///< Kurz fuer #RAD_BUTTON_STATE_PRESSED.
#define C RAD_BUTTON_STATE_CLICKED  ///< Kurz fuer #RAD_BUTTON_STATE_CLICKED.
#define D RAD_BUTTON_STATE_DISABLED ///< Kurz fuer #RAD_BUTTON_STATE_DISABLED.

///
/// @brief Der naechste Zustand je Ereignis (Zeile) und Zustand (Spalte).
///
/// Ein Klick (C) gilt nur bis zum naechsten Ereignis; seine Spalte ist die von
/// HOVERED, denn losgelassen wurde ueber dem Knopf. Gesperrt (D) bleibt
/// gesperrt.
///
static const RAD_ButtonState_t RAD_BUTTON_TRANSITIONS[RAD_BUTTON_EVENT_COUNT][RAD_BUTTON_STATE_COUNT] = {
    //                                  N  H  P  C  D
    [RAD_BUTTON_EVENT_MOUSE_IN]    = { H, H, P, H, D },
    [RAD_BUTTON_EVENT_MOUSE_OUT]   = { N, N, N, N, D },
    [RAD_BUTTON_EVENT_BUTTON_DOWN] = { N, P, P, P, D },
    [RAD_BUTTON_EVENT_BUTTON_UP]   = { N, H, C, H, D }
};

#undef N
#undef H
#undef P
#undef C
#undef D

///
/// @brief Die Struktur steht hier und nicht im Header, wie bei view/view.c.
///
struct RAD_Button
{
    /// Sein Mittelpunkt, waagerecht, in Fensterpixeln.
    float center_x;

    /// Sein Mittelpunkt, senkrecht, in Fensterpixeln.
    float center_y;

    /// Sein Radius, in Pixeln.
    float radius;

    /// Sein Zustand (#RAD_BUTTON_TRANSITIONS).
    RAD_ButtonState_t state;

    /// Ob die Maus ueber ihm steht, nach MouseIn und MouseOut -- auch gesperrt,
    /// damit er beim Freigeben weiss, wohin (RAD_ButtonSetEnabled()).
    bool inside;
};


///
/// @brief Fuehrt ein Ereignis aus: der naechste Zustand aus der Tabelle.
///
/// @param[in,out] button Der Knopf.
/// @param[in]     event  Was der Halter gemeldet hat.
///
static void RAD_ButtonHandle(RAD_Button_t *button, RAD_ButtonEvent_t event)
{
    button->state = RAD_BUTTON_TRANSITIONS[event][button->state];
}

RAD_Button_t* RAD_CreateButton(float center_x, float center_y, float radius)
{
    RAD_Button_t *button = malloc(sizeof(struct RAD_Button));
    if(button == NULL)
    {
        return NULL;
    }

    *button = (struct RAD_Button){
        .center_x = center_x,
        .center_y = center_y,
        .radius = radius,
        .state = RAD_BUTTON_STATE_NORMAL,
        .inside = false
    };
    return button;
}

void RAD_DestroyButton(RAD_Button_t **button)
{
    free(*button);
    *button = NULL;
}

void RAD_ButtonSetCenter(RAD_Button_t *button, float center_x, float center_y)
{
    button->center_x = center_x;
    button->center_y = center_y;
}

bool RAD_ButtonContains(const RAD_Button_t *button, int32_t x, int32_t y)
{
    const float dx = (float)x - button->center_x;
    const float dy = (float)y - button->center_y;
    return dx * dx + dy * dy <= button->radius * button->radius;
}

void RAD_ButtonSetEnabled(RAD_Button_t *button, bool enabled)
{
    if(!enabled)
    {
        button->state = RAD_BUTTON_STATE_DISABLED;
        return;
    }
    if(button->state == RAD_BUTTON_STATE_DISABLED)
    {
        button->state = button->inside ? RAD_BUTTON_STATE_HOVERED : RAD_BUTTON_STATE_NORMAL;
    }
}

void RAD_ButtonOnMouseIn(RAD_Button_t *button)
{
    button->inside = true;
    RAD_ButtonHandle(button, RAD_BUTTON_EVENT_MOUSE_IN);
}

void RAD_ButtonOnMouseOut(RAD_Button_t *button)
{
    button->inside = false;
    RAD_ButtonHandle(button, RAD_BUTTON_EVENT_MOUSE_OUT);
}

void RAD_ButtonOnButtonDown(RAD_Button_t *button)
{
    RAD_ButtonHandle(button, RAD_BUTTON_EVENT_BUTTON_DOWN);
}

void RAD_ButtonOnButtonUp(RAD_Button_t *button)
{
    RAD_ButtonHandle(button, RAD_BUTTON_EVENT_BUTTON_UP);
}

RAD_ButtonState_t RAD_ButtonState(const RAD_Button_t *button)
{
    return button->state;
}
