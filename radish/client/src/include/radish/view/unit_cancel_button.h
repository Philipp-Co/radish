#ifndef __RAD_VIEW_UNIT_CANCEL_BUTTON_H__
#define __RAD_VIEW_UNIT_CANCEL_BUTTON_H__

#include <SDL2/SDL.h>
#include <stdbool.h>
#include <stdint.h>
#include <radish/view/rendering/iso_map.h>

///
/// Der runde Knopf mit dem X mittig auf dem Feld einer ausgewaehlten Einheit
/// (view/state/button.h, view/button_view.h): wer eine Einheit fuer ein Kommando
/// ausgewaehlt hat, bricht es damit ab (view/move_view.h, view/attack_view.h).
///
/// **Er folgt der Kamera**: wo das Feld gerade auf dem Bildschirm liegt, fragt er
/// die Karte vor jedem Ereignis und jedem Zeichnen (RAD_IsoMapTileScreenCenter).
/// Zeichnet sie das Feld nicht, ist er nicht zu sehen und nimmt nichts an.
///

///
/// Die Komponente selbst: nur ein Name. Was sie haelt, steht in
/// view/unit_cancel_button.c.
///
typedef struct RAD_UnitCancelButton RAD_UnitCancelButton_t;

///
/// @brief Legt einen versteckten Knopf an.
///
/// @param[in] map Die Karte, auf deren Feldern er steht. Gehoert dem Aufrufer
///                und muss den Knopf ueberleben.
///
/// @return Der Knopf; NULL, wenn kein Speicher da ist.
///
RAD_UnitCancelButton_t* RAD_CreateUnitCancelButton(const RAD_IsoMap_t *map);

///
/// @brief Baut den Knopf ab.
///
/// @param[in,out] button Der Zeiger des Aufrufers; danach NULL. Zeigt er schon
///                       auf NULL, tut es nichts.
///
void RAD_DestroyUnitCancelButton(RAD_UnitCancelButton_t **button);

///
/// Zeigt ihn auf Feld (x, y).
///
void RAD_UnitCancelButtonShowAt(RAD_UnitCancelButton_t *button, int32_t x, int32_t y);

///
/// @brief Versteckt ihn; ein Druck, der gerade laeuft, verfaellt.
///
/// @param[in,out] button Der Knopf.
///
void RAD_UnitCancelButtonHide(RAD_UnitCancelButton_t *button);

///
/// @brief Wertet das Druecken oder Loslassen einer Maustaste aus.
///
/// @param[in,out] button  Der Knopf.
/// @param[in]     event   Das Ereignis, in Fensterkoordinaten, wie SDL es liefert.
/// @param[out]    clicked Ob es einen Klick abgeschlossen hat: die linke Taste
///                        ueber ihm gedrueckt und losgelassen, ohne dass die
///                        Maus ihn dazwischen verliess (view/state/button.h).
///                        Trifft es den Knopf nicht, bleibt es unberuehrt.
///
/// @return true, wenn es den Knopf trifft -- dann waehlt es kein Feld aus.
///         Versteckt: false.
///
bool RAD_UnitCancelButtonHandleMouseButton(RAD_UnitCancelButton_t *button, const SDL_MouseButtonEvent *event, bool *clicked);

///
/// @brief Merkt sich, ob die Maus ueber ihm steht -- dann ist er oliv.
///
/// @param[in,out] button Der Knopf.
/// @param[in]     motion Die Bewegung, in Fensterkoordinaten, wie SDL sie liefert.
///
void RAD_UnitCancelButtonHandleMouseMotion(RAD_UnitCancelButton_t *button, const SDL_MouseMotionEvent *motion);

///
/// @brief Zeichnet ihn, wenn er zu sehen ist.
///
/// @param[in,out] button   Der Knopf.
/// @param[in]     renderer Der Renderer, auf den gezeichnet wird.
///
void RAD_UpdateUnitCancelButton(RAD_UnitCancelButton_t *button, SDL_Renderer *renderer);

#endif
