#include <radish/io/net_event_handler.h>

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_GAME_CREATED_LOG_NAME "io/net_event_handler/game_created"

void RAD_IoNetOnGameCreated(void *user_argument)
{
    (void)user_argument;
    RAD_LogInfo(RAD_GAME_CREATED_LOG_NAME, "<- Spiel erstellt");
}
