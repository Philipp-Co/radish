#ifndef __RAD_CONTROL_MOVEMENT_REACH_H__
#define __RAD_CONTROL_MOVEMENT_REACH_H__

#include <stdbool.h>
#include <stdint.h>
#include <radish/io/net_types.h>
#include <radish/model/unit.h>
#include <radish/model/world.h>

///
/// Wohin eine ziehende Einheit vom Ende ihres Weges aus noch darf: welche Felder
/// sie erreicht (RAD_ControlMovementReach) und auf welchem Weg sie am
/// guenstigsten zu einem davon kommt (RAD_ControlMovementExtendTo) -- beides
/// nach denselben Regeln, wie der Server sie anlegt: Schritt fuer Schritt zu
/// einem waagerechten oder senkrechten Nachbarn, nur auf bekannte, freie und
/// begehbare Felder (control/terrain.h), die noch nicht im Weg sind, mit ihren
/// Kosten im verbleibenden Budget und hoechstens bis RAD_NET_PATH_MAX_STEPS
/// Felder.
///

///
/// Wie viele Schritte ein Weg hoechstens noch bekommt, und damit, wie weit die
/// Suche reicht, in Feldern um das Ende des Weges: jeder Schritt kostet
/// wenigstens 1.
///
#define RAD_CONTROL_MOVEMENT_REACH_LAYERS (RAD_NET_PATH_MAX_STEPS - 1)
#define RAD_CONTROL_MOVEMENT_REACH_RADIUS RAD_CONTROL_MOVEMENT_REACH_LAYERS
#define RAD_CONTROL_MOVEMENT_REACH_SIDE (2 * RAD_CONTROL_MOVEMENT_REACH_RADIUS + 1)

///
/// Das Ergebnis von RAD_ControlMovementReach; gelesen nur ueber
/// RAD_ControlMovementReachContains. "via" haelt je Schritt fest, von welchem
/// Nachbarn aus ein Feld erreicht wurde -- daraus folgt der Weg dorthin.
///
typedef struct
{
    int32_t origin_x;
    int32_t origin_y;
    int32_t layers;
    int32_t cost[RAD_CONTROL_MOVEMENT_REACH_SIDE][RAD_CONTROL_MOVEMENT_REACH_SIDE];
    uint8_t via[RAD_CONTROL_MOVEMENT_REACH_LAYERS][RAD_CONTROL_MOVEMENT_REACH_SIDE][RAD_CONTROL_MOVEMENT_REACH_SIDE];
} RAD_ControlMovementReach_t;

///
/// Ob "unit" jetzt ziehen darf: sie gehoert "own", der ist am Zug, das Spiel
/// laeuft noch (control/turn.h), und sie ist in diesem Zug weder aufgestellt
/// worden noch schon gezogen. false fuer NULL.
///
bool RAD_ControlMayMove(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own, const RAD_ClientUnit_t *unit);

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

///
/// Haengt an "path" den guenstigsten Weg zum Feld (x, y) an, den die Einheit
/// mit "budget" verbleibender Bewegungsreichweite gehen kann
/// (RAD_ControlMovementReach), und schreibt seine Kosten nach "cost". Kosten
/// gleich, dann der mit weniger Schritten. false, wenn sie (x, y) nicht
/// erreicht -- dann bleiben "path" und "cost", wie sie sind.
///
bool RAD_ControlMovementExtendTo(const RAD_ClientWorld_t *world, RAD_NetPath_t *path, int32_t budget,
                                 int32_t x, int32_t y, int32_t *cost);

#endif
