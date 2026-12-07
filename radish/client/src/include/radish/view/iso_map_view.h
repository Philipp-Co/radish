#ifndef __RAD_VIEW_ISO_MAP_VIEW_H__
#define __RAD_VIEW_ISO_MAP_VIEW_H__

#include <SDL2/SDL.h>
#include <stdbool.h>
#include <stdint.h>
#include <radish/model/world.h>
#include <radish/view/focus.h>
#include <radish/view/rendering/iso_map.h>
#include <radish/io/net_session.h>

///
/// Ein rechteckiger Bereich im Fenster mit der Iso-Map (view/rendering/iso_map.h):
/// ein schwarzer Hintergrund, darueber die Karte, wie RAD_RenderIsoMap sie
/// zeichnet. Was ueber die Flaeche hinausgeht, wird abgeschnitten.
///
/// **Die Iso-Map gehoert ihr nicht.** Sie bekommt sie bei RAD_CreateIsoMapView;
/// bewegt wird deren Kamera von aussen (view/camera_control.h).
///
/// **Gefuellt wird die Iso-Map aus dem Model.** Die IsoMapView beobachtet die
/// Welt (model/world.h, model/events/observable.h) und traegt jedes neue und
/// jedes geaenderte Feld in die Iso-Map ein (RAD_IsoMapApplyTile), ein
/// verworfenes nimmt sie heraus. Weltgroesse und Reserven schreibt sie vorerst
/// nur ins Log.
///
/// **Einen bestaetigten Zug stellt sie selbst dar** ("unit_moved", danach
/// "changed" der beiden Felder): sie belegt die Figur der Einheit
/// (RAD_IsoEntity_t.busy) und schreibt ihre Werte, bis er durch ist -- die Figur
/// selbst gehoert weiter der Iso-Map. Eine UnitAnimation
/// (view/rendering/animations/unit_animation.h) laesst sie den Weg ablaufen und an jeder
/// Ecke auf der Stelle drehen; ist sie durch, kommt die Entitaet aufs Zielfeld.
/// Die Zeit dafuer liest sie selbst (SDL_GetTicks64).
///
/// **Die Blickrichtung der Figuren fuehrt sie selbst** (RAD_IsoEntity_t.facing),
/// das Spiel kennt keine: eine neu aufgestellte schaut zum Gegner, eine ziehende
/// dreht sich in die Richtung ihres Schrittes, und so bleibt sie danach stehen.
///
/// **Den Turm richtet sie auf Ziele** (RAD_IsoMapViewAim, RAD_IsoMapViewFire,
/// RAD_IsoMapViewReleaseAim): auf Anweisung des Aufrufers -- etwa, sobald der
/// Spieler ein Ziel gewaehlt hat -- und bei jedem Angriff, den die Welt meldet
/// ("unit_attacked"). Auch das kennt nur der Client (RAD_IsoEntity_t.aim_angle).
///
/// **Mit dem Schuss explodiert das Zielfeld** (RAD_IsoMapViewFire), wenn der
/// Angriff getroffen hat oder dem leeren Feld galt: sobald der
/// Turm auf dem Ziel steht, laeuft dort einmal eine Explosion durch
/// (view/rendering/iso_effect.h), zufaellig eine von mehreren
/// (RAD_IsoEffectRandomExplosion), im Bild fuer die Richtung, aus der der
/// Schuss kommt. Sie steht so lange als Effekt in der Iso-Map (RAD_IsoMapAddEffect).
///
/// **Die Folgen ihres Bildes spielt sie mit** (RAD_IsoEntity_t.sequence): MOVE,
/// solange eine Figur faehrt, FIRE, solange sie schiesst. Eine Figur, die der
/// Server als zerstoert meldet ("unit_destroyed"), behaelt sie als Wrack: mit
/// dem Schuss, der sie getroffen hat, zeigt sie DESTROYED, das letzte Bild
/// bleibt kurz stehen, dann verschwindet sie.
///
/// **Die Heimatkanten markiert sie** (view/home_edges.h): an der Kante der Welt,
/// an der ein Spieler zu Hause ist, ein Band in seiner Farbe auf den Randfeldern
/// -- zur Orientierung. Sie traegt es einmal in die Iso-Map ein, wenn die Welt
/// seine Aufstellzone meldet; dort liegt es ueber den Feldern und unter allem,
/// was auf ihnen steht.
///
/// An jedem neuen Feld und jeder neuen Reserve meldet sie sich selbst an;
/// RAD_DestroyIsoMapView meldet sie ueberall wieder ab.
///
/// **RAD_RenderIsoMap kennt die Flaeche nicht**: sie zeichnet in
/// Fensterkoordinaten, verschoben nur um die Kamera. Liegt die Flaeche nicht bei
/// (0, 0), verschiebt sich die Karte also nicht mit.
///
/// **Den Renderer haelt sie nicht selbst**, sie bekommt ihn bei jedem Update
/// (view/view.h).
///

///
/// Die Komponente selbst: nur ein Name. Was sie haelt, steht in view/iso_map_view.c.
///
typedef struct RAD_IsoMapView RAD_IsoMapView_t;

