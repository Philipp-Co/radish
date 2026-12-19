#ifndef __RAD_GAME_CONTROL_UNIT_TURN_H__
#define __RAD_GAME_CONTROL_UNIT_TURN_H__

#include <radish/game/game.h>
#include <radish/game/model/unit/unit.h>

///
/// Die Buchfuehrung darueber, was eine Einheit im laufenden Zug getan hat
/// (RAD_Unit_t.turn), soweit sie Ziehen und Angreifen gemeinsam ist. Gesetzt
/// werden die Flags von den Kommandos selbst (control/deploy_unit.c,
/// move_unit.c, attack_unit.c); hier stehen die gemeinsame Frage und das
/// Zuruecksetzen. Dazu die Entfernung einer Einheit zu einem Feld, an der
/// Angriff und Sicht gleichermassen messen.
///

///
/// Darf "user" seiner Einheit "unit" jetzt etwas befehlen? Der Teil der Regel,
/// den Aufstellen, Ziehen und Angreifen gemeinsam haben, in dieser Reihenfolge:
///
///     RAD_GAME_ERROR_FINISHED       das Spiel ist vorbei
///     RAD_GAME_ERROR_NO_USER        "user" ist RAD_USER_NONE
///     RAD_GAME_ERROR_NOT_PLAYING    "user" spielt nicht mit
///     RAD_GAME_ERROR_NOT_YOUR_TURN  ein anderer ist dran
///     RAD_GAME_ERROR_NO_UNIT        die Einheit gibt es nicht
///     RAD_GAME_ERROR_NOT_OWNED      sie gehoert nicht genau "user"
///
/// Steht hier und nicht beim Server, weil das Spiel nur schreibt, was es selbst
/// geprueft hat (commands.h): ein Kommando kann auch an der Vorpruefung vorbei
/// ankommen. Eine herrenlose Einheit gehoert niemandem und damit auch nicht
/// "user" -- befehlen kann ihr keiner.
///
RAD_GameResult_t RAD_GameCheckUnitCommand(const RAD_Game_t *game, RAD_UserId_t user, RAD_UnitId_t unit);

///
/// Was Ziehen und Angreifen gemeinsam verlangen: die Einheit gibt es (sonst
/// RAD_GAME_ERROR_NO_UNIT), sie steht auf dem Feld
/// (RAD_GAME_ERROR_UNIT_NOT_DEPLOYED) und ist nicht in diesem Zug aufgestellt
/// worden (RAD_GAME_ERROR_UNIT_JUST_DEPLOYED). "unit" darf NULL sein. Nur der
/// Zustand der Einheit -- wer ihr befehlen darf, fragt RAD_GameCheckUnitCommand.
///
RAD_GameResult_t RAD_GameCheckUnitMayAct(const RAD_Unit_t *unit);

///
/// Felder waagerecht plus senkrecht von "unit" bis (x, y) -- wie ein Weg ueber
/// die vier Nachbarn. Daran messen die Reichweite einer Waffe
/// (control/attack_unit.c) und die Sichtweite (control/visibility.c); beide
/// sollen gleich zaehlen, deshalb steht die Rechnung nur hier. "unit" darf nicht
/// NULL sein.
///
int32_t RAD_GameDistance(const RAD_Unit_t *unit, int32_t x, int32_t y);

///
/// Der Zug von "user" ist zu Ende: seine Einheiten, die ihn ganz auf dem Feld
/// standen, ohne zu ziehen oder aufgestellt zu werden, sind ab jetzt vorbereitet
/// (RAD_Unit_t.conditions.prepared). Zu rufen beim Abgeben, vor
/// RAD_GameStartTurn -- danach sind die Zugflags schon vergessen (end_turn.c).
///
void RAD_GameEndUnitTurns(RAD_Game_t *game, RAD_UserId_t user);

///
/// Ein neuer Zug beginnt: alle Einheiten vergessen, was sie im letzten getan
/// haben. Zu rufen bei jedem Zugwechsel, vor dessen Meldung (player.c).
///
void RAD_GameStartTurn(RAD_Game_t *game);

#endif
