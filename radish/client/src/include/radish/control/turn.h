#ifndef __RAD_CONTROL_TURN_H__
#define __RAD_CONTROL_TURN_H__

#include <stdbool.h>
#include <radish/model/world.h>

///
/// Ob "own" gerade am Zug ist und das Spiel noch laeuft -- die Voraussetzung fuer
/// jedes eigene Kommando. false fuer RAD_CLIENT_PLAYER_NONE.
///
bool RAD_ControlIsOwnTurn(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own);

#endif
