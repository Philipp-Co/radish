#include <radish/io/net_event_handler.h>

#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_UNIT_DESTROYED_LOG_NAME "io/net_event_handler/unit_destroyed"

///
/// Eine Einheit ist zerstoert -- gleich, wessen: ins Log und aus der Welt
/// (RAD_ClientWorldRemoveUnit). Das Feld, auf dem sie stand, wird frei.
///
void RAD_IoNetOnUnitDestroyed(void *user_argument, const RAD_NetUnitDestroyed_t *destroyed)
{
    RAD_IoNetEventHandlerContext_t *context = (RAD_IoNetEventHandlerContext_t*)user_argument;

    RAD_LogDebug(RAD_UNIT_DESTROYED_LOG_NAME, "<- Einheit %d auf (%d, %d) zerstoert",
                 (int)destroyed->entity, (int)destroyed->position.x, (int)destroyed->position.y);

    const RAD_ClientPosition_t position = { .x = destroyed->position.x, .y = destroyed->position.y };
    if(!RAD_ClientWorldRemoveUnit(context->world, destroyed->entity, position))
    {
        RAD_LogWarning(RAD_UNIT_DESTROYED_LOG_NAME, "Einheit %d ist dem Client nicht bekannt", (int)destroyed->entity);
    }
}
