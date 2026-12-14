#include <radish/server/interface/request.h>

#include <stdbool.h>
#include <stdint.h>
#include <string.h>

// Gemeinsame Hilfen und der generierte Code aus protobuf/*.proto; beides bleibt in
// den Quelldateien von interface/ (codec_internal.h).
#include "codec_internal.h"

///
/// @brief Laenge des Absenders vor der Nutzlast (RAD_ParseSenderFromMessage()).
///
#define RAD_SENDER_SIZE 8

RAD_NetCodecResult_t RAD_ParseSenderFromMessage(const uint8_t *message, uint16_t size,
                                                 RAD_UserId_t *sender,
                                                 const uint8_t **payload, uint16_t *payload_size)
{
    if((message == NULL) || (size < RAD_SENDER_SIZE))
    {
        return RAD_NET_CODEC_ERROR_NO_SENDER;
    }

    // Big-Endian, wie der Zucchini-Code davor: das hoechste Byte zuerst.
    RAD_UserId_t user = 0;
    for(int i = 0; i < RAD_SENDER_SIZE; ++i)
    {
        user = (user << 8) | (RAD_UserId_t)message[i];
    }

    *sender = user;
    *payload = message + RAD_SENDER_SIZE;
    *payload_size = (uint16_t)(size - RAD_SENDER_SIZE);
    return RAD_NET_CODEC_OK;
}

///
/// @brief Fuellt den Kopf eines gelesenen Kommandos.
///
/// Die Sequenznummer uint32 -> uint64: erweitert, nicht abgeschnitten -- die
/// Umkehrung der Anmerkung beim Client zum Encodieren (net_codec.h dort).
///
/// Den Absender traegt das Kommando nicht; er kommt aus dem Kopf, den das Backend
/// setzt (RAD_ParseSenderFromMessage()). Bis der Aufrufer ihn eintraegt, bleibt
/// header.user RAD_USER_NONE.
///
/// @param[in]  type        Die Kommandoart des Zweigs.
/// @param[in]  sequence    command_request.id.
/// @param[out] out_command Bekommt Art und Sequenznummer; der Rest bleibt, wie er ist.
///
static void RAD_NetFillHeader(RAD_CommandType_t type, uint32_t sequence, RAD_Command_t *out_command)
{
    out_command->header.type = type;
    out_command->header.sequence = (RAD_CommandSequence_t)sequence;
}

///
/// @brief Prueft, ob ein Feld aus der Nachricht in die Welt passt.
///
/// Ein Feld, das nicht in int16 passt, ist keines dieser Welt und wuerde beim
/// Umwandeln ein anderes -- die Nachricht ist dann nicht, was ihr Zweig behauptet.
///
/// @param[in] x Spalte, wie sie in der Nachricht steht.
/// @param[in] y Zeile, wie sie in der Nachricht steht.
///
/// @return true, wenn beide in int16 passen.
///
static bool RAD_NetFieldFits(uint32_t x, uint32_t y)
{
    return (x <= (uint32_t)INT16_MAX) && (y <= (uint32_t)INT16_MAX);
}

///
/// @brief Uebersetzt den move-Zweig.
///
/// @param[in]  command_request Das eingebettete NetCommandRequest; sein Zweig ist gesetzt.
/// @param[out] out_command     Vom Aufrufer genullt; bei einem Fehler unberuehrt.
///
/// @return #RAD_NET_CODEC_OK oder der Grund der Ablehnung.
///
static RAD_NetCodecResult_t RAD_ParseMoveCommand(const NetCommandRequest *command_request, RAD_Command_t *out_command)
{
    const NetMoveCommand *move = command_request->move;
    const size_t number_of_steps = move->n_steps;

    if(!RAD_NetStepCountValid((int64_t)number_of_steps))
    {
        return RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT;
    }

    RAD_NetFillHeader(RAD_COMMAND_TYPE_MOVE_UNIT, command_request->id, out_command);

    out_command->command.move_unit.unit = (RAD_UnitId_t)move->unit_id;
    out_command->command.move_unit.path.number_of_steps = (int8_t)number_of_steps;
    for(size_t i = 0; i < number_of_steps; ++i)
    {
        out_command->command.move_unit.path.steps_to[i].x = (int16_t)move->steps[i]->x;
        out_command->command.move_unit.path.steps_to[i].y = (int16_t)move->steps[i]->y;
    }
    // Die ungenutzten Plaetze bleiben genullt (RAD_ParseRequestFromMessage()).

    return RAD_NET_CODEC_OK;
}

