#ifndef __RAD_CONTROL_HOME_EDGE_H__
#define __RAD_CONTROL_HOME_EDGE_H__

#include <stdbool.h>
#include <stdint.h>
#include <radish/model/world.h>

///
/// An welcher Kante der Welt "player" zu Hause ist: an der, an die seine
/// Aufstellzone stoesst -- der Server legt sie an den West- oder den Ostrand,
/// ueber die ganze Hoehe (RAD_GameDeployZone). In "grid_x" kommt die Lage der
/// Kante in Gitterkoordinaten: 0 fuer den Westrand, die Breite der Welt fuer den
/// Ostrand. false, solange seine Zone unbekannt ist oder sie an keinen der
/// beiden Raender stoesst; dann bleibt "grid_x" unberuehrt.
///
bool RAD_ControlHomeEdge(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t player, int32_t *grid_x);

#endif
