#ifndef __RAD_CONTROL_MOVEMENT_REACH_H__
#define __RAD_CONTROL_MOVEMENT_REACH_H__

#include <stdbool.h>
#include <stdint.h>
#include <radish/io/net_types.h>
#include <radish/model/world.h>

///
/// Wohin eine ziehende Einheit vom Ende ihres Weges aus noch darf: ob ein Feld
/// als naechster Schritt an den Weg darf (RAD_ControlMovementStepRejection) und
/// welche Felder sie noch erreicht (RAD_ControlMovementReach) -- beides nach
/// denselben Regeln, wie der Server sie anlegt: Schritt fuer Schritt zu einem
/// waagerechten oder senkrechten Nachbarn, nur auf bekannte, freie und begehbare
/// Felder (control/terrain.h), die noch nicht im Weg sind, mit ihren Kosten im
/// verbleibenden Budget und hoechstens bis RAD_NET_PATH_MAX_STEPS Felder.
///

///
/// Wie weit die Suche hoechstens reicht, in Feldern um das Ende des Weges: mehr
/// Schritte als RAD_NET_PATH_MAX_STEPS - 1 hat kein Weg, und jeder kostet
/// wenigstens 1.
///
#define RAD_CONTROL_MOVEMENT_REACH_RADIUS (RAD_NET_PATH_MAX_STEPS - 1)
#define RAD_CONTROL_MOVEMENT_REACH_SIDE (2 * RAD_CONTROL_MOVEMENT_REACH_RADIUS + 1)

///
/// Das Ergebnis von RAD_ControlMovementReach; gelesen nur ueber
/// RAD_ControlMovementReachContains.
///
typedef struct
{
    int32_t origin_x;
    int32_t origin_y;
    int32_t cost[RAD_CONTROL_MOVEMENT_REACH_SIDE][RAD_CONTROL_MOVEMENT_REACH_SIDE];
} RAD_ControlMovementReach_t;

///
/// Warum "tile" nicht als naechster Schritt an "path" darf, wenn der Einheit
/// noch "budget" Bewegungsreichweite bleibt, z.B. "besetzt"; NULL, wenn es darf.
/// Ein statischer Text: nicht freigeben. "path" hat wenigstens ein Feld, "tile"
/// ist nicht NULL.
///
const char* RAD_ControlMovementStepRejection(const RAD_NetPath_t *path, int32_t budget, const RAD_ClientTile_t *tile);

///
/// Rechnet in "reach", welche Felder die Einheit am Ende von "path" in "world"
/// mit "budget" verbleibender Bewegungsreichweite noch erreicht. Kosten und
/// Schritte gelten beide: ein Feld zaehlt, wenn ein Weg dorthin in beide
/// Grenzen passt. Ein leerer Weg erreicht nichts.
///
void RAD_ControlMovementReach(const RAD_ClientWorld_t *world, const RAD_NetPath_t *path, int32_t budget,
                              RAD_ControlMovementReach_t *reach);

///
/// Ob die Einheit das Feld (x, y) erreicht. Das Ende des Weges selbst zaehlt
/// nicht.
///
bool RAD_ControlMovementReachContains(const RAD_ControlMovementReach_t *reach, int32_t x, int32_t y);

#endif
