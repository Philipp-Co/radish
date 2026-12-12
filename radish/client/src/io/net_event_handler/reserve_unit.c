#include "common.h"

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_RESERVE_UNIT_LOG_NAME "io/net_event_handler/reserve_unit"

///
/// Eine Einheit aus der Reserve, als Antwort auf eine Reserve-Anfrage: ins Log
/// und in die Reserve ihres Besitzers in der Welt. Ob sie die eigene ist, sagt
/// die eigene Spieler-Id (own_player_id); solange die nicht da ist, bleibt es
/// offen.
///
/// Die Einheit kommt vollstaendig, mit Mitgliedern und Waffen
/// (RAD_IoNetUnitToClient).
///
void RAD_IoNetOnReserveUnit(void *user_argument, const RAD_NetReserveUnit_t *unit)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;
    const RAD_NetUserId_t own_player_id = context->session->own_player_id;

    const char *whose = (own_player_id == RAD_NET_USER_NONE) ? "Besitzer unbekannt"
                      : (unit->owner == own_player_id)      ? "eigene"
                                                            : "fremde";

    RAD_LogDebug(RAD_RESERVE_UNIT_LOG_NAME, "<- Reserve: Einheit %d \"%s\" (%u Mitglieder) von 0x%llx (%s)",
                 (int)unit->unit,
                 unit->name,
                 (unsigned)unit->number_of_members,
                 (unsigned long long)unit->owner,
                 whose);

    RAD_ClientUnit_t client_unit;
    RAD_IoNetUnitToClient(unit, &client_unit);

    if(!RAD_ClientWorldAddReserveUnit(context->world, &client_unit))
    {
        RAD_LogWarning(RAD_RESERVE_UNIT_LOG_NAME, "Einheit %d passt in keine Reserve", (int)unit->unit);
    }
}
