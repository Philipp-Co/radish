#ifndef __RAD_VIEW_CAMERA_CONTROL_H__
#define __RAD_VIEW_CAMERA_CONTROL_H__

#include <SDL2/SDL_events.h>
#include <stdbool.h>
#include <stdint.h>
#include <radish/view/rendering/iso_map.h>

///
/// Steuert die Kamera der Iso-Map: Ziehen mit gedrueckter rechter Maustaste.
/// Die Tastatur wertet der Client nicht aus (view/view.c).
///
/// **Rechts und nicht links**, weil die linke Taste der RootView gehoert
/// (view/view.h): ihr Loslassen waehlt ein Feld aus. Ein Rechtsklick ohne
/// Ziehen -- die Maus bewegt sich zwischen Druecken und Loslassen um weniger als
/// RAD_CAMERA_CONTROL_CLICK_DISTANCE Pixel -- gehoert ebenfalls der RootView: er
/// beginnt einen Angriff (view/attack_view.h).
///
/// **Die Kamera bleibt an der Karte.** Nach jeder Bewegung wird sie begrenzt:
/// ist die Karte kleiner als der Bildschirm, laesst sie sich nur so weit
/// schieben, dass sie ganz zu sehen bleibt; ist sie groesser, nur so weit, dass
/// der Bildschirm nicht ueber ihren Rand hinaus zeigt.
///
/// **view_changed meldet, wenn eine Bewegung abgeschlossen ist** -- beim
/// Loslassen der Taste, nicht bei jedem Pixel dazwischen. Dann ist ein anderer Ausschnitt zu sehen, und main.c fragt ihn
/// beim Server an.
///

typedef void (*RAD_CameraControlViewChanged_t)(void *user_argument);

typedef struct
{
    RAD_IsoMap_t *map;

    ///
    /// Groesse des Bildschirms in Pixeln, gegen die begrenzt wird.
    ///
    int32_t viewport_width;
    int32_t viewport_height;

    bool dragging;

    ///
    /// Ob sich die Kamera seit Beginn des Ziehens bewegt hat -- ein Rechtsklick
    /// ohne Bewegung ist keine neue Ansicht --, und um wie viele Pixel
    /// waagerecht plus senkrecht.
    ///
    bool moved_while_dragging;
    int32_t drag_distance;

    struct
    {
        void *user_argument;
        RAD_CameraControlViewChanged_t view_changed;
    } subscriber;
} RAD_CameraControl_t;

///
/// Legt die Steuerung fuer "map" an und begrenzt die Kamera dabei gleich
/// einmal -- sie steht danach in jedem Fall innerhalb der Grenzen.
///
RAD_CameraControl_t RAD_CreateCameraControl(RAD_IsoMap_t *map, int32_t viewport_width, int32_t viewport_height);

void RAD_CameraControlSubscribeToViewChanged(
    RAD_CameraControl_t *control,
    void *user_argument,
    RAD_CameraControlViewChanged_t view_changed
);

///
/// Ab wie vielen Pixeln Bewegung aus einem Rechtsklick ein Ziehen wird.
///
#define RAD_CAMERA_CONTROL_CLICK_DISTANCE 4

///
/// Wertet ein SDL-Ereignis aus. true, wenn es damit erledigt ist und sonst
/// niemand es auswerten soll -- das gilt fuer die rechte Maustaste, ausser fuer
/// ihr Loslassen nach einem Rechtsklick ohne Ziehen (siehe oben).
/// Mausbewegungen liefern immer false: auch waehrend des Ziehens
/// soll der Fokus dem Mauszeiger folgen.
///
bool RAD_CameraControlHandleEvent(RAD_CameraControl_t *control, const SDL_Event *event);

///
/// Verschiebt die Kamera um (dx, dy) Pixel und begrenzt sie danach.
///
void RAD_CameraControlMoveBy(RAD_CameraControl_t *control, int32_t dx, int32_t dy);

///
/// Verschiebt die Kamera so, dass der Punkt, der jetzt bei (screen_x, screen_y)
/// auf dem Bildschirm liegt, in seine Mitte kommt -- soweit die Grenzen es
/// zulassen (siehe oben).
///
void RAD_CameraControlCenterOn(RAD_CameraControl_t *control, int32_t screen_x, int32_t screen_y);

#endif
