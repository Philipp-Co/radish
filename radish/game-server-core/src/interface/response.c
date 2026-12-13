#include <radish/server/interface/response.h>
#include <radish/logging/logging.h>

#include <stdint.h>
#include <string.h>

// Gemeinsame Hilfen und der generierte Code aus protobuf/*.proto; beides bleibt in
// den Quelldateien von interface/ (codec_internal.h).
#include "codec_internal.h"

RAD_NetCodecResult_t RAD_SerializeCommandResponseToMessage(const RAD_CommandResponse_t *response,
                                                             bool success,
                                                             const char *description,
                                                             uint8_t *out_message,
                                                             uint16_t capacity,
                                                             uint16_t *out_size)
{
    NetCommandRequest command_request = NET_COMMAND_REQUEST__INIT;
    command_request.id = (uint32_t)response->command.header.sequence;

    // Die Zweige stehen hier und nicht in eigenen Funktionen: protobuf-c packt ueber
    // Zeiger, und alles, worauf sie zeigen, muss bis zum Packen unten leben.
    NetMoveCommandStep steps[RAD_PATH_MAX_STEPS];
    NetMoveCommandStep *step_pointers[RAD_PATH_MAX_STEPS];
    NetMoveCommand move_command = NET_MOVE_COMMAND__INIT;
    NetDeployCommand deploy_command = NET_DEPLOY_COMMAND__INIT;
    NetEndTurnCommand end_turn_command = NET_END_TURN_COMMAND__INIT;
    NetAttackCommand attack_command = NET_ATTACK_COMMAND__INIT;

    switch(response->command.header.type)
    {
        case RAD_COMMAND_TYPE_MOVE_UNIT:
        {
            const RAD_CommandMoveUnit_t *move = &response->command.command.move_unit;
            const int8_t number_of_steps = move->path.number_of_steps;

            if(!RAD_NetStepCountValid(number_of_steps))
            {
                return RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT;
            }

            // Wie beim Client: nur die tatsaechlich genutzten Felder fahren mit,
            // Protobuf traegt seine eigene Laenge (n_steps).
            for(int8_t i = 0; i < number_of_steps; ++i)
            {
                net_move_command_step__init(&steps[i]);
                steps[i].x = (uint32_t)move->path.steps_to[i].x;
                steps[i].y = (uint32_t)move->path.steps_to[i].y;
                step_pointers[i] = &steps[i];
            }

            move_command.unit_id = (uint32_t)move->unit;
            move_command.n_steps = (size_t)number_of_steps;
            move_command.steps = step_pointers;

            command_request.commands_case = NET_COMMAND_REQUEST__COMMANDS_MOVE;
            command_request.move = &move_command;
            break;
        }

        case RAD_COMMAND_TYPE_DEPLOY_UNIT:
        {
            const RAD_CommandDeployUnit_t *deploy = &response->command.command.deploy_unit;

            deploy_command.unit_id = (uint32_t)deploy->unit;
            deploy_command.x = (uint32_t)deploy->x;
            deploy_command.y = (uint32_t)deploy->y;

            command_request.commands_case = NET_COMMAND_REQUEST__COMMANDS_DEPLOY;
            command_request.deploy = &deploy_command;
            break;
        }

        case RAD_COMMAND_TYPE_END_TURN:
        {

            command_request.commands_case = NET_COMMAND_REQUEST__COMMANDS_END_TURN;
            command_request.end_turn = &end_turn_command;
            break;
        }

        case RAD_COMMAND_TYPE_ATTACK:
        {
            const RAD_CommandAttack_t *attack = &response->command.command.attack;

            attack_command.unit_id = (uint32_t)attack->unit;
            attack_command.x = (uint32_t)attack->x;
            attack_command.y = (uint32_t)attack->y;

            command_request.commands_case = NET_COMMAND_REQUEST__COMMANDS_ATTACK;
            command_request.attack = &attack_command;
            break;
        }

        // Die uebrigen Arten sind in command.proto nicht abgebildet (response.h).
        default:
            return RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE;
    }

    NetCommandResponse command_response = NET_COMMAND_RESPONSE__INIT;
    command_response.command = &command_request;
    command_response.success = success;
    // protobuf-c erwartet fuer ein string-Feld nie NULL, sondern einen leeren
    // String -- anders als bei den oneof-Zeigern oben. Der Cast nimmt nur die
    // Konstanz weg, die die generierte Struktur nicht kennt; gepackt wird
    // "description" nur gelesen.
    command_response.description = (char *)((description != NULL) ? description : "");

    NetServerMessage server_message = NET_SERVER_MESSAGE__INIT;
    server_message.data_case = NET_SERVER_MESSAGE__DATA_COMMAND_RESPONSE;
    server_message.command_response = &command_response;
    // Wie "description" oben: nur die Konstanz faellt weg, gepackt wird nur gelesen.
    server_message.correlation_id = (char *)RAD_LogCorrelationId();

    return RAD_NetPackServerMessage(&server_message, out_message, capacity, out_size);
}
