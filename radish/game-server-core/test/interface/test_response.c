#include <unity.h>
#include <stdint.h>
#include <string.h>

#include <radish/server/interface/response.h>
#include <radish/logging/logging.h>

// Der Test sieht den generierten Code, weil er die Gegenseite spielt; die
// Header von interface/ halten ihn nach aussen verborgen (codec.h).
#include "message.pb-c.h"

///
/// Die Antwort auf ein Kommando (response.h): ausgepackt mit dem generierten
/// Code, wie ein Client sie liest.
///

void test_response_packt_die_antwort_auf_ein_deploy(void)
{
    RAD_CommandResponse_t response;
    memset(&response, 0, sizeof(response));
    response.command.header.type = RAD_COMMAND_TYPE_DEPLOY_UNIT;
    response.command.header.sequence = 9;
    response.command.header.user = 0x614233784B397051ull;
    response.command.command.deploy_unit.unit = 2;
    response.command.command.deploy_unit.x = 6;
    response.command.command.deploy_unit.y = 1;
    response.header = response.command.header;

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeCommandResponseToMessage(&response, false, "Feld ist besetzt", buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_COMMAND_RESPONSE, message->data_case);

    const NetCommandResponse *command_response = message->command_response;
    TEST_ASSERT_FALSE(command_response->success);
    TEST_ASSERT_EQUAL_STRING("Feld ist besetzt", command_response->description);

    const NetCommandRequest *command_request = command_response->command;
    TEST_ASSERT_EQUAL_UINT32(9, command_request->id);
    TEST_ASSERT_EQUAL_INT(NET_COMMAND_REQUEST__COMMANDS_DEPLOY, command_request->commands_case);
    TEST_ASSERT_EQUAL_UINT32(2, command_request->deploy->unit_id);
    TEST_ASSERT_EQUAL_UINT32(6, command_request->deploy->x);
    TEST_ASSERT_EQUAL_UINT32(1, command_request->deploy->y);

    net_server_message__free_unpacked(message, NULL);
}

void test_response_packt_die_antwort_auf_ein_end_turn(void)
{
    RAD_CommandResponse_t response;
    memset(&response, 0, sizeof(response));
    response.command.header.type = RAD_COMMAND_TYPE_END_TURN;
    response.command.header.sequence = 12;
    response.command.header.user = 0x614233784B397051ull;
    response.header = response.command.header;

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeCommandResponseToMessage(&response, true, "in Ordnung", buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_COMMAND_RESPONSE, message->data_case);

    const NetCommandResponse *command_response = message->command_response;
    TEST_ASSERT_TRUE(command_response->success);

    const NetCommandRequest *command_request = command_response->command;
    TEST_ASSERT_EQUAL_UINT32(12, command_request->id);
    TEST_ASSERT_EQUAL_INT(NET_COMMAND_REQUEST__COMMANDS_END_TURN, command_request->commands_case);

    net_server_message__free_unpacked(message, NULL);
}

void test_response_packt_die_antwort_auf_ein_attack(void)
{
    RAD_CommandResponse_t response;
    memset(&response, 0, sizeof(response));
    response.command.header.type = RAD_COMMAND_TYPE_ATTACK;
    response.command.header.sequence = 12;
    response.command.header.user = 0x614233784B397051ull;
    response.command.command.attack.unit = 4;
    response.command.command.attack.x = 5;
    response.command.command.attack.y = 7;
    response.header = response.command.header;

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeCommandResponseToMessage(&response, false, "Einheit hat in diesem Zug schon angegriffen",
                                              buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_COMMAND_RESPONSE, message->data_case);

    const NetCommandResponse *command_response = message->command_response;
    TEST_ASSERT_FALSE(command_response->success);
    TEST_ASSERT_EQUAL_STRING("Einheit hat in diesem Zug schon angegriffen", command_response->description);

    const NetCommandRequest *command_request = command_response->command;
    TEST_ASSERT_EQUAL_UINT32(12, command_request->id);
    TEST_ASSERT_EQUAL_INT(NET_COMMAND_REQUEST__COMMANDS_ATTACK, command_request->commands_case);
    TEST_ASSERT_EQUAL_UINT32(4, command_request->attack->unit_id);
    TEST_ASSERT_EQUAL_UINT32(5, command_request->attack->x);
    TEST_ASSERT_EQUAL_UINT32(7, command_request->attack->y);

    net_server_message__free_unpacked(message, NULL);
}

