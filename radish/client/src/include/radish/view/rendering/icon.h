#ifndef __RAD_VIEW_RENDERING_ICON_H__
#define __RAD_VIEW_RENDERING_ICON_H__

#include <SDL2/SDL.h>

///
/// @file icon.h
/// @brief Die Symbole des Clients und die runde Scheibe, auf der sie stehen.
///
/// Ein Symbol ist ein Piktogramm aus gefuellten Formen (view/rendering/shapes.h),
/// gemessen am Radius des Kreises, in den es passt: so waechst es mit ihm. Eine
/// Scheibe ist ein Kreis mit Rahmen und einem Symbol darin, in den Farben eines
/// Buttons im Frontend (view/theme.h).
///
/// @par Ein Bild, kein Knopf.
/// Hier steht nur, wie etwas aussieht. Ob die Maus darueber steht und was ein
/// Klick bewirkt, wertet aus, wer die Scheibe zeichnet -- er waehlt danach ihren
/// Stil (#RAD_IconDiscStyle_t). So zeigt dieselbe Scheibe einen Knopf
/// (view/deployment_view.h, view/unit_cancel_button.h, view/end_turn_view.h) wie
/// einen Zustand (view/unit_status_view.h).
///
/// @note Den Blend-Modus setzt der Aufrufer (view/rendering/shapes.h).
///

///
/// @brief Welches Piktogramm.
///
typedef enum
{
    RAD_ICON_CLOSE = 0, ///< Ein Kreuz: abbrechen.
    RAD_ICON_DEPLOY,    ///< Ein Pfeil nach unten auf eine Linie: eine Einheit absetzen.
    RAD_ICON_MOVE,      ///< Zwei Winkel nach rechts, ein Doppel-Chevron: ziehen.
    RAD_ICON_ATTACK,    ///< Ein Fadenkreuz: angreifen.
    RAD_ICON_PREPARED,  ///< Ein Anker: die Einheit hat sich eingerichtet.
    RAD_ICON_END_TURN   ///< Ein Dreieck nach rechts vor einem Strich: weiter, den Zug abgeben.
} RAD_Icon_t;

///
/// @brief Wie eine Scheibe aussieht -- wie ein Button im Frontend.
///
typedef enum
{
    /// Schwarz (--button-bg), das Symbol in der Farbe der Schrift (--heading),
    /// der Rahmen in --button-hover.
    RAD_ICON_DISC_NORMAL = 0,

    /// Unter der Maus (button:hover): oliv (--button-hover). Der Rahmen
    /// verschwindet im gleichfarbigen Grund.
    RAD_ICON_DISC_HOVERED,

    /// Hervorgehoben: gold (--tile-hover), das Symbol schwarz, damit es darauf zu
    /// sehen ist.
    RAD_ICON_DISC_HIGHLIGHTED,

    /// Gedaempft: Symbol und Rahmen in halber Helligkeit, wie ein gesperrter
    /// Button.
    RAD_ICON_DISC_DIMMED
} RAD_IconDiscStyle_t;

///
/// @brief Zeichnet ein Symbol.
///
/// @param[in] renderer Der Renderer, auf den gezeichnet wird.
/// @param[in] icon     Welches Symbol.
/// @param[in] center_x Sein Mittelpunkt, waagerecht, in Fensterpixeln.
/// @param[in] center_y Sein Mittelpunkt, senkrecht, in Fensterpixeln.
/// @param[in] radius   Der Kreis, in den es passt, in Pixeln. Seine Striche
///                     werden mit ihm breiter.
/// @param[in] color    Seine Farbe.
///
void RAD_RenderIcon(SDL_Renderer *renderer, RAD_Icon_t icon, float center_x, float center_y, float radius,
                    SDL_Color color);

///
/// @brief Zeichnet eine Scheibe mit Rahmen und Symbol.
///
/// Der Rahmen ist 2 Pixel breit und liegt innen am Rand, damit die Scheibe
/// nicht waechst.
///
/// @param[in] renderer Der Renderer, auf den gezeichnet wird.
/// @param[in] icon     Das Symbol darin (RAD_RenderIcon()).
/// @param[in] center_x Ihr Mittelpunkt, waagerecht, in Fensterpixeln.
/// @param[in] center_y Ihr Mittelpunkt, senkrecht, in Fensterpixeln.
/// @param[in] radius   Ihr Radius, in Pixeln; das Symbol passt in denselben Kreis.
/// @param[in] style    Wie sie aussieht.
///
void RAD_RenderIconDisc(SDL_Renderer *renderer, RAD_Icon_t icon, float center_x, float center_y, float radius,
                        RAD_IconDiscStyle_t style);

#endif
