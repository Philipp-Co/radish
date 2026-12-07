#ifndef __RAD_VIEW_VIEW_H__
#define __RAD_VIEW_VIEW_H__

#include <SDL2/SDL.h>
#include <radish/view/rendering/font.h>
#include <stdbool.h>
#include <stdint.h>
#include <radish/model/world.h>
#include <radish/view/focus.h>
#include <radish/view/rendering/iso_map.h>
#include <radish/io/net_session.h>

///
/// view/ -- die grafischen Komponenten. RAD_RootView_t ist ihre Grundlage, die
/// RootView: sie initialisiert SDL, haelt Fenster, Renderer und Schriften
/// Schrift, genau eine IsoMapView (view/iso_map_view.h), genau eine
/// UnitInfoView (view/unit_info_view.h), genau eine MoveView
/// (view/move_view.h), genau eine AttackView (view/attack_view.h), genau eine
/// UnitStatusView (view/unit_status_view.h),
/// genau eine DeploymentView
/// (view/deployment_view.h), genau eine EndTurnView (view/end_turn_view.h) und
/// genau eine DebugView (view/debug/debug_view.h).
///
/// **Die DebugView liegt in der linken oberen Ecke**, 200 Pixel breit
/// (hoechstens so breit wie die Zeichenflaeche), so hoch wie ihr Inhalt, und
/// ueber allen anderen Views. Nur die RootView greift auf sie zu: sie misst die
/// Frames je Sekunde und die Dauer jedes RAD_UpdateView selbst und gibt ihr
/// einmal je Sekunde die Durchschnitte ("avg fps", "avg update"); die laengste
/// Dauer ("max update") gleich, wenn sie steigt -- seit 5 Sekunden nach dem
/// Anlegen, die langsamen ersten Frames zaehlen nicht mit.
///
/// **Jeder Linksklick auf die Karte ist eine Feldauswahl**: fuer die
/// DeploymentView, solange sie offen ist (siehe unten), sonst fuer die
/// AttackView, solange sie eine Einheit gewaehlt hat, sonst fuer die MoveView
/// (RAD_MoveViewOnTileSelected). Ein Klick auf eine eigene Einheit, die ziehen
/// darf, waehlt sie aus und markiert, wohin sie kommt; jeder weitere Klick auf
/// ein erreichbares Feld haengt den guenstigsten Weg dorthin an, ein Klick auf
/// das Ende des Weges schickt den Zug an den Server (control/move_unit.h), ein
/// Klick auf den runden Knopf mit dem X ueber der Einheit -- oder auf die
/// Einheit selbst -- bricht ab.
///
/// **Ein Rechtsklick ohne Ziehen auf eine eigene Einheit beginnt einen Angriff**
/// (RAD_AttackViewStart), wenn sie angreifen darf: die Felder, die sie treffen
/// kann, werden rot, und der naechste Linksklick auf eine gegnerische Einheit
/// darin schickt den Angriff an den Server (control/attack_unit.h). Das X oder
/// ein Klick auf die Einheit bricht ab. Ein Zug, der gerade zusammengeklickt
/// wird, ist dann verworfen, eine offene DeploymentView geschlossen.
///
/// **Die IsoMapView nimmt die ganze Zeichenflaeche ein**
/// (SDL_GetWindowSizeInPixels). **Die UnitInfoView liegt am unteren rechten
/// Rand** darueber, so hoch wie ihr Inhalt: genau 200 Pixel breit und
/// hoechstens so hoch wie die ganze Zeichenflaeche. Ist die Zeichenflaeche
/// schmaler als 400 Pixel, tritt die halbe Breite an die Stelle der 200 Pixel. Die Grenzen stehen mit RAD_CreateView fest -- das Fenster ist
/// nicht veraenderbar.
///
/// **Jede eigene Einheit traegt vorn auf ihrem Feld eine Reihe aus drei
/// Symbolen** (UnitStatusView): ob sie ziehen und angreifen darf und ob sie
/// vorbereitet ist -- golden ja, gedaempft nein.
///
/// **Die DeploymentView liegt unten links**: ein runder Knopf mit 48 Pixeln
/// Radius, 16 Pixel vom Rand, darueber ihre Liste, 200 Pixel breit (hoechstens
/// so breit wie die Zeichenflaeche) und ein Drittel so hoch. Ein Klick auf den
/// Knopf oeffnet die Liste mit der Reserve des eigenen Spielers -- und verwirft
/// Zug und Angriff, die gerade ausgewaehlt werden --, eine gewaehlte Einheit
/// markiert die Aufstellzone,
/// und der naechste Linksklick auf ein markiertes Feld schickt das Deploy an
/// den Server (control/deploy_unit.h). Ein zweiter Klick auf den Knopf bricht
/// ab.
///
/// **Die EndTurnView liegt unten mittig** darueber, 320
/// Pixel breit (hoechstens so breit wie die Zeichenflaeche) und 44 hoch. Sie ist
/// immer sichtbar: ein Knopf zum Abgeben des Zuges, der zeigt, wer dran ist.
///
/// **Die UnitInfoView ist nicht immer sichtbar** (RAD_ViewSetUnitInfoVisible).
/// An ihrer Stelle ist dann die IsoMapView zu sehen.
///
/// **Die UnitInfoView erscheint zudem nur, wenn der Mauszeiger ueber einem
/// Feld mit Einheit steht**: das Feld im Fokus (view/focus.h).
/// Steht nichts im Fokus, oder dort keine Einheit (mehr), ist
/// die UnitInfoView verschwunden -- auch wenn sie eingeschaltet ist. Was in
/// der MoveView ausgewaehlt ist, spielt keine Rolle. **Sie zeigt die
/// Einheit auf diesem Feld** und folgt ihr, solange sie dort steht: die
/// RootView beobachtet sie (model/unit.h) und fuellt die UnitInfoView neu, wenn
/// sie sich aendert.
///
/// **Die Kamera beginnt auf der Mitte der eigenen Aufstellzone**: meldet die
/// Welt die eigene Zone (deploy_zone_changed), stellt die RootView sie dorthin
/// (RAD_CameraControlCenterOn), soweit die Grenzen der Kamera es zulassen.
/// Danach fuehrt der Spieler sie selbst. Die eigene Spieler-Id muss dann schon
/// bekannt sein -- das Backend schickt sie gleich nach dem Verbindungsaufbau,
/// vor jeder Antwort des Servers.
///
/// **Sie haelt die Kamera-Steuerung** (view/camera_control.h) fuer die Iso-Map
/// und gibt ihr in RAD_UpdateView jedes SDL-Ereignis zuerst: die rechte
/// Maustaste verschiebt die Kamera; nur ein Rechtsklick ohne Ziehen kommt bei
/// der RootView an (siehe oben). Die Tastatur wertet sie nicht aus; SDL
/// meldet dafuer im Browser gar nicht erst Listener an. **Danach gehen Maustasten an die
/// DeploymentView** (RAD_DeploymentViewHandleMouseButton), **die EndTurnView**
/// (RAD_EndTurnViewHandleMouseButton) **und die Knoepfe zum Abbrechen von
/// MoveView und AttackView** (RAD_MoveViewHandleMouseButton,
/// RAD_AttackViewHandleMouseButton); was ihre Flaechen trifft, ist damit
/// erledigt. **Das Loslassen der linken Maustaste waehlt sonst das Feld
/// darunter aus** -- fuer die DeploymentView oder die MoveView, siehe oben.
/// **Die Mausbewegung geht an die EndTurnView** und die Knoepfe von MoveView und
/// AttackView fuer ihr Mouse-Over (RAD_EndTurnViewHandleMouseMotion,
/// RAD_MoveViewHandleMouseMotion, RAD_AttackViewHandleMouseMotion), **an die
/// DeploymentView** -- nimmt ihre
/// Liste sie, endet sie dort -- **und an die IsoMapView**
/// (RAD_IsoMapViewHandleMouseMotion), auch waehrend die Kamera gezogen wird.
/// Verlaesst die Maus das Fenster, vergisst die EndTurnView ihr Mouse-Over
/// (RAD_EndTurnViewHandleMouseLeave). Alle uebrigen Ereignisse verwirft sie
/// vorerst.
///
/// **Den Frame zeichnet sie selbst**: leeren, die IsoMapView, darauf die
/// Markierungen -- Weg und erreichbare Felder der MoveView
/// (RAD_UpdateMoveViewOverlay), die roten Felder der AttackView
/// (RAD_UpdateAttackViewOverlay), die Aufstellzone der DeploymentView
/// (RAD_UpdateDeploymentViewOverlay) --, die Symbole der UnitStatusView
/// (RAD_UpdateUnitStatusView), die Knoepfe zum Abbrechen von MoveView und
/// AttackView (RAD_UpdateMoveView, RAD_UpdateAttackView), die UnitInfoView, wenn sichtbar, die EndTurnView, die
/// DeploymentView, die DebugView, anzeigen.
///

