#include "common.h"

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_DEPLOY_ZONE_LOG_NAME "io/net_event_handler/deploy_zone"

void RAD_IoNetOnDeployZone(void *user_argument, const RAD_NetDeployZone_t *zone)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    // Die Spieler-Ids sind auf beiden Seiten dieselben Zahlen (current_player.c).
    const RAD_ClientDeployZone_t client_zone = {
        .owner = (RAD_ClientPlayerId_t)zone->user,
        .min_x = zone->min.x,
        .min_y = zone->min.y,
        .max_x = zone->max.x,
        .max_y = zone->max.y
    };
    const bool taken = RAD_ClientWorldSetDeployZone(context->world, &client_zone);

    char answer[RAD_IO_NET_DISCOVER_ANSWER_TEXT_SIZE];
    RAD_LogDebug(RAD_DEPLOY_ZONE_LOG_NAME, "%s: Aufstellzone 0x%llx = (%d, %d) bis (%d, %d)%s",
                 RAD_IoNetDiscoverAnswerText(context, answer),
                 (unsigned long long)zone->user,
                 (int)zone->min.x, (int)zone->min.y, (int)zone->max.x, (int)zone->max.y,
                 taken ? "" : " -- nicht uebernommen");
}
