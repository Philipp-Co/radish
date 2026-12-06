#ifndef __RAD_VIEW_HOME_EDGES_H__
#define __RAD_VIEW_HOME_EDGES_H__

#include <SDL2/SDL.h>
#include <radish/model/world.h>
#include <radish/view/rendering/iso_map.h>

///
/// Zeichnet zur Orientierung an der Kante der Welt, an der ein Spieler zu Hause
/// ist (RAD_ControlHomeEdge), ein Band in seiner Farbe (RAD_IsoPlayerColor) --
/// ueber die ganze Kante, aussen an ihr, auch wo die Karte noch im Nebel liegt.
/// Ohne bekannte Aufstellzone nichts. Einmal je Frame zu rufen, vor der Karte
/// "map": alles, was auf ihr steht, liegt dann ueber dem Band.
///
void RAD_RenderHomeEdges(SDL_Renderer *renderer, const RAD_IsoMap_t *map, const RAD_ClientWorld_t *world);

#endif
