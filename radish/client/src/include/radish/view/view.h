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
/// UnitInfoView (view/unit_info_view.h), genau eine ContextMenuView
/// (view/context_menu/context_menu_view.h), genau eine DeploymentView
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
/// **Die ContextMenuView bekommt jeden Linksklick auf die Karte** als
/// Feldauswahl (RAD_ContextMenuViewOnTileSelected) -- ausser, die DeploymentView
/// ist offen, dann geht er an die (siehe unten); ob sie sich oeffnet oder
/// schliesst, entscheidet ihre Zustandsmaschine
/// (view/context_menu/context_menu_state_machine.h). Oeffnet sie sich, setzt
/// die RootView sie mittig ueber das angeklickte Feld, samt Kamera. Sie liegt
/// ueber allen anderen Views; anfangs ist sie geschlossen. Ihr Ring ist
/// durchscheinend, damit die Karte darunter zu sehen bleibt.
///
/// **Ihre Eintraege haengen vom angeklickten Feld ab**: unten links immer
/// einer zum Schliessen; oben rechts auf einem Feld mit einer eigenen
/// Einheit zwei, Move und Attack -- soweit sie in diesem Zug noch ziehen bzw.
/// angreifen darf --, mit einer fremden keiner. Ein freies Feld oeffnet sie
/// nicht. Der zum Schliessen blendet sie aus. Move auf einer eigenen Einheit blendet sie aus:
/// jeder Linksklick auf die Karte ist dann ein Schritt auf dem Weg der
/// Einheit, soweit ihre Reichweite die Kosten der Felder traegt -- ein Klick
/// auf die Einheit selbst bricht ab und oeffnet sie dort wieder --, ein
/// zweiter Klick auf das letzte Feld schliesst ihn ab, und sie
/// oeffnet sich ueber diesem Feld; ein Klick auf Move schickt den Zug an den
/// Server (control/move_unit.h), Schliessen verwirft ihn. Attack auf einer
/// eigenen Einheit blendet sie ebenso aus: der naechste Linksklick auf ein
/// Feld in Reichweite ihrer Waffen ist das Ziel -- ein Klick auf die Einheit
/// selbst bricht ab und oeffnet sie dort wieder --, sie oeffnet sich darueber,
/// und ein Klick auf Attack schickt den Angriff an den Server
/// (control/attack_unit.h).
///
/// **Die IsoMapView nimmt die ganze Zeichenflaeche ein**
/// (SDL_GetWindowSizeInPixels). **Die UnitInfoView liegt am unteren rechten
/// Rand** darueber, so hoch wie ihr Inhalt: genau 200 Pixel breit und
/// hoechstens so hoch wie die ganze Zeichenflaeche. Ist die Zeichenflaeche
/// schmaler als 400 Pixel, tritt die halbe Breite an die Stelle der 200 Pixel. Die Grenzen stehen mit RAD_CreateView fest -- das Fenster ist
/// nicht veraenderbar.
///
/// **Die DeploymentView liegt unten links**: ein runder Knopf mit 48 Pixeln
/// Radius, 16 Pixel vom Rand, darueber ihre Liste, 200 Pixel breit (hoechstens
/// so breit wie die Zeichenflaeche) und ein Drittel so hoch. Ein Klick auf den
/// Knopf oeffnet die Liste mit der Reserve des eigenen Spielers -- und schliesst
/// die ContextMenuView --, eine gewaehlte Einheit markiert die Aufstellzone,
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
/// der ContextMenuView ausgewaehlt ist, spielt keine Rolle. **Sie zeigt die
/// Einheit auf diesem Feld** und folgt ihr, solange sie dort steht: die
/// RootView beobachtet sie (model/unit.h) und fuellt die UnitInfoView neu, wenn
/// sie sich aendert.
///
/// **Sie haelt die Kamera-Steuerung** (view/camera_control.h) fuer die Iso-Map
/// und gibt ihr in RAD_UpdateView jedes SDL-Ereignis zuerst: die rechte
/// Maustaste verschiebt die Kamera. Die Tastatur wertet sie nicht aus; SDL
/// meldet dafuer im Browser gar nicht erst Listener an. **Danach gehen Maustasten an die
/// ContextMenuView**, solange sie zu sehen ist (RAD_ContextMenuViewHandleMouseButton);
/// trifft eine einen ihrer Eintraege, ist sie damit erledigt. Danach an die
/// DeploymentView (RAD_DeploymentViewHandleMouseButton) und die EndTurnView
/// (RAD_EndTurnViewHandleMouseButton); was ihre Flaechen trifft, ist damit
/// ebenso erledigt. **Das Loslassen
/// der linken Maustaste waehlt sonst das Feld darunter aus** -- fuer die
/// DeploymentView oder die ContextMenuView, siehe oben. **Die Mausbewegung geht
/// an die EndTurnView** fuer ihr Mouse-Over (RAD_EndTurnViewHandleMouseMotion),
/// **an die DeploymentView** -- nimmt ihre Liste sie, endet sie dort --, **an
/// die ContextMenuView**, solange sie zu sehen ist, **und an die IsoMapView**
/// (RAD_IsoMapViewHandleMouseMotion), auch waehrend die Kamera gezogen wird.
/// Verlaesst die Maus das Fenster, vergisst die EndTurnView ihr Mouse-Over
/// (RAD_EndTurnViewHandleMouseLeave). Alle uebrigen Ereignisse verwirft sie
/// vorerst.
///
/// **Den Frame zeichnet sie selbst**: leeren, die IsoMapView, darauf die
/// Markierungen der ContextMenuView -- Weg und erreichbare Felder einer
/// ziehenden, die Reichweite einer angreifenden Einheit
/// (RAD_UpdateContextMenuViewOverlay) -- und die Aufstellzone der DeploymentView
/// (RAD_UpdateDeploymentViewOverlay), die UnitInfoView, wenn sichtbar, die
/// EndTurnView, die DeploymentView, die ContextMenuView, die DebugView,
/// anzeigen.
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
/// "session" (io/net_session.h): die RootView liest daraus die eigene
/// Spieler-Id, ihre ContextMenuView schickt darueber Move- und Attack-, ihre
/// DeploymentView Deploy-Kommandos, ihre EndTurnView das Abgeben. Und "world":
/// die IsoMapView beobachtet sie (view/iso_map_view.h), die DeploymentView
/// holt daraus Reserve und Aufstellzone des eigenen Spielers, die EndTurnView
/// liest daraus, wer dran ist. Und "focus": die
/// IsoMapView schreibt ihn, und die RootView
/// liest ihn jeden Frame fuer die UnitInfoView und bei einem Linksklick, um
/// die ContextMenuView ueber das angeklickte Feld zu setzen.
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
/// Gibt alle anstehenden SDL-Ereignisse an Kamera-Steuerung, ContextMenuView
/// und IsoMapView, verwirft den Rest und zeichnet danach den Frame. Einmal je
/// Frame zu rufen.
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
