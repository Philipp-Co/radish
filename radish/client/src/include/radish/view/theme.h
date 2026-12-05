#ifndef __RAD_VIEW_THEME_H__
#define __RAD_VIEW_THEME_H__

#include <SDL2/SDL.h>

///
/// Die Farben des Frontends (radish/frontend/src/styles.css, :root) fuer die
/// Views des Clients, damit Spiel und Seite aussehen wie aus einem Guss. Die
/// Namen folgen den CSS-Variablen; wer dort eine Farbe aendert, aendert sie hier
/// mit.
///
/// **Gedaempft** ("_DIMMED") heisst: wie ein gesperrter Button im Frontend
/// (opacity: 0.5), auf schwarzem Grund schon eingerechnet.
///
#define RAD_THEME_BG ((SDL_Color){ 0x00, 0x00, 0x00, 255 })                   // --bg
#define RAD_THEME_BG_ELEVATED ((SDL_Color){ 0x33, 0x2f, 0x1f, 255 })          // --bg-elevated
#define RAD_THEME_HEADING ((SDL_Color){ 0xcc, 0xa3, 0x00, 255 })              // --heading
#define RAD_THEME_TEXT ((SDL_Color){ 0x99, 0x81, 0x1f, 255 })                 // --text
#define RAD_THEME_TILE_HOVER ((SDL_Color){ 0xcc, 0xa7, 0x00, 255 })           // --tile-hover
#define RAD_THEME_BUTTON_BG ((SDL_Color){ 0x00, 0x00, 0x00, 255 })            // --button-bg
#define RAD_THEME_BUTTON_HOVER ((SDL_Color){ 0x66, 0x5b, 0x29, 255 })         // --button-hover
#define RAD_THEME_HEADING_DIMMED ((SDL_Color){ 0x66, 0x52, 0x00, 255 })       // --heading, gedaempft
#define RAD_THEME_BUTTON_HOVER_DIMMED ((SDL_Color){ 0x33, 0x2e, 0x15, 255 })  // --button-hover, gedaempft

///
/// Wie dick ein Rahmen ist, in Pixeln (RAD_ThemeDrawFrame).
///
#define RAD_THEME_BORDER 2

///
/// Setzt die Zeichenfarbe von "renderer" auf "color".
///
void RAD_ThemeSetDrawColor(SDL_Renderer *renderer, SDL_Color color);

///
/// Zeichnet einen Rahmen von RAD_THEME_BORDER Pixeln in "color" innen an "area"
/// -- wie der eines Buttons im Frontend, nur eckig. Die Zeichenfarbe von
/// "renderer" ist danach "color".
///
void RAD_ThemeDrawFrame(SDL_Renderer *renderer, const SDL_Rect *area, SDL_Color color);

#endif
