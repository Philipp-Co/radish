#ifndef __RAD_VIEW_DEPLOYMENT_VIEW_H__
#define __RAD_VIEW_DEPLOYMENT_VIEW_H__

#include <SDL2/SDL.h>
#include <stdbool.h>
#include <stdint.h>
#include <radish/io/net_session.h>
#include <radish/model/tile.h>
#include <radish/model/world.h>
#include <radish/view/rendering/font.h>
#include <radish/view/rendering/iso_map.h>

///
/// Ein runder Knopf mit dem Deploy-Symbol (view/context_menu/context_menu_item.h),
/// ueber dem sich eine Liste der eigenen Reserve oeffnet
/// (view/unit_deployment_view.h). Damit stellt der Spieler eine Einheit auf:
///
///   1. Klick auf den Knopf: die Liste oeffnet sich, der Knopf ist gold.
///   2. Ein Klick auf eine Einheit der Liste waehlt sie aus; die Felder der
///      eigenen Aufstellzone, auf die sie darf, werden gruen markiert.
///   3. Klick auf ein markiertes Feld (RAD_DeploymentViewOnTileSelected):
///      das Kommando geht an den Server (control/deploy_unit.h), Liste und
///      Markierung verschwinden.
///
/// Ein zweiter Klick auf den Knopf bricht ab. Ein Klick auf ein Feld, auf das
/// die Einheit nicht darf, geht nur ins Log. Solange die Liste offen ist, laesst
/// sich eine andere Einheit waehlen.
///
/// **Der Knopf ist gedaempft, solange der Spieler nicht deployen darf**
/// (RAD_ControlMayDeploy): nicht am Zug, Spiel vorbei oder Reserve leer. Ein Klick
/// darauf tut dann nichts, und eine offene Liste schliesst sich.
///
/// **Wer man selbst ist**, liest sie aus der Session (own_player_id), Zug,
/// Reserve und Aufstellzone aus der Welt -- bei jedem Update und jedem Klick neu.
///
/// **Maus-Ereignisse und die Feldauswahl bekommt sie vom Aufrufer** (view/view.h),
/// in Fensterkoordinaten, wie SDL sie liefert.
///
/// **Die Markierung zeichnet sie fuer sich** (RAD_UpdateDeploymentViewOverlay),
/// damit der Aufrufer sie unter seine anderen Views legen kann.
///

///
/// Die Komponente selbst: nur ein Name. Was sie haelt, steht in
/// view/deployment_view.c.
///
typedef struct RAD_DeploymentView RAD_DeploymentView_t;

///
/// Legt eine DeploymentView an: den Knopf mit dem Mittelpunkt (center_x,
/// center_y) und dem Radius "radius", darueber, buendig mit seinem linken Rand,
/// die Liste mit list_width x list_height Pixeln, geschlossen. "font",
/// "world", "session" und "map" gehoeren dem Aufrufer und muessen die
/// DeploymentView ueberleben. NULL, wenn kein Speicher da ist.
/// RAD_DestroyDeploymentView nullt den Zeiger des Aufrufers; zeigt er schon auf
/// NULL, tut es nichts.
///
RAD_DeploymentView_t* RAD_CreateDeploymentView(int32_t center_x, int32_t center_y, int32_t radius,
                                               int32_t list_width, int32_t list_height, const RAD_Font_t *font,
                                               const RAD_ClientWorld_t *world, RAD_IoNetSession_t *session,
                                               const RAD_IsoMap_t *map);
void RAD_DestroyDeploymentView(RAD_DeploymentView_t **deployment_view);

///
/// Ob die Liste offen ist, der Spieler also gerade deployt. Dann gehoert ihr
/// die Feldauswahl (RAD_DeploymentViewOnTileSelected).
///
bool RAD_DeploymentViewIsOpen(const RAD_DeploymentView_t *deployment_view);

///
/// Schliesst die Liste, wie ein zweiter Klick auf den Knopf; geschlossen tut es
/// nichts.
///
void RAD_DeploymentViewClose(RAD_DeploymentView_t *deployment_view);

///
/// Wertet das Druecken oder Loslassen einer Maustaste aus: zuerst die Liste,
/// dann der Knopf, der auf das Loslassen der linken Taste reagiert. true, wenn
/// es eine von beiden trifft -- dann sollte der Aufrufer es nicht an das
/// weitergeben, was darunter liegt.
///
bool RAD_DeploymentViewHandleMouseButton(RAD_DeploymentView_t *deployment_view, const SDL_MouseButtonEvent *button);

///
/// Wertet eine Mausbewegung aus: der Knopf merkt sich, ob die Maus ueber ihm
/// ist, die Liste laesst sich ziehen. true, wenn die Liste sie nimmt.
///
bool RAD_DeploymentViewHandleMouseMotion(RAD_DeploymentView_t *deployment_view, const SDL_MouseMotionEvent *motion);

///
/// Der Spieler hat das Feld "tile" angeklickt, NULL fuer keins. Ist eine
/// Einheit gewaehlt und darf sie dorthin (RAD_ControlDeployRejection), geht das
/// Kommando hinaus, und die Liste schliesst sich; sonst nur ins Log.
///
void RAD_DeploymentViewOnTileSelected(RAD_DeploymentView_t *deployment_view, const RAD_ClientTile_t *tile);

///
/// Zeichnet Knopf und, wenn offen, die Liste mit "renderer". Einmal je Frame
/// zu rufen.
///
void RAD_UpdateDeploymentView(RAD_DeploymentView_t *deployment_view, SDL_Renderer *renderer);

///
/// Zeichnet die Markierung der Aufstellzone mit "renderer", solange eine
/// Einheit gewaehlt ist; sonst nichts. Einmal je Frame zu rufen, nach der Karte
/// und vor allem, was darueber liegen soll.
///
void RAD_UpdateDeploymentViewOverlay(RAD_DeploymentView_t *deployment_view, SDL_Renderer *renderer);

#endif
