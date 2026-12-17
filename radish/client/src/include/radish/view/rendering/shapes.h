#ifndef __RAD_VIEW_RENDERING_SHAPES_H__
#define __RAD_VIEW_RENDERING_SHAPES_H__

#include <SDL2/SDL.h>
#include <stdbool.h>
#include <stdint.h>
#include <radish/view/rendering/iso_map.h>

///
/// @file shapes.h
/// @brief Gefuellte Flaechen ohne Textur, je ein Aufruf von SDL_RenderGeometry.
///
/// Markierungen auf der Karte -- Rauten in Groesse eines Feldes und
/// Parallelogramme -- und die Formen, aus denen Scheiben und Symbole bestehen
/// (view/rendering/icon.h): Kreise, Ringe, Striche und Dreiecke. Alle
/// Koordinaten in Fensterpixeln.
///
/// @par Den Blend-Modus setzt der Aufrufer.
/// Ohne Textur nimmt SDL_RenderGeometry den Blend-Modus des Renderers.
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

///
/// @brief Zeichnet einen gefuellten Kreis.
///
/// Ein Faecher aus 32 Dreiecken um den Mittelpunkt: rund genug fuer Knoepfe und
/// Symbole.
///
/// @param[in] renderer Der Renderer, auf den gezeichnet wird.
/// @param[in] center_x Der Mittelpunkt, waagerecht.
/// @param[in] center_y Der Mittelpunkt, senkrecht.
/// @param[in] radius   Der Radius.
/// @param[in] color    Die Farbe.
///
void RAD_RenderFillDisc(SDL_Renderer *renderer, float center_x, float center_y, float radius, SDL_Color color);

///
/// @brief Zeichnet einen gefuellten Ring zwischen zwei Kreisen.
///
/// So fein unterteilt wie RAD_RenderFillDisc(). Ist @p inner_radius 0, ist es
/// ein Kreis.
///
/// @param[in] renderer     Der Renderer, auf den gezeichnet wird.
/// @param[in] center_x     Der Mittelpunkt, waagerecht.
/// @param[in] center_y     Der Mittelpunkt, senkrecht.
/// @param[in] inner_radius Der Radius des inneren Randes.
/// @param[in] outer_radius Der Radius des aeusseren Randes.
/// @param[in] color        Die Farbe.
///
void RAD_RenderFillRing(SDL_Renderer *renderer, float center_x, float center_y, float inner_radius, float outer_radius,
                        SDL_Color color);

///
/// @brief Zeichnet einen Strich mit gerade abgeschnittenen Enden.
///
/// @param[in] renderer Der Renderer, auf den gezeichnet wird.
/// @param[in] from     Wo er beginnt.
/// @param[in] to       Wo er endet. Gleich @p from: es wird nichts gezeichnet.
/// @param[in] width    Wie breit er ist, quer zu seiner Richtung.
/// @param[in] color    Die Farbe.
///
void RAD_RenderFillLine(SDL_Renderer *renderer, SDL_FPoint from, SDL_FPoint to, float width, SDL_Color color);

///
/// @brief Zeichnet ein gefuelltes Dreieck.
///
/// @param[in] renderer Der Renderer, auf den gezeichnet wird.
/// @param[in] corners  Seine drei Ecken, in beliebiger Reihenfolge.
/// @param[in] color    Die Farbe.
///
void RAD_RenderFillTriangle(SDL_Renderer *renderer, const SDL_FPoint corners[3], SDL_Color color);

///
/// @brief Ob ein Punkt in einem Kreis liegt, Rand eingeschlossen.
///
/// Der Treffertest zu RAD_RenderFillDisc(), etwa fuer einen runden Knopf.
///
/// @param[in] center_x Der Mittelpunkt des Kreises, waagerecht.
/// @param[in] center_y Der Mittelpunkt des Kreises, senkrecht.
/// @param[in] radius   Der Radius des Kreises.
/// @param[in] x        Der Punkt, waagerecht, etwa wie SDL ihn fuer die Maus liefert.
/// @param[in] y        Der Punkt, senkrecht.
///
/// @return true, wenn der Punkt im Kreis oder auf seinem Rand liegt.
///
bool RAD_CircleContains(float center_x, float center_y, float radius, int32_t x, int32_t y);

#endif
