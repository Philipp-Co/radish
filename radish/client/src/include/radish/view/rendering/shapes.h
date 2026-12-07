#ifndef __RAD_VIEW_RENDERING_SHAPES_H__
#define __RAD_VIEW_RENDERING_SHAPES_H__

#include <SDL2/SDL.h>
#include <stdint.h>
#include <radish/view/rendering/iso_map.h>

///
/// Markierungen auf der Karte: gefuellte Rauten in Groesse eines Feldes und
/// Parallelogramme, ohne Textur, je ein Aufruf von SDL_RenderGeometry. Ohne Textur nimmt
/// SDL_RenderGeometry den Blend-Modus des Renderers; den setzt der Aufrufer.
///

///
/// Zeichnet eine gefuellte Raute in Groesse eines Feldes
/// (RAD_ISO_TILE_WIDTH x RAD_ISO_TILE_HEIGHT) um (center_x, center_y).
///
void RAD_RenderFillIsoTile(SDL_Renderer *renderer, float center_x, float center_y, SDL_Color color);

///
/// Markiert das Feld (x, y) in "color" (RAD_RenderFillIsoTile), wenn "map" es
/// zeichnet (RAD_IsoMapTileScreenCenter); sonst nichts.
///
void RAD_RenderMarkIsoTile(SDL_Renderer *renderer, const RAD_IsoMap_t *map, int32_t x, int32_t y, SDL_Color color);

///
/// Zeichnet das gefuellte Parallelogramm mit der Ecke "corner" und den Seiten
/// "edge" und "side": corner, corner + edge, corner + edge + side, corner + side.
///
void RAD_RenderFillParallelogram(SDL_Renderer *renderer, SDL_FPoint corner, SDL_FPoint edge, SDL_FPoint side,
                                 SDL_Color color);

#endif
