#include <radish/io/net_event_handler.h>

#include <emscripten/emscripten.h>
#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_COMMAND_RESPONSE_LOG_NAME "io/net_event_handler/command_response"

void RAD_IoNetOnCommandResponse(void *user_argument, const RAD_NetCommandResponse_t *response)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    if(response->sequence == context->session->awaiting_sequence)
    {
        RAD_LogInfo(RAD_COMMAND_RESPONSE_LOG_NAME, "<- #%llu Antwort: %s (%.1f ms)",
                    (unsigned long long)response->sequence,
                    response->success ? "ausgefuehrt" : "abgelehnt",
                    emscripten_get_now() - context->session->last_send_time_ms);
    }
    else
    {
        RAD_LogInfo(RAD_COMMAND_RESPONSE_LOG_NAME, "<- #%llu Antwort: %s",
                    (unsigned long long)response->sequence,
                    response->success ? "ausgefuehrt" : "abgelehnt");
    }

    // In die Welt traegt die Antwort nichts ein: sie wiederholt den angefragten
    // Weg, nicht den gegangenen. Einen ausgefuehrten Zug bringt vorher das
    // Ereignis (unit_moved.c).
}