///
/// Legt eine IsoMapView mit der oberen linken Ecke bei (x, y) und width x height
/// Pixeln an, die "map" zeichnet, "world" beobachtet und "focus" schreibt
/// (RAD_IsoMapViewHandleMouseMotion); NULL, wenn kein Speicher da ist oder die
/// Welt keinen Beobachter mehr annimmt. "map", "world" und "focus" duerfen nicht
/// NULL sein und muessen die IsoMapView ueberleben, ebenso "session": aus ihr
/// kommt die eigene Spieler-Id, von der aus der Nebel liegt
/// (control/visibility.h). RAD_DestroyIsoMapView laesst
/// alle drei stehen -- "focus" auf nichts gesetzt -- und nullt den Zeiger des
/// Aufrufers.
///
/// Am besten, bevor etwas in der Welt steht -- sonst entgeht ihr, was schon da
/// ist.
///
RAD_IsoMapView_t* RAD_CreateIsoMapView(int32_t x, int32_t y, int32_t width, int32_t height, RAD_IsoMap_t *map,
                                       const RAD_ClientWorld_t *world, RAD_ClientFocus_t *focus,
                                       const RAD_IoNetSession_t *session);
void RAD_DestroyIsoMapView(RAD_IsoMapView_t **iso_map_view);

///
/// Zeichnet die IsoMapView mit "renderer". Einmal je Frame zu rufen.
///
void RAD_UpdateIsoMapView(RAD_IsoMapView_t *iso_map_view, SDL_Renderer *renderer);

///
/// Ob sie gerade abspielt, was ein Ereignis vom Server ausgeloest hat: einen
/// Zug, einen Schuss samt Zielen (RAD_IsoMapViewFire), eine Explosion, die
/// wartet oder laeuft, oder eine Zerstoerung. Ein Zielen ohne Schuss (RAD_IsoMapViewAim) zaehlt nicht
/// -- das ist die Vorschau, waehrend der Spieler ein Ziel waehlt.
///
/// Was durchgelaufen ist, raeumt erst RAD_UpdateIsoMapView ab; bis dahin zaehlt
/// es noch.
///
bool RAD_IsoMapViewIsBusy(const RAD_IsoMapView_t *iso_map_view);

///
/// Wertet eine Mausbewegung aus (view/view.h). Das Iso-Objekt unter dem Zeiger
/// wird zum Fokus der IsoMapView: sein "focus" wird gesetzt, es wird also
/// hervorgehoben gezeichnet (view/rendering/iso_object.h), das des vorigen
/// zurueckgesetzt. Das Feld der Welt dazu kommt in "focus" (view/focus.h). Ein
/// Wechsel geht zusaetzlich ins Log. Liegt der Zeiger ausserhalb ihrer Flaeche,
/// des Rasters oder ueber einem Feld, das noch nicht gezeichnet wird, hat sie
/// keinen Fokus. Verwirft die Welt das Feld im Fokus, steht danach nichts mehr
/// darin.
///
void RAD_IsoMapViewHandleMouseMotion(RAD_IsoMapView_t *iso_map_view, const SDL_MouseMotionEvent *motion);

///
/// Dreht den Turm der Figur von "unit" so, dass sein Rohr auf die Mitte von Feld
/// (target_x, target_y) zeigt, und laesst ihn dort -- bis RAD_IsoMapViewFire
/// oder RAD_IsoMapViewReleaseAim. Auf dem kuerzeren Weg, so schnell, wie ihr Bild
/// es sagt (RAD_IsoUnitAimMs); zieht sie gerade, erst an ihrem Ziel. Ein
/// laufendes Zielen ersetzt es.
///
/// Ohne Figur, ohne drehbaren Turm (RAD_IsoUnitCanAim) oder mit einem Ziel
/// auf ihrem eigenen Feld geschieht nichts.
///
void RAD_IsoMapViewAim(RAD_IsoMapView_t *iso_map_view, RAD_ClientUnitId_t unit, int32_t target_x, int32_t target_y);

///
/// Wie RAD_IsoMapViewAim, der Turm bleibt aber nur so lange auf dem Ziel, bis
/// die Explosion dort durchgelaufen ist -- mindestens RAD_IsoUnitAimHoldMs --,
/// und laeuft dann nach vorn zurueck: fuer einen Angriff, der ausgefuehrt
/// wird. Steht der Turm auf dem Ziel, explodiert es;
/// ohne drehbaren Turm sofort -- auch ohne Figur, dann im Bild fuer
/// RAD_ISO_FACING_X_MINUS.
///
/// Ohne "explode" explodiert nichts: der Turm dreht und feuert wie sonst und
/// bleibt RAD_IsoUnitAimHoldMs auf dem Ziel -- fuer einen Schuss, der nicht
/// getroffen hat.
///
void RAD_IsoMapViewFire(RAD_IsoMapView_t *iso_map_view, RAD_ClientUnitId_t unit, int32_t target_x, int32_t target_y,
                        bool explode);

///
/// Dreht den Turm der Figur von "unit" nach vorn zurueck, etwa wenn ein Ziel
/// doch nicht angegriffen wird.
///
void RAD_IsoMapViewReleaseAim(RAD_IsoMapView_t *iso_map_view, RAD_ClientUnitId_t unit);

#endif