///
/// Die Komponente selbst: nur ein Name. Was sie haelt, steht in view/view.c.
///
typedef struct RAD_RootView RAD_RootView_t;

///
/// Initialisiert SDL, oeffnet ein Fenster "title" mit width x height Pixeln
/// samt Renderer, laedt die Schrift "font_path" (view/rendering/font.h) in
/// "font_size" Pixeln und legt ihre Views an, alle sichtbar. Die
/// IsoMapView zeichnet "map", die Kamera-Steuerung verschiebt deren Kamera; die
/// Map gehoert dem Aufrufer und muss die RootView ueberleben. Ebenso
/// "session" (io/net_session.h): MoveView und DeploymentView lesen daraus die
/// eigene Spieler-Id und schicken darueber Move- bzw. Deploy-Kommandos, die
/// EndTurnView das Abgeben. Und "world": die IsoMapView beobachtet sie
/// (view/iso_map_view.h), MoveView und DeploymentView lesen daraus Einheiten,
/// Reserve und Aufstellzone, die EndTurnView, wer dran ist. Und "focus": die
/// IsoMapView schreibt ihn, und die RootView liest ihn jeden Frame fuer die
/// UnitInfoView und bei einem Linksklick als angeklicktes Feld.
///
/// NULL, wenn einer der Schritte scheitert -- was bis dahin angelegt war, ist
/// dann schon wieder abgebaut. RAD_DestroyView nullt den Zeiger des Aufrufers.
///
RAD_RootView_t* RAD_CreateView(
    const char *title,
    int32_t width,
    int32_t height,
    const char *font_path,
    int32_t font_size,
    RAD_IsoMap_t *map,
    RAD_IoNetSession_t *session,
    const RAD_ClientWorld_t *world,
    RAD_ClientFocus_t *focus
);
void RAD_DestroyView(RAD_RootView_t **view);