void test_response_packt_die_antwort_auf_einen_zug(void)
{
    RAD_CommandResponse_t response;
    memset(&response, 0, sizeof(response));
    response.command.header.type = RAD_COMMAND_TYPE_MOVE_UNIT;
    response.command.header.sequence = 14;
    response.command.header.user = 0x614233784B397051ull;
    response.command.command.move_unit.unit = 4;
    response.command.command.move_unit.path.number_of_steps = 2;
    response.command.command.move_unit.path.steps_to[0].x = 5;
    response.command.command.move_unit.path.steps_to[0].y = 6;
    response.command.command.move_unit.path.steps_to[1].x = 5;
    response.command.command.move_unit.path.steps_to[1].y = 7;
    response.header = response.command.header;

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeCommandResponseToMessage(&response, true, NULL, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_COMMAND_RESPONSE, message->data_case);

    const NetCommandResponse *command_response = message->command_response;
    TEST_ASSERT_TRUE(command_response->success);
    // Ohne Text geht ein leerer hinaus, nicht keiner.
    TEST_ASSERT_EQUAL_STRING("", command_response->description);

    const NetCommandRequest *command_request = command_response->command;
    TEST_ASSERT_EQUAL_UINT32(14, command_request->id);
    TEST_ASSERT_EQUAL_INT(NET_COMMAND_REQUEST__COMMANDS_MOVE, command_request->commands_case);
    TEST_ASSERT_EQUAL_UINT32(4, command_request->move->unit_id);
    TEST_ASSERT_EQUAL_size_t(2, command_request->move->n_steps);
    TEST_ASSERT_EQUAL_UINT32(5, command_request->move->steps[0]->x);
    TEST_ASSERT_EQUAL_UINT32(6, command_request->move->steps[0]->y);
    TEST_ASSERT_EQUAL_UINT32(5, command_request->move->steps[1]->x);
    TEST_ASSERT_EQUAL_UINT32(7, command_request->move->steps[1]->y);

    net_server_message__free_unpacked(message, NULL);

    // Ein Pfad aus einem Feld ist auch in der Antwort kein Zug.
    response.command.command.move_unit.path.number_of_steps = 1;
    size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT,
        RAD_SerializeCommandResponseToMessage(&response, true, NULL, buffer, sizeof(buffer), &size));
    TEST_ASSERT_EQUAL_UINT16(0, size);
}

///
/// Die Antwort auf eine Kommandoart, die command.proto nicht kennt, und eine, die
/// nicht in den Puffer passt: beide werden nicht geschrieben.
///
void test_response_packt_keine_antwort_die_nicht_geht(void)
{
    RAD_CommandResponse_t response;
    memset(&response, 0, sizeof(response));
    response.command.header.type = RAD_COMMAND_TYPE_REMOVE_UNIT;
    response.command.header.sequence = 16;
    response.command.header.user = 0x614233784B397051ull;
    response.header = response.command.header;

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE,
        RAD_SerializeCommandResponseToMessage(&response, true, "in Ordnung", buffer, sizeof(buffer), &size));
    TEST_ASSERT_EQUAL_UINT16(0, size);

    response.command.header.type = RAD_COMMAND_TYPE_END_TURN;
    uint8_t klein[4];
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL,
        RAD_SerializeCommandResponseToMessage(&response, true, "in Ordnung", klein, sizeof(klein), &size));
    TEST_ASSERT_EQUAL_UINT16(0, size);
}

///
/// Die Antwort traegt die Correlation-Id, die beim Packen im Log gilt
/// (RAD_LogCorrelationId): die der Anfrage, die sie beantwortet. Ohne Id im Log
/// bleibt das Feld leer.
///
void test_response_traegt_die_correlation_id(void)
{
    RAD_CommandResponse_t response;
    memset(&response, 0, sizeof(response));
    response.command.header.type = RAD_COMMAND_TYPE_END_TURN;
    response.command.header.sequence = 17;
    response.header = response.command.header;

    uint8_t buffer[256];
    uint16_t size = 0;
    RAD_LogSetCorrelationId("3f2a9c0e5b7d41e800000000000002a1");
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeCommandResponseToMessage(&response, true, "in Ordnung", buffer, sizeof(buffer), &size));
    RAD_LogClearCorrelationId();
    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_STRING("3f2a9c0e5b7d41e800000000000002a1", message->correlation_id);
    net_server_message__free_unpacked(message, NULL);

    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeCommandResponseToMessage(&response, true, "in Ordnung", buffer, sizeof(buffer), &size));
    message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_STRING("", message->correlation_id);
    net_server_message__free_unpacked(message, NULL);
}
