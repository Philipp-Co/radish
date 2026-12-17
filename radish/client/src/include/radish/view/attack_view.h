#ifndef __RAD_VIEW_ATTACK_VIEW_H__
#define __RAD_VIEW_ATTACK_VIEW_H__

#include <SDL2/SDL.h>
#include <stdbool.h>
#include <radish/io/net_session.h>
#include <radish/model/tile.h>
#include <radish/model/world.h>
#include <radish/view/rendering/iso_map.h>

///
/// Laesst eine eigene Einheit angreifen:
///
///   1. Langer Linksklick auf eine eigene Einheit (view/view.h,
///      RAD_AttackViewStart): sie ist ausgewaehlt, und auf ihrem Feld steht der
///      Knopf mit dem X (view/unit_cancel_button.h). Darf sie angreifen
///      (RAD_ControlMayAttack), werden die Felder, die sie treffen kann
///      (RAD_ControlAttackRejection), rot -- die mit einer gegnerischen Einheit
///      kraeftiger. Sonst bleibt es ohne rote Felder, und kein Klick greift an.
///   2. Klick auf eine gegnerische Einheit in einem roten Feld
///      (RAD_ControlUnitAttackRejection): der Angriff geht an den Server
///      (control/attack_unit.h), Auswahl und Markierung verschwinden. Feuern
///      laesst die Figur erst die Bestaetigung des Servers (view/iso_map_view.h).
///
/// Ein Klick auf das X oder auf die Einheit selbst bricht ab. Ein Klick auf ein
/// anderes Feld geht nur ins Log. Wechselt der Zug, endet das Spiel oder
/// verschwindet die Einheit von ihrem Feld, endet die Auswahl von selbst.
///
/// **Wer man selbst ist**, liest sie aus der Session (own_player_id), alles
/// andere aus der Welt. **Feldauswahl und Maus-Ereignisse bekommt sie vom
/// Aufrufer** (view/view.h). Die Markierung zeichnet sie fuer sich
/// (RAD_UpdateAttackViewOverlay), den Knopf auch (RAD_UpdateAttackView).
///

///
/// Die Komponente selbst: nur ein Name. Was sie haelt, steht in
/// view/attack_view.c.
///
typedef struct RAD_AttackView RAD_AttackView_t;

///
/// Legt eine AttackView ohne Auswahl an. "world", "session" und "map" gehoeren
/// dem Aufrufer und muessen sie ueberleben. NULL, wenn kein Speicher da ist.
/// RAD_DestroyAttackView nullt den Zeiger des Aufrufers; zeigt er schon auf
/// NULL, tut es nichts.
///
RAD_AttackView_t* RAD_CreateAttackView(const RAD_ClientWorld_t *world, RAD_IoNetSession_t *session, const RAD_IsoMap_t *map);
void RAD_DestroyAttackView(RAD_AttackView_t **attack_view);

///
/// Ob eine Einheit zum Angreifen ausgewaehlt ist.
///
bool RAD_AttackViewIsActive(const RAD_AttackView_t *attack_view);

///
/// @brief Waehlt die eigene Einheit auf einem Feld zum Angreifen aus.
///
/// Eine Auswahl davor ist verworfen. Darf die Einheit nicht angreifen
/// (RAD_ControlMayAttack), ist sie trotzdem ausgewaehlt, nur ohne Waffen: keine
/// roten Felder, kein Ziel.
///
/// @param[in,out] attack_view Die AttackView.
/// @param[in]     tile        Das Feld; NULL fuer keins.
///
/// @return false, wenn dort keine eigene Einheit steht oder der Client sich
///         selbst noch nicht kennt -- dann bleibt alles, wie es war.
///
bool RAD_AttackViewStart(RAD_AttackView_t *attack_view, const RAD_ClientTile_t *tile);

///
/// Verwirft die Auswahl, ohne etwas zu schicken.
///
void RAD_AttackViewCancel(RAD_AttackView_t *attack_view);

///
/// Der Spieler hat das Feld "tile" angeklickt, NULL fuer keins (siehe oben).
///
void RAD_AttackViewOnTileSelected(RAD_AttackView_t *attack_view, const RAD_ClientTile_t *tile);

///
/// Wie RAD_MoveViewHandleMouseButton und RAD_MoveViewHandleMouseMotion: fuer
/// den Knopf mit dem X (view/move_view.h).
///
bool RAD_AttackViewHandleMouseButton(RAD_AttackView_t *attack_view, const SDL_MouseButtonEvent *button);
void RAD_AttackViewHandleMouseMotion(RAD_AttackView_t *attack_view, const SDL_MouseMotionEvent *motion);

///
/// Zeichnet den Knopf mit dem X, solange eine Einheit ausgewaehlt ist. Einmal je
/// Frame zu rufen, nach RAD_UpdateAttackViewOverlay.
///
void RAD_UpdateAttackView(RAD_AttackView_t *attack_view, SDL_Renderer *renderer);

///
/// Zeichnet die roten Felder, solange eine Einheit ausgewaehlt ist; sonst
/// nichts. Einmal je Frame zu rufen, nach der Karte und vor allem, was darueber
/// liegen soll.
///
void RAD_UpdateAttackViewOverlay(RAD_AttackView_t *attack_view, SDL_Renderer *renderer);

#endif