///
/// @brief Uebersetzt den deploy-Zweig.
///
/// Ein Feld jenseits von int16 lehnt er ab (RAD_NetFieldFits()).
///
/// @param[in]  command_request Das eingebettete NetCommandRequest; sein Zweig ist gesetzt.
/// @param[out] out_command     Vom Aufrufer genullt; bei einem Fehler unberuehrt.
///
/// @return #RAD_NET_CODEC_OK oder der Grund der Ablehnung.
///
static RAD_NetCodecResult_t RAD_ParseDeployCommand(const NetCommandRequest *command_request, RAD_Command_t *out_command)
{
    const NetDeployCommand *deploy = command_request->deploy;

    if(!RAD_NetFieldFits(deploy->x, deploy->y))
    {
        return RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE;
    }

    RAD_NetFillHeader(RAD_COMMAND_TYPE_DEPLOY_UNIT, command_request->id, out_command);

    out_command->command.deploy_unit.unit = (RAD_UnitId_t)deploy->unit_id;
    out_command->command.deploy_unit.x = (int16_t)deploy->x;
    out_command->command.deploy_unit.y = (int16_t)deploy->y;

    return RAD_NET_CODEC_OK;
}

///
/// @brief Uebersetzt den end_turn-Zweig.
///
/// Nur der Kopf, eine Nutzlast hat das Kommando nicht (RAD_COMMAND_TYPE_END_TURN).
///
/// @param[in]  command_request Das eingebettete NetCommandRequest; sein Zweig ist gesetzt.
/// @param[out] out_command     Vom Aufrufer genullt; bei einem Fehler unberuehrt.
///
/// @return #RAD_NET_CODEC_OK immer.
///
static RAD_NetCodecResult_t RAD_ParseEndTurnCommand(const NetCommandRequest *command_request, RAD_Command_t *out_command)
{
    RAD_NetFillHeader(RAD_COMMAND_TYPE_END_TURN, command_request->id, out_command);

    return RAD_NET_CODEC_OK;
}

///
/// @brief Uebersetzt den attack-Zweig.
///
/// Ein Zielfeld jenseits von int16 lehnt er ab (RAD_NetFieldFits()).
///
/// @param[in]  command_request Das eingebettete NetCommandRequest; sein Zweig ist gesetzt.
/// @param[out] out_command     Vom Aufrufer genullt; bei einem Fehler unberuehrt.
///
/// @return #RAD_NET_CODEC_OK oder der Grund der Ablehnung.
///
static RAD_NetCodecResult_t RAD_ParseAttackCommand(const NetCommandRequest *command_request, RAD_Command_t *out_command)
{
    const NetAttackCommand *attack = command_request->attack;

    if(!RAD_NetFieldFits(attack->x, attack->y))
    {
        return RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE;
    }

    RAD_NetFillHeader(RAD_COMMAND_TYPE_ATTACK, command_request->id, out_command);

    out_command->command.attack.unit = (RAD_UnitId_t)attack->unit_id;
    out_command->command.attack.x = (int16_t)attack->x;
    out_command->command.attack.y = (int16_t)attack->y;

    return RAD_NET_CODEC_OK;
}

///
/// @brief Uebersetzt ein eingebettetes NetCommandRequest in ein Kommando.
///
/// Abgebildet sind move, deploy, end_turn und attack -- ein NetCommandRequest ganz
/// ohne Zweig (commands_case NOT_SET) laesst sich in kein RAD_Command_t uebersetzen.
///
/// @param[in]  command_request Das NetCommandRequest; nur gelesen.
/// @param[out] out_command     Vom Aufrufer genullt; bei einem Fehler unberuehrt.
///
/// @return #RAD_NET_CODEC_OK oder der Grund der Ablehnung (request.h).
///
static RAD_NetCodecResult_t RAD_NetCommandFromRequest(const NetCommandRequest *command_request, RAD_Command_t *out_command)
{
    switch(command_request->commands_case)
    {
        case NET_COMMAND_REQUEST__COMMANDS_MOVE:
            return (command_request->move != NULL) ? RAD_ParseMoveCommand(command_request, out_command)
                                                   : RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE;
        case NET_COMMAND_REQUEST__COMMANDS_DEPLOY:
            return (command_request->deploy != NULL) ? RAD_ParseDeployCommand(command_request, out_command)
                                                     : RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE;
        case NET_COMMAND_REQUEST__COMMANDS_END_TURN:
            return (command_request->end_turn != NULL) ? RAD_ParseEndTurnCommand(command_request, out_command)
                                                       : RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE;
        case NET_COMMAND_REQUEST__COMMANDS_ATTACK:
            return (command_request->attack != NULL) ? RAD_ParseAttackCommand(command_request, out_command)
                                                     : RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE;
        default:
            return RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE;
    }
}

