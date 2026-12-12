#include <radish/io/net_event_handler.h>

#include <emscripten/emscripten.h>
#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_ATTACK_RESPONSE_LOG_NAME "io/net_event_handler/attack_response"

void RAD_IoNetOnAttackResponse(void *user_argument, const RAD_NetAttackResponse_t *response)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    // Wie beim Deployment (deploy_response.c): die Zeit nur, wenn es die Antwort
    // auf das zuletzt verschickte eigene Kommando ist. Abgelehnt mit dem Grund
    // des Servers.
    const char *outcome = response->success ? "angenommen" : "abgelehnt";
    const char *reason = response->success ? "" : response->description;
    if(response->sequence == context->session->awaiting_sequence)
    {
        RAD_LogInfo(RAD_ATTACK_RESPONSE_LOG_NAME, "<- #%llu Attack %d auf (%d, %d): %s %s (%.1f ms)",
                    (unsigned long long)response->sequence, (int)response->entity,
                    (int)response->target.x, (int)response->target.y, outcome, reason,
                    emscripten_get_now() - context->session->last_send_time_ms);
    }
    else
    {
        RAD_LogInfo(RAD_ATTACK_RESPONSE_LOG_NAME, "<- #%llu Attack %d auf (%d, %d): %s %s",
                    (unsigned long long)response->sequence, (int)response->entity,
                    (int)response->target.x, (int)response->target.y, outcome, reason);
    }

    // In die Welt traegt die Antwort nichts ein. Einen angenommenen Angriff
    // bringt das Ereignis (unit_attacked.c). Einen abgelehnten meldet sie den
    // Beobachtern: der Turm steht schon auf dem Ziel (RAD_IsoMapViewAim) und soll
    // zurueckdrehen. Die Antwort bekommt nur, wer angegriffen hat.
    if(!response->success)
    {
        RAD_ClientWorldReportAttackRejected(context->world, response->entity);
    }
}
