#ifndef __RAD_VIEW_BUTTON_VIEW_H__
#define __RAD_VIEW_BUTTON_VIEW_H__

#include <SDL2/SDL.h>
#include <stdbool.h>
#include <radish/view/rendering/icon.h>
#include <radish/view/state/button.h>

///
/// @file button_view.h
/// @brief Bindet einen Knopf (view/state/button.h) an SDL und an seine Scheibe
///        (view/rendering/icon.h).
///
/// Der Knopf selbst kennt kein SDL: was die Maus tut, muss ihm jemand sagen.
/// Das tun diese Funktionen fuer die Views, die einen Knopf halten
/// (view/deployment_view.h, view/unit_cancel_button.h, view/end_turn_view.h),
/// damit jede ihn gleich bedient.
///
/// @par Die linke Maustaste ist seine Taste.
/// Andere Tasten aendern seinen Zustand nicht; trifft ihr Ereignis ihn, gehoert
/// es ihm trotzdem.
///
/// @par Die Lage zuerst.
/// Vor jedem Druecken und Loslassen gleicht er ab, ob das Ereignis ihn trifft
/// (RAD_ButtonContains()) -- auch wenn keine Bewegung vorausging.
///

///
/// @brief Gibt eine Mausbewegung an den Knopf: hinein oder hinaus.
///
/// @param[in,out] button Der Knopf.
/// @param[in]     motion Die Bewegung, in Fensterkoordinaten, wie SDL sie liefert.
///
void RAD_ButtonViewHandleMouseMotion(RAD_Button_t *button, const SDL_MouseMotionEvent *motion);

///
/// @brief Gibt das Druecken oder Loslassen einer Maustaste an den Knopf.
///
/// Danach sagt RAD_ButtonState(), ob es ein Klick war
/// (#RAD_BUTTON_STATE_CLICKED).
///
/// @param[in,out] button Der Knopf.
/// @param[in]     event  Das Ereignis, in Fensterkoordinaten, wie SDL es liefert.
///
/// @return true, wenn es den Knopf trifft -- dann gehoert es ihm und soll nicht
///         an das gehen, was unter ihm liegt. Auch gesperrt.
///
bool RAD_ButtonViewHandleMouseButton(RAD_Button_t *button, const SDL_MouseButtonEvent *event);

///
/// @brief Wie die Scheibe eines Knopfs in seinem Zustand aussieht.
///
/// Unter der Maus, gedrueckt und im Augenblick des Klicks oliv
/// (#RAD_ICON_DISC_HOVERED), gesperrt gedaempft, sonst normal. Hervorheben ist
/// Sache des Halters.
///
/// @param[in] button Der Knopf.
///
/// @return Der Stil fuer RAD_RenderIconDisc().
///
RAD_IconDiscStyle_t RAD_ButtonViewDiscStyle(const RAD_Button_t *button);

#endif
