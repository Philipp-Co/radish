#include "common.h"

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_GAME_FINISHED_LOG_NAME "io/net_event_handler/game_finished"

/// Platz fuer Ergebnis und Wertung in der Meldung samt Null; was nicht passt, faellt weg.
#define RAD_GAME_FINISHED_LOG_TEXT_SIZE 256

void RAD_IoNetOnGameFinished(void *user_argument, const RAD_NetGameFinished_t *finished)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    // Die Spieler-Ids sind auf beiden Seiten dieselben Zahlen (current_player.c).
    RAD_ClientGameResult_t result = {
        .finished = true,
        .winner = (RAD_ClientPlayerId_t)finished->winner,
        .eliminated = (finished->reason == RAD_NET_GAME_END_ELIMINATED),
        .number_of_players = 0
    };
    for(size_t i = 0; (i < finished->number_of_players) && (result.number_of_players < RAD_CLIENT_WORLD_PLAYERS); ++i)
    {
        result.players[result.number_of_players] = (RAD_ClientPlayerId_t)finished->users[i];
        result.scores[result.number_of_players] = (finished->scores[i] > (uint32_t)INT32_MAX) ? INT32_MAX : (int32_t)finished->scores[i];
        result.number_of_players++;
    }
    RAD_ClientWorldSetResult(context->world, &result);

    char text[RAD_GAME_FINISHED_LOG_TEXT_SIZE] = "";
    if(finished->winner == RAD_NET_USER_NONE)
    {
        RAD_IoNetAppendText(text, sizeof(text), "unentschieden");
    }
    else
    {
        RAD_IoNetAppendText(text, sizeof(text), "Sieger 0x%llx", (unsigned long long)finished->winner);
    }
    RAD_IoNetAppendText(text, sizeof(text), " (%s)", result.eliminated ? "keine Einheiten mehr" : "nach Punkten");
    for(int32_t i = 0; i < result.number_of_players; ++i)
    {
        RAD_IoNetAppendText(text, sizeof(text), ", 0x%llx: %d", (unsigned long long)result.players[i], (int)result.scores[i]);
    }
    RAD_LogInfo(RAD_GAME_FINISHED_LOG_NAME, "<- Spiel beendet: %s", text);
}
