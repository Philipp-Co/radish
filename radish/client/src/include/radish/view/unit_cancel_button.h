#ifndef __RAD_VIEW_UNIT_CANCEL_BUTTON_H__
#define __RAD_VIEW_UNIT_CANCEL_BUTTON_H__

#include <SDL2/SDL.h>
#include <stdbool.h>
#include <stdint.h>
#include <radish/view/rendering/iso_map.h>

///
/// Der runde Knopf mit dem X mittig auf dem Feld einer ausgewaehlten Einheit
/// (view/context_menu/context_menu_item.h): wer eine Einheit fuer ein Kommando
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
/// Legt einen versteckten Knopf an. "map" gehoert dem Aufrufer und muss ihn
/// ueberleben. NULL, wenn kein Speicher da ist. RAD_DestroyUnitCancelButton
/// nullt den Zeiger des Aufrufers; zeigt er schon auf NULL, tut es nichts.
///
RAD_UnitCancelButton_t* RAD_CreateUnitCancelButton(const RAD_IsoMap_t *map);
void RAD_DestroyUnitCancelButton(RAD_UnitCancelButton_t **button);

///
/// Zeigt ihn auf Feld (x, y), bzw. versteckt ihn.
///
void RAD_UnitCancelButtonShowAt(RAD_UnitCancelButton_t *button, int32_t x, int32_t y);
void RAD_UnitCancelButtonHide(RAD_UnitCancelButton_t *button);

///
/// Wertet das Druecken oder Loslassen einer Maustaste aus. true, wenn es ihn
/// trifft -- dann waehlt es kein Feld aus -- und "clicked" sagt, ob es das
/// Loslassen der linken Taste war. Sonst bleibt "clicked" unberuehrt.
/// Versteckt: false.
///
bool RAD_UnitCancelButtonHandleMouseButton(RAD_UnitCancelButton_t *button, const SDL_MouseButtonEvent *event, bool *clicked);

///
/// Merkt sich, ob die Maus ueber ihm steht -- dann ist er oliv.
///
void RAD_UnitCancelButtonHandleMouseMotion(RAD_UnitCancelButton_t *button, const SDL_MouseMotionEvent *motion);

///
/// Zeichnet ihn mit "renderer", wenn er zu sehen ist.
///
void RAD_UpdateUnitCancelButton(RAD_UnitCancelButton_t *button, SDL_Renderer *renderer);

#endif