///
/// @brief Uebersetzt eine entpackte NetUserRequest nach ihrem Zweig.
///
/// Ein als gesetzt markierter Zweig, dessen Zeiger trotzdem NULL ist, zaehlt wie
/// gar keiner.
///
/// @param[in]  request     Die NetUserRequest; nur gelesen.
/// @param[out] out_request Vom Aufrufer genullt; bei einem Fehler verwirft er es.
///
/// @return #RAD_NET_CODEC_OK oder der Grund der Ablehnung (request.h).
///
static RAD_NetCodecResult_t RAD_NetRequestFromUserRequest(const NetUserRequest *request, RAD_Request_t *out_request)
{
    switch(request->data_case)
    {
        case NET_USER_REQUEST__DATA_DISCOVER_REQUEST:
            if(request->discover_request == NULL)
            {
                break;
            }
            out_request->kind = RAD_REQUEST_DISCOVER;
            out_request->discover.x = request->discover_request->x;
            out_request->discover.y = request->discover_request->y;
            out_request->discover.w = request->discover_request->w;
            out_request->discover.h = request->discover_request->h;
            return RAD_NET_CODEC_OK;

        case NET_USER_REQUEST__DATA_DISCOVER_RESERVE_REQUEST:
            if(request->discover_reserve_request == NULL)
            {
                break;
            }
            out_request->kind = RAD_REQUEST_DISCOVER_RESERVE;
            return RAD_NET_CODEC_OK;

        case NET_USER_REQUEST__DATA_DISCOVER_UNITS_REQUEST:
            if(request->discover_units_request == NULL)
            {
                break;
            }
            out_request->kind = RAD_REQUEST_DISCOVER_UNITS;
            return RAD_NET_CODEC_OK;

        case NET_USER_REQUEST__DATA_COMMAND_REQUEST:
            if(request->command_request == NULL)
            {
                break;
            }
            out_request->kind = RAD_REQUEST_COMMAND;
            return RAD_NetCommandFromRequest(request->command_request, &out_request->command);

        default:
            break;
    }

    return RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE;
}

///
/// @brief Uebernimmt die Correlation-Id des Clients, wenn sie das Format des Logs hat.
///
/// Genau #RAD_LOG_CORRELATION_ID_LENGTH Hex-Zeichen in Kleinbuchstaben; so kann sie
/// auch kein "]" und keinen Zeilenumbruch in die Zeile des Logs tragen.
///
/// @param[in]  id  NetUserRequest.correlation_id. protobuf-c setzt ein fehlendes Feld
///                 auf einen leeren Text, nie auf NULL.
/// @param[out] out Bekommt die Id, oder einen leeren Text, wenn sie nicht passt.
///
static void RAD_NetCopyCorrelationId(const char *id, char out[RAD_LOG_CORRELATION_ID_LENGTH + 1])
{
    out[0] = '\0';
    if((strlen(id) == RAD_LOG_CORRELATION_ID_LENGTH)
       && (strspn(id, "0123456789abcdef") == RAD_LOG_CORRELATION_ID_LENGTH))
    {
        memcpy(out, id, RAD_LOG_CORRELATION_ID_LENGTH + 1);
    }
}

RAD_NetCodecResult_t RAD_ParseRequestFromMessage(const uint8_t *message, uint16_t size, RAD_Request_t *out_request)
{
    // NULL als Allocator: protobuf-c greift dann auf malloc/free zurueck
    // (protobuf-c.h), wie beim Client (net_codec.c dort).
    NetUserRequest *request = net_user_request__unpack(NULL, size, message);
    if(request == NULL)
    {
        return RAD_NET_CODEC_ERROR_DECODE_FAILED;
    }

    // Erst in eine genullte Kopie: "out_request" bleibt bei einem Fehler unberuehrt,
    // und die ungenutzten Plaetze eines Pfades sind immer 0 -- dasselbe Kommando
    // ergibt so immer dieselbe Struktur.
    RAD_Request_t parsed;
    memset(&parsed, 0, sizeof(parsed));

    const RAD_NetCodecResult_t result = RAD_NetRequestFromUserRequest(request, &parsed);
    if(result == RAD_NET_CODEC_OK)
    {
        RAD_NetCopyCorrelationId(request->correlation_id, parsed.correlation_id);
        *out_request = parsed;
    }

    net_user_request__free_unpacked(request, NULL);
    return result;
}
