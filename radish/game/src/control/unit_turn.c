#include <radish/game/control/unit_turn.h>
#include <radish/game/model/game.h>
#include <stddef.h>

///
/// Wer, dann was: erst ob "user" jetzt ueberhaupt etwas befehlen darf, dann ob
/// die Einheit seine ist. Dieselbe Reihenfolge fuer jedes Kommando, das eine
/// Einheit anfasst, damit dieselbe Lage dieselbe Antwort gibt.
///
RAD_GameResult_t RAD_GameCheckUnitCommand(const RAD_Game_t *game, RAD_UserId_t user, RAD_UnitId_t unit)
{
    if(RAD_GameIsFinished(game))
    {
        return RAD_GAME_ERROR_FINISHED;
    }
    if(user == RAD_USER_NONE)
    {
        return RAD_GAME_ERROR_NO_USER;
    }
    if(!RAD_GameIsPlaying(game, user))
    {
        return RAD_GAME_ERROR_NOT_PLAYING;
    }
    if(!RAD_GameIsUsersTurn(game, user))
    {
        return RAD_GAME_ERROR_NOT_YOUR_TURN;
    }

    const RAD_Unit_t *candidate = RAD_UnitPoolUnitById(game->unit_pool, unit);
    if(candidate == NULL)
    {
        return RAD_GAME_ERROR_NO_UNIT;
    }
    if(candidate->owner != user)
    {
        return RAD_GAME_ERROR_NOT_OWNED;
    }

    return RAD_GAME_OK;
}

///
/// Was Ziehen und Angreifen gemeinsam verlangen: die Einheit gibt es, sie steht
/// auf dem Feld und ist nicht in diesem Zug aufgestellt worden.
///
RAD_GameResult_t RAD_GameCheckUnitMayAct(const RAD_Unit_t *unit)
{
    if(unit == NULL)
    {
        return RAD_GAME_ERROR_NO_UNIT;
    }
    if(unit->state != RAD_UNIT_STATE_DEPLOYED)
    {
        return RAD_GAME_ERROR_UNIT_NOT_DEPLOYED;
    }
    if(unit->turn.deployed)
    {
        return RAD_GAME_ERROR_UNIT_JUST_DEPLOYED;
    }

    return RAD_GAME_OK;
}

int32_t RAD_GameDistance(const RAD_Unit_t *unit, int32_t x, int32_t y)
{
    const int32_t dx = x - unit->x;
    const int32_t dy = y - unit->y;
    return ((dx < 0) ? -dx : dx) + ((dy < 0) ? -dy : dy);
}

///
/// Der Zug von "user" ist zu Ende: jede seiner Einheiten, die ihn ganz auf dem
/// Feld gestanden hat, ohne zu ziehen, ist ab jetzt vorbereitet
/// (RAD_Unit_t.conditions.prepared). Wer in diesem Zug aufgestellt wurde, zaehlt
/// nicht -- er stand den Zug nicht, er kam erst an. Geloescht wird hier nichts:
/// das tut nur ein Zug (control/move_unit.c). Zu rufen, solange "turn" noch
/// steht, also vor RAD_GameStartTurn.
///
void RAD_GameEndUnitTurns(RAD_Game_t *game, RAD_UserId_t user)
{
    const int32_t number_of_units = RAD_UnitPoolNumberOfUnits(game->unit_pool);
    for(int32_t i = 0; i < number_of_units; ++i)
    {
        RAD_Unit_t *unit = RAD_UnitPoolUnitAt(game->unit_pool, i);
        if((unit->owner == user)
           && (unit->state == RAD_UNIT_STATE_DEPLOYED)
           && !unit->turn.deployed
           && !unit->turn.moved)
        {
            unit->conditions.prepared = 1;
        }
    }
}

///
/// Ein neuer Zug beginnt: alle Einheiten vergessen, was sie im letzten getan
/// haben (RAD_Unit_t.turn). Alle und nicht nur die dessen, der jetzt dran ist --
/// handeln duerfen ohnehin nur seine, und so muss niemand wissen, wem welche
/// gehoert. Vor der Meldung zu rufen, damit ein Abonnent schon den neuen Stand
/// liest.
///
void RAD_GameStartTurn(RAD_Game_t *game)
{
    const int32_t number_of_units = RAD_UnitPoolNumberOfUnits(game->unit_pool);
    for(int32_t i = 0; i < number_of_units; ++i)
    {
        RAD_Unit_t *unit = RAD_UnitPoolUnitAt(game->unit_pool, i);
        unit->turn.deployed = 0;
        unit->turn.moved = 0;
        unit->turn.attacked = 0;
    }
}
