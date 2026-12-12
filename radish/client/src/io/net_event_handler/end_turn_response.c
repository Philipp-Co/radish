#include <radish/io/net_event_handler.h>

#include <emscripten/emscripten.h>
#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_END_TURN_RESPONSE_LOG_NAME "io/net_event_handler/end_turn_response"

void RAD_IoNetOnEndTurnResponse(void *user_argument, const RAD_NetEndTurnResponse_t *response)
{
    const RAD_IoNetEventHandlerContext_t *context = (const RAD_IoNetEventHandlerContext_t*)user_argument;

    // Wie beim Deployment (deploy_response.c): die Zeit nur, wenn es die Antwort
    // auf das zuletzt verschickte eigene Kommando ist.
    if(response->sequence == context->session->awaiting_sequence)
    {
        RAD_LogInfo(RAD_END_TURN_RESPONSE_LOG_NAME, "<- #%llu Abgeben: %s (%.1f ms)",
                    (unsigned long long)response->sequence,
                    response->success ? "ausgefuehrt" : "abgelehnt",
                    emscripten_get_now() - context->session->last_send_time_ms);
    }
    else
    {
        RAD_LogInfo(RAD_END_TURN_RESPONSE_LOG_NAME, "<- #%llu Abgeben: %s",
                    (unsigned long long)response->sequence,
                    response->success ? "ausgefuehrt" : "abgelehnt");
    }

    // In die Welt traegt die Antwort nichts ein: wer danach dran ist, kommt
    // vorher schon als eigenes Ereignis (current_player.c).
}