///
/// Gibt alle anstehenden SDL-Ereignisse an Kamera-Steuerung und Views (siehe
/// oben), verwirft den Rest und zeichnet danach den Frame. Einmal je Frame zu
/// rufen.
///
void RAD_UpdateView(RAD_RootView_t *view);

///
/// Ob sie gerade abspielt, was ein Ereignis vom Server ausgeloest hat -- solange,
/// sollte das naechste warten (io/net_inbox.h). Gefragt wird die IsoMapView
/// (RAD_IsoMapViewIsBusy); die uebrigen Views spielen nichts ab.
///
bool RAD_ViewIsBusy(const RAD_RootView_t *view);

///
/// Setzt (true) oder ruecksetzt (false), ob die UnitInfoView sichtbar ist. Sie
/// braucht dazu noch ein ausgewaehltes Feld mit Einheit (siehe oben).
///
void RAD_ViewSetUnitInfoVisible(RAD_RootView_t *view, bool visible);

///
/// Was zum Zeichnen gebraucht wird. Gehoert der Komponente: nicht freigeben, und
/// nach RAD_DestroyView nicht mehr benutzen.
///
SDL_Renderer* RAD_ViewRenderer(const RAD_RootView_t *view);
const RAD_Font_t* RAD_ViewFont(const RAD_RootView_t *view);

#endif
