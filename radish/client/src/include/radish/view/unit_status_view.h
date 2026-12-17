#ifndef __RAD_VIEW_UNIT_STATUS_VIEW_H__
#define __RAD_VIEW_UNIT_STATUS_VIEW_H__

#include <SDL2/SDL.h>
#include <radish/io/net_session.h>
#include <radish/model/world.h>
#include <radish/view/rendering/iso_map.h>

///
/// Eine Reihe aus drei runden Symbolen an jeder eigenen Einheit, vorn auf ihrem
/// Feld (view/rendering/icon.h):
///
///   Doppel-Chevron  golden, solange sie ziehen darf (RAD_ControlMayMove)
///   Fadenkreuz      golden, solange sie angreifen darf (RAD_ControlMayAttack)
///   Anker           golden, wenn sie vorbereitet ist (RAD_ClientUnit_t.prepared)
///
/// Sonst ist das Symbol gedaempft. Move und Attack sind es also auch, solange
/// der Spieler nicht am Zug ist; der Anker zeigt immer den Stand der Einheit.
///
/// **Gerechnet wird in jedem Bild neu**, fuer jede Figur der Karte: wer man
/// selbst ist, steht in der Session (own_player_id), alles andere in der Welt.
/// Die Reihe folgt der Figur, auch waehrend eines Zuges. Fremde Einheiten und
/// Wracks bekommen keine.
///
/// **Nur eine Anzeige**: die Symbole nehmen keine Maus-Ereignisse an.
///

///
/// Die Komponente selbst: nur ein Name. Was sie haelt, steht in
/// view/unit_status_view.c.
///
typedef struct RAD_UnitStatusView RAD_UnitStatusView_t;

///
/// @brief Legt eine UnitStatusView an.
///
/// @param[in] map     Die Karte mit den Figuren, an denen die Reihen stehen.
/// @param[in] world   Woraus sie liest, was eine Einheit darf.
/// @param[in] session Woraus sie liest, wer man selbst ist (own_player_id).
///
/// Alle drei gehoeren dem Aufrufer und muessen die UnitStatusView ueberleben.
///
/// @return Die UnitStatusView; NULL, wenn kein Speicher da ist.
///
RAD_UnitStatusView_t* RAD_CreateUnitStatusView(RAD_IsoMap_t *map, const RAD_ClientWorld_t *world,
                                               const RAD_IoNetSession_t *session);

///
/// @brief Baut die UnitStatusView ab.
///
/// @param[in,out] unit_status_view Der Zeiger des Aufrufers; danach NULL. Zeigt
///                                 er schon auf NULL, tut es nichts.
///
void RAD_DestroyUnitStatusView(RAD_UnitStatusView_t **unit_status_view);

///
/// Zeichnet die Reihen aller eigenen Einheiten mit "renderer". Einmal je Frame
/// zu rufen, nachdem die Figuren dieses Bildes stehen (RAD_UpdateIsoMapView).
///
void RAD_UpdateUnitStatusView(RAD_UnitStatusView_t *unit_status_view, SDL_Renderer *renderer);

#endif
