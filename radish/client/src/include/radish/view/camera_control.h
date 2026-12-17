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
/// (view/view.h): mit ihr waehlt der Spieler Felder aus. Einen Rechtsklick ohne
/// Ziehen -- die Maus bewegt sich zwischen Druecken und Loslassen um weniger als
/// RAD_CAMERA_CONTROL_CLICK_DISTANCE Pixel -- reicht sie weiter; die RootView
/// verwirft ihn.
///
/// **Die Kamera bleibt an der Karte.** Nach jeder Bewegung wird sie begrenzt:
/// ist die Karte kleiner als der Bildschirm, laesst sie sich nur so weit
/// schieben, dass sie ganz zu sehen bleibt; ist sie groesser, nur so weit, dass
/// der Bildschirm nicht ueber ihren Rand hinaus zeigt.
///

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
    /// Um wie viele Pixel sich die Kamera seit Beginn des Ziehens bewegt hat,
    /// waagerecht plus senkrecht.
    ///
    int32_t drag_distance;
} RAD_CameraControl_t;

///
/// Legt die Steuerung fuer "map" an und begrenzt die Kamera dabei gleich
/// einmal -- sie steht danach in jedem Fall innerhalb der Grenzen.
///
RAD_CameraControl_t RAD_CreateCameraControl(RAD_IsoMap_t *map, int32_t viewport_width, int32_t viewport_height);

///
/// Ab wie vielen Pixeln Bewegung aus einem Rechtsklick ein Ziehen wird.
///
#define RAD_CAMERA_CONTROL_CLICK_DISTANCE 4

///
/// @brief Wertet ein SDL-Ereignis aus.
///
/// Das Druecken der linken Taste beginnt ein Ziehen, Bewegungen bei gehaltener
/// Taste verschieben die Kamera. Verschluckt wird nur das Loslassen nach einem
/// Ziehen -- ab #RAD_CAMERA_CONTROL_CLICK_DISTANCE Pixeln Bewegung --, damit
/// es kein Klick wird. Das Druecken selbst, jede Bewegung und das Loslassen
/// ohne Ziehen gehen weiter an die anderen: auch waehrend des Ziehens soll der
/// Fokus dem Mauszeiger folgen.
///
/// @param[in,out] control Die Steuerung.
/// @param[in]     event   Das Ereignis, wie SDL es liefert.
///
/// @return true nur fuer das Loslassen der linken Taste nach einem Ziehen;
///         dann soll niemand sonst es auswerten.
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
