#ifndef __RAD_CONTROL_DEPLOY_TARGET_H__
#define __RAD_CONTROL_DEPLOY_TARGET_H__

#include <stdbool.h>
#include <stdint.h>
#include <radish/model/world.h>

///
/// Ob und wohin sich eine Einheit aus der Reserve aufstellen laesst. Markierung
/// und Bestaetigung fragen beide hier, so schickt die Ansicht genau, was sie
/// als annehmbar markiert (view/deployment_view.h).
///

///
/// Ob der Spieler "own" gerade eine Einheit aus seiner Reserve aufstellen darf:
/// er ist am Zug, das Spiel laeuft noch, und seine Reserve hat Einheiten. false
/// fuer RAD_CLIENT_PLAYER_NONE.
///
bool RAD_ControlMayDeploy(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own);

///
/// Die Mitte der Aufstellzone von "own" als Gitterpunkt (view/rendering/iso_map.h,
/// RAD_IsoMapGridScreen): halbe Felder, wenn die Zone eine gerade Zahl von
/// Feldern breit oder hoch ist. false, solange die Zone unbekannt ist; dann
/// bleiben "grid_x" und "grid_y" unberuehrt.
///
bool RAD_ControlDeployZoneCenter(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own, float *grid_x, float *grid_y);

///
/// Warum der Server ein Deployment des Spielers "own" auf (x, y) in "world"
/// ablehnen wuerde; NULL, wenn er es annimmt. Dieselben Gruende in derselben
/// Reihenfolge wie im Spiel (RAD_GameCheckDeployUnit), soweit sie am Feld
/// haengen:
///
///   - ausserhalb der Aufstellzone von "own" (RAD_ClientWorldInDeployZone),
///     auch fuer eine NULL-Welt oder RAD_CLIENT_PLAYER_NONE
///   - ein Feld, das der Client nicht kennt
///   - kein Gelaende
///   - unbegehbar (control/terrain.h)
///   - schon besetzt
///
/// Ein statischer Text: nicht freigeben.
///
const char* RAD_ControlDeployRejection(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own, int32_t x, int32_t y);

#endif
