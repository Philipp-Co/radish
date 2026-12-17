#ifndef __RAD_VIEW_MOVE_VIEW_H__
#define __RAD_VIEW_MOVE_VIEW_H__

#include <SDL2/SDL.h>
#include <stdbool.h>
#include <radish/io/net_session.h>
#include <radish/model/tile.h>
#include <radish/model/world.h>
#include <radish/view/rendering/iso_map.h>

///
/// Laesst den Spieler eine eigene Einheit ziehen, allein mit Klicks auf die Karte:
///
///   1. Kurzer Klick auf eine eigene Einheit, die ziehen darf (RAD_ControlMayMove,
///      view/view.h):
///      sie ist ausgewaehlt, die Felder, die sie erreicht, werden blau markiert.
///   2. Klick auf ein blaues Feld: der guenstigste Weg dorthin kommt an den Weg
///      (RAD_ControlMovementExtendTo), gelb markiert, das Ende kraeftiger. Von
///      dort geht es mit dem Rest der Bewegungsreichweite weiter, so oft, wie
///      sie reicht.
///   3. Klick auf das Ende des Weges: das Kommando geht an den Server
///      (control/move_unit.h), Auswahl und Markierung verschwinden.
///
/// **Abbrechen zeigt ein runder Knopf mit einem X** (view/unit_cancel_button.h),
/// mittig auf dem Feld der ausgewaehlten Einheit; er folgt der Kamera. Ein Klick darauf -- oder auf die Einheit selbst -- bricht ab,
/// ohne etwas zu schicken. Ein Klick auf ein Feld, das sie nicht erreicht, geht
/// nur ins Log. Darf sie nicht mehr ziehen -- etwa weil der Zug vorbei ist --,
/// endet die Auswahl von selbst.
///
/// **Wer man selbst ist**, liest sie aus der Session (own_player_id), alles
/// andere aus der Welt.
///
/// **Feldauswahl und Maus-Ereignisse bekommt sie vom Aufrufer** (view/view.h),
/// in Fensterkoordinaten, wie SDL sie liefert. Die Markierung zeichnet sie fuer
/// sich (RAD_UpdateMoveViewOverlay), den Knopf auch (RAD_UpdateMoveView), damit
/// der Aufrufer beide unter seine anderen Views legen kann.
///

///
/// Die Komponente selbst: nur ein Name. Was sie haelt, steht in view/move_view.c.
///
typedef struct RAD_MoveView RAD_MoveView_t;

///
/// Legt eine MoveView ohne Auswahl an. "world", "session" und "map" gehoeren dem
/// Aufrufer und muessen sie ueberleben. NULL, wenn kein Speicher da ist.
/// RAD_DestroyMoveView nullt den Zeiger des Aufrufers; zeigt er schon auf NULL,
/// tut es nichts.
///
RAD_MoveView_t* RAD_CreateMoveView(const RAD_ClientWorld_t *world, RAD_IoNetSession_t *session, const RAD_IsoMap_t *map);
void RAD_DestroyMoveView(RAD_MoveView_t **move_view);

///
/// Ob eine Einheit ausgewaehlt ist und ihr Weg zusammengeklickt wird.
///
bool RAD_MoveViewIsActive(const RAD_MoveView_t *move_view);

///
/// Verwirft Auswahl und Weg, ohne etwas zu schicken.
///
void RAD_MoveViewCancel(RAD_MoveView_t *move_view);

///
/// Der Spieler hat das Feld "tile" angeklickt, NULL fuer keins (siehe oben).
///
void RAD_MoveViewOnTileSelected(RAD_MoveView_t *move_view, const RAD_ClientTile_t *tile);

///
/// Wertet das Druecken oder Loslassen einer Maustaste aus: trifft es den Knopf
/// zum Abbrechen, gehoert es ihm, und das Loslassen der linken Taste bricht ab.
/// true, wenn es ihn trifft -- dann waehlt es kein Feld aus. Ohne Auswahl:
/// false.
///
bool RAD_MoveViewHandleMouseButton(RAD_MoveView_t *move_view, const SDL_MouseButtonEvent *button);

///
/// Merkt sich, ob die Maus ueber dem Knopf zum Abbrechen steht -- dann ist er
/// oliv. Nimmt die Bewegung nicht fuer sich.
///
void RAD_MoveViewHandleMouseMotion(RAD_MoveView_t *move_view, const SDL_MouseMotionEvent *motion);

///
/// Zeichnet den Knopf zum Abbrechen mit "renderer", solange eine Einheit
/// ausgewaehlt ist. Einmal je Frame zu rufen, nach RAD_UpdateMoveViewOverlay.
///
void RAD_UpdateMoveView(RAD_MoveView_t *move_view, SDL_Renderer *renderer);

///
/// Zeichnet erreichbare Felder und Weg mit "renderer", solange eine Einheit
/// ausgewaehlt ist; sonst nichts. Einmal je Frame zu rufen, nach der Karte und
/// vor allem, was darueber liegen soll.
///
void RAD_UpdateMoveViewOverlay(RAD_MoveView_t *move_view, SDL_Renderer *renderer);

#endif
