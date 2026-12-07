#ifndef __RAD_VIEW_HOME_EDGES_H__
#define __RAD_VIEW_HOME_EDGES_H__

#include <radish/model/world.h>
#include <radish/view/rendering/iso_map.h>

///
/// Traegt zur Orientierung die Kante der Welt, an der der Spieler "player" zu
/// Hause ist (RAD_ControlHomeEdge), in seiner Farbe (RAD_IsoPlayerColor) in
/// "map" ein: auf jedem Feld der Randspalte, ueber die ganze Hoehe der Welt
/// (RAD_IsoMapAddEdge). Einmal zu rufen, sobald seine Aufstellzone bekannt ist;
/// danach bleibt die Kante. Ohne Aufstellzone am Rand oder ohne Farbe nichts.
///
void RAD_AddHomeEdge(RAD_IsoMap_t *map, const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t player);

#endif
