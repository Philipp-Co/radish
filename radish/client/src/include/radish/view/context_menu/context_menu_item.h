#ifndef __RAD_VIEW_CONTEXT_MENU_CONTEXT_MENU_ITEM_H__
#define __RAD_VIEW_CONTEXT_MENU_CONTEXT_MENU_ITEM_H__

#include <SDL2/SDL.h>
#include <stdbool.h>
#include <stdint.h>

///
/// Ein runder Knopf -- der der DeploymentView (view/deployment_view.h), der zum
/// Abbrechen eines Kommandos (view/unit_cancel_button.h) und die Symbole der
/// UnitStatusView (view/unit_status_view.h): ein schwarzer Kreis mit
/// Mittelpunkt und Radius, darin das Symbol seiner Aktion -- ein Kreuz fuer
/// CLOSE, ein Pfeil auf eine Linie fuer DEPLOY, ein Doppel-Chevron fuer MOVE,
/// ein Fadenkreuz fuer ATTACK, ein Anker fuer PREPARED, ohne Aktion keines.
///
/// **Wo er steht, bestimmt, wer ihn haelt** (RAD_ContextMenuItemSetCenter).
///
/// **Maus-Ereignisse bekommt er von dem, der ihn haelt**, in
/// Fensterkoordinaten, wie SDL sie liefert. Er merkt sich, ob die Maus ueber
/// ihm ist -- dann ist sein Kreis oliv wie ein Button im Frontend unter der
/// Maus --, und schreibt Wechsel und Klicks ins Log. Sein Symbol hat die Farbe
/// der Schrift im Frontend (--heading), sein Rand einen Rahmen wie ein Button
/// dort (--button-hover).
///
/// **Was ein Klick bewirkt, sagt seine Aktion** (RAD_ContextMenuItemAction_t,
/// RAD_ContextMenuItemSetAction); ausfuehren tut sie, wer ihn haelt.
/// Anfangs hat er keine.
///
/// **Den Renderer haelt er nicht selbst**, er bekommt ihn bei jedem Update
/// (view/view.h).
///

///
/// Der Eintrag selbst: nur ein Name. Was er haelt, steht in
/// view/context_menu/context_menu_item.c.
///
typedef struct RAD_ContextMenuItem RAD_ContextMenuItem_t;

///
/// Was geschieht, wenn der Eintrag angeklickt wird -- die linke Maustaste
/// ueber ihm losgelassen.
///
typedef enum
{
    /// Nichts.
    RAD_CONTEXT_MENU_ITEM_ACTION_NONE = 0,
    /// Abbrechen (view/unit_cancel_button.h).
    RAD_CONTEXT_MENU_ITEM_ACTION_CLOSE,
    /// Eine Einheit aus der Reserve aufstellen (view/deployment_view.h).
    RAD_CONTEXT_MENU_ITEM_ACTION_DEPLOY,
    /// Die Einheit auf dem ausgewaehlten Feld soll ziehen. Vorerst nur ein
    /// Eintrag im Log.
    RAD_CONTEXT_MENU_ITEM_ACTION_MOVE,
    /// Die Einheit auf dem ausgewaehlten Feld soll angreifen. Vorerst nur ein
    /// Eintrag im Log.
    RAD_CONTEXT_MENU_ITEM_ACTION_ATTACK,
    /// Kein Klick, nur das Symbol: die Einheit ist vorbereitet
    /// (view/unit_status_view.h).
    RAD_CONTEXT_MENU_ITEM_ACTION_PREPARED
} RAD_ContextMenuItemAction_t;

///
/// Legt einen Eintrag am Winkel "angle" in Grad (0 oben, im Uhrzeigersinn)
/// mit dem Radius "radius" in Pixeln an, mit dem Mittelpunkt bei (0, 0), die
/// Maus nicht ueber ihm, ohne Aktion -- also noch ohne Symbol; NULL, wenn kein
/// Speicher da ist. RAD_DestroyContextMenuItem nullt den Zeiger des Aufrufers.
///
RAD_ContextMenuItem_t* RAD_CreateContextMenuItem(float angle, int32_t radius);
void RAD_DestroyContextMenuItem(RAD_ContextMenuItem_t **item);

///
/// Sein Winkel auf dem Ring, in Grad, wie bei RAD_CreateContextMenuItem.
///
float RAD_ContextMenuItemAngle(const RAD_ContextMenuItem_t *item);

///
/// Setzt seinen Mittelpunkt, in Fensterkoordinaten.
///
void RAD_ContextMenuItemSetCenter(RAD_ContextMenuItem_t *item, float center_x, float center_y);

///
/// Wie gross er ist, als Bruchteil seines Radius aus RAD_CreateContextMenuItem:
/// 1 ganz, 0 ein Punkt; negativ zaehlt als 0. Sein Kreis, sein Symbol und
/// was er trifft (RAD_ContextMenuItemContains) wachsen und schrumpfen damit.
/// Anfangs 1.
///
void RAD_ContextMenuItemSetScale(RAD_ContextMenuItem_t *item, float scale);

///
/// Seine Aktion bei einem Klick, setzen und abfragen.
///
void RAD_ContextMenuItemSetAction(RAD_ContextMenuItem_t *item, RAD_ContextMenuItemAction_t action);
RAD_ContextMenuItemAction_t RAD_ContextMenuItemAction(const RAD_ContextMenuItem_t *item);


///
/// Ob der Punkt (x, y) in seinem Kreis liegt, Rand eingeschlossen -- so gross,
/// wie er gerade ist (RAD_ContextMenuItemSetScale).
///
bool RAD_ContextMenuItemContains(const RAD_ContextMenuItem_t *item, int32_t x, int32_t y);

///
/// Setzt (true) oder ruecksetzt (false), ob er hervorgehoben ist: dann ist
/// sein Kreis gold (#cca700) statt schwarz und sein Symbol schwarz, auch unter
/// der Maus.
/// Anfangs ist er es nicht.
///
void RAD_ContextMenuItemSetHighlighted(RAD_ContextMenuItem_t *item, bool highlighted);

///
/// Setzt (true) oder ruecksetzt (false), ob er gedaempft ist: dann haben Symbol
/// und Rahmen die halbe Helligkeit, wie ein gesperrter Button im Frontend, und
/// die Maus darueber faerbt ihn nicht. Hervorgehoben geht vor. Anfangs ist er
/// es nicht.
///
void RAD_ContextMenuItemSetDimmed(RAD_ContextMenuItem_t *item, bool dimmed);

///
/// Ob die Maus gerade ueber ihm ist (RAD_ContextMenuItemHandleMouseMotion).
///
bool RAD_ContextMenuItemIsHovered(const RAD_ContextMenuItem_t *item);

///
/// Wertet eine Mausbewegung aus: liegt der Zeiger in seinem Kreis, ist die
/// Maus ueber ihm, sonst nicht. Ein Wechsel geht ins Log.
///
void RAD_ContextMenuItemHandleMouseMotion(RAD_ContextMenuItem_t *item, const SDL_MouseMotionEvent *motion);

///
/// Wertet das Druecken oder Loslassen einer Maustaste aus. true, wenn es in
/// seinem Kreis liegt -- dann gehoert es ihm; geht ins Log. false sonst.
///
bool RAD_ContextMenuItemHandleMouseButton(RAD_ContextMenuItem_t *item, const SDL_MouseButtonEvent *button);

///
/// Zeichnet den Eintrag mit "renderer". Einmal je Frame zu rufen.
///
void RAD_UpdateContextMenuItem(RAD_ContextMenuItem_t *item, SDL_Renderer *renderer);

#endif
