#include "common.h"

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_PLAYERS_LOG_NAME "io/net_event_handler/players"

/// Platz fuer die Liste der Mitspieler in der Meldung samt Null; was nicht passt, faellt weg.
#define RAD_PLAYERS_LOG_TEXT_SIZE 256

void RAD_IoNetOnPlayers(void *user_argument, const uint64_t *user_ids, size_t number_of_users)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    // 0 heisst niemand, auf beiden Seiten (RAD_NET_USER_NONE, RAD_CLIENT_PLAYER_NONE)
    // -- schon hier weglassen, damit er keinen Platz belegt.
    RAD_ClientPlayerId_t players[RAD_CLIENT_WORLD_PLAYERS];
    size_t count = 0;
    for(size_t i = 0; (i < number_of_users) && (count < RAD_CLIENT_WORLD_PLAYERS); ++i)
    {
        if(user_ids[i] != 0)
        {
            players[count++] = (RAD_ClientPlayerId_t)user_ids[i];
        }
    }
    RAD_ClientWorldSetPlayers(context->world, players, count);

    char ids[RAD_PLAYERS_LOG_TEXT_SIZE] = "";
    if(number_of_users == 0)
    {
        RAD_IoNetAppendText(ids, sizeof(ids), " keine");
    }
    for(size_t i = 0; i < number_of_users; ++i)
    {
        RAD_IoNetAppendText(ids, sizeof(ids), " 0x%llx", (unsigned long long)user_ids[i]);
    }
    char answer[RAD_IO_NET_DISCOVER_ANSWER_TEXT_SIZE];
    RAD_LogDebug(RAD_PLAYERS_LOG_NAME, "%s: Mitspieler (%zu) =%s",
                 RAD_IoNetDiscoverAnswerText(context, answer), number_of_users, ids);
}
