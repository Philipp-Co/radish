#include <radish/control/turn.h>


bool RAD_ControlIsOwnTurn(const RAD_ClientWorld_t *world, RAD_ClientPlayerId_t own)
{
    return own != RAD_CLIENT_PLAYER_NONE && RAD_ClientWorldCurrentPlayer(world) == own && !RAD_ClientWorldIsFinished(world);
}
