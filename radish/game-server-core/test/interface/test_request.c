#include <unity.h>
#include <stdint.h>
#include <string.h>

#include <radish/server/interface/request.h>

// Der Test sieht den generierten Code, weil er die Gegenseite spielt; die
// Header von interface/ halten ihn nach aussen verborgen (codec.h).
#include "message.pb-c.h"

///
/// Was ein Client schickt (request.h): Absender, Anfragen und Kommandos,
/// gebaut mit dem generierten Code, wie ein Client sie packt.
///

/// Liest "message" als Kommando: geht es, muss die Anfrage eines tragen.
/// "out_command" bleibt bei einem Fehler unberuehrt, wie "out_request".
static RAD_NetCodecResult_t lies_kommando(const uint8_t *message, uint16_t size, RAD_Command_t *out_command)
{
    RAD_Request_t request;
    const RAD_NetCodecResult_t result = RAD_ParseRequestFromMessage(message, size, &request);
    if(result == RAD_NET_CODEC_OK)
    {
        TEST_ASSERT_EQUAL_INT(RAD_REQUEST_COMMAND, request.kind);
        *out_command = request.command;
    }
    return result;
}

/// Liest "message" und liefert ihren Zweig; die Nachricht muss lesbar sein.
static RAD_RequestKind_t zweig(const uint8_t *message, uint16_t size)
{
    RAD_Request_t request;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, RAD_ParseRequestFromMessage(message, size, &request));
    return request.kind;
}

///
/// Das Aufstellen auf der Strecke (NetDeployCommand, protobuf/command.proto): aus
/// einer Nachricht wird ein RAD_CommandDeployUnit_t, und die Antwort traegt es
/// zurueck.
///

/// Packt ein Deploy, wie ein Client es schickt, nach "buffer"; liefert die Laenge.
static uint16_t packe_deploy(uint8_t *buffer, size_t capacity, uint32_t unit, uint32_t x, uint32_t y)
{
    NetDeployCommand deploy = NET_DEPLOY_COMMAND__INIT;
    deploy.unit_id = unit;
    deploy.x = x;
    deploy.y = y;

    NetCommandRequest command_request = NET_COMMAND_REQUEST__INIT;
    command_request.id = 7;
    command_request.commands_case = NET_COMMAND_REQUEST__COMMANDS_DEPLOY;
    command_request.deploy = &deploy;

    NetUserRequest request = NET_USER_REQUEST__INIT;
    request.data_case = NET_USER_REQUEST__DATA_COMMAND_REQUEST;
    request.command_request = &command_request;

    const size_t size = net_user_request__get_packed_size(&request);
    TEST_ASSERT_TRUE(size <= capacity);
    return (uint16_t)net_user_request__pack(&request, buffer);
}

void test_request_liest_ein_deploy_kommando(void)
{
    uint8_t buffer[256];
    // Die Id braucht alle 64 Bit -- die gepackte Kennung "aB3xK9pQ".
    const uint16_t size = packe_deploy(buffer, sizeof(buffer), 3, 4, 5);

    RAD_Command_t command;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, lies_kommando(buffer, size, &command));

    TEST_ASSERT_EQUAL_INT(RAD_COMMAND_TYPE_DEPLOY_UNIT, command.header.type);
    TEST_ASSERT_EQUAL_UINT64(7, command.header.sequence);
    // Einen Absender traegt das Kommando nicht; ihn setzt der Aufrufer.
    TEST_ASSERT_EQUAL_UINT64(RAD_USER_NONE, command.header.user);
    TEST_ASSERT_EQUAL_INT(3, command.command.deploy_unit.unit);
    TEST_ASSERT_EQUAL_INT(4, command.command.deploy_unit.x);
    TEST_ASSERT_EQUAL_INT(5, command.command.deploy_unit.y);
}

void test_request_lehnt_ein_feld_jenseits_von_int16_ab(void)
{
    uint8_t buffer[256];
    const uint16_t size = packe_deploy(buffer, sizeof(buffer), 3, 40000, 0);

    RAD_Command_t command;
    memset(&command, 0x5A, sizeof(command));
    RAD_Command_t vorher = command;

    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE, lies_kommando(buffer, size, &command));
    TEST_ASSERT_EQUAL_MEMORY(&vorher, &command, sizeof(command));
}

///
/// Die Anfrage nach den Reserven (NetDiscoverReserveRequest): erkannt wird sie an
/// ihrem Zweig, und alles andere ist sie nicht.
///
void test_request_erkennt_die_reserve_anfrage(void)
{
    NetDiscoverReserveRequest reserve = NET_DISCOVER_RESERVE_REQUEST__INIT;
    NetUserRequest request = NET_USER_REQUEST__INIT;
    request.data_case = NET_USER_REQUEST__DATA_DISCOVER_RESERVE_REQUEST;
    request.discover_reserve_request = &reserve;

    uint8_t buffer[64];
    TEST_ASSERT_TRUE(net_user_request__get_packed_size(&request) <= sizeof(buffer));
    const uint16_t size = (uint16_t)net_user_request__pack(&request, buffer);

    TEST_ASSERT_EQUAL_INT(RAD_REQUEST_DISCOVER_RESERVE, zweig(buffer, size));

    // Und ein Kommando ist keine Reserve-Anfrage.
    uint8_t deploy[256];
    const uint16_t deploy_size = packe_deploy(deploy, sizeof(deploy), 3, 4, 5);
    TEST_ASSERT_EQUAL_INT(RAD_REQUEST_COMMAND, zweig(deploy, deploy_size));
}

///
/// Der Absender vor der Nutzlast (RAD_ParseSenderFromMessage): 8 Byte Big-Endian,
/// vom Backend gesetzt, und dahinter die NetUserRequest.
///
void test_request_trennt_den_absender_ab(void)
{
    uint8_t buffer[256];
    // Wie das Backend sie baut: erst die Spieler-Id, dann was der Client schickte.
    const uint8_t id[8] = { 0x61, 0x42, 0x33, 0x78, 0x4B, 0x39, 0x70, 0x51 };
    memcpy(buffer, id, sizeof(id));
    const uint16_t size = packe_deploy(buffer + 8, sizeof(buffer) - 8, 3, 4, 5);

    RAD_UserId_t sender = RAD_USER_NONE;
    const uint8_t *payload = NULL;
    uint16_t payload_size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_ParseSenderFromMessage(buffer, (uint16_t)(size + 8), &sender, &payload, &payload_size));
    TEST_ASSERT_EQUAL_UINT64(0x614233784B397051ull, sender);
    TEST_ASSERT_EQUAL_PTR(buffer + 8, payload);
    TEST_ASSERT_EQUAL_UINT16(size, payload_size);

    // Die Nutzlast ist die Anfrage des Clients, unveraendert lesbar.
    RAD_Command_t command;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, lies_kommando(payload, payload_size, &command));
    TEST_ASSERT_EQUAL_INT(RAD_COMMAND_TYPE_DEPLOY_UNIT, command.header.type);

    // Genau 8 Byte sind ein Absender ohne Nutzlast; weniger sind keiner.
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, RAD_ParseSenderFromMessage(buffer, 8, &sender, &payload, &payload_size));
    TEST_ASSERT_EQUAL_UINT16(0, payload_size);

    sender = 42;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_NO_SENDER, RAD_ParseSenderFromMessage(buffer, 7, &sender, &payload, &payload_size));
    TEST_ASSERT_EQUAL_UINT64(42, sender);
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_NO_SENDER, RAD_ParseSenderFromMessage(NULL, 16, &sender, &payload, &payload_size));
}

///
/// Die Reserve-Anfrage, wie ein Client sie schickt: genau die zwei Bytes 1A 00
/// (Feld 3 der NetUserRequest, eingebettet und leer). Auszupacken ohne undefiniertes
/// Verhalten -- unter UBSan geprueft --, weil NetDiscoverReserveRequest ein Feld hat
/// (protobuf/discover.proto).
///
void test_request_liest_die_leere_reserve_anfrage(void)
{
    const uint8_t request[] = { 0x1A, 0x00 };

    TEST_ASSERT_EQUAL_INT(RAD_REQUEST_DISCOVER_RESERVE, zweig(request, sizeof(request)));
}

///
/// Das Abgeben, wie ein Client es schickt: NetCommandRequest (Feld 1) mit einem
/// leeren end_turn (Feld 4), die Sequenznummer 0 faellt weg -- 0A 02 22 00.
/// Auszupacken ohne undefiniertes Verhalten, weil NetEndTurnCommand ein Feld hat
/// (protobuf/command.proto), wie bei der leeren Reserve-Anfrage.
///
void test_request_liest_das_leere_abgeben(void)
{
    const uint8_t request[] = { 0x0A, 0x02, 0x22, 0x00 };

    RAD_Command_t command;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, lies_kommando(request, sizeof(request), &command));
    TEST_ASSERT_EQUAL_INT(RAD_COMMAND_TYPE_END_TURN, command.header.type);
    TEST_ASSERT_EQUAL_UINT64(0, command.header.sequence);
}

///
/// Das Abgeben auf der Strecke (NetEndTurnCommand): nur ein Kopf, hin wie
/// zurueck.
///
void test_request_liest_ein_end_turn_kommando(void)
{
    NetEndTurnCommand end_turn = NET_END_TURN_COMMAND__INIT;

    NetCommandRequest command_request = NET_COMMAND_REQUEST__INIT;
    command_request.id = 11;
    command_request.commands_case = NET_COMMAND_REQUEST__COMMANDS_END_TURN;
    command_request.end_turn = &end_turn;

    NetUserRequest request = NET_USER_REQUEST__INIT;
    request.data_case = NET_USER_REQUEST__DATA_COMMAND_REQUEST;
    request.command_request = &command_request;

    uint8_t buffer[64];
    TEST_ASSERT_TRUE(net_user_request__get_packed_size(&request) <= sizeof(buffer));
    const uint16_t size = (uint16_t)net_user_request__pack(&request, buffer);

    RAD_Command_t command;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, lies_kommando(buffer, size, &command));
    TEST_ASSERT_EQUAL_INT(RAD_COMMAND_TYPE_END_TURN, command.header.type);
    TEST_ASSERT_EQUAL_UINT64(11, command.header.sequence);
    // Einen Absender traegt das Kommando nicht; ihn setzt der Aufrufer.
    TEST_ASSERT_EQUAL_UINT64(RAD_USER_NONE, command.header.user);
}

///
/// Die Anfrage nach allen Einheiten (NetDiscoverUnitsRequest): erkannt an ihrem
/// Zweig, und weder Reserve-Anfrage noch Kommando.
///
void test_request_erkennt_die_einheiten_anfrage(void)
{
    NetDiscoverUnitsRequest units = NET_DISCOVER_UNITS_REQUEST__INIT;
    NetUserRequest request = NET_USER_REQUEST__INIT;
    request.data_case = NET_USER_REQUEST__DATA_DISCOVER_UNITS_REQUEST;
    request.discover_units_request = &units;

    uint8_t buffer[64];
    TEST_ASSERT_TRUE(net_user_request__get_packed_size(&request) <= sizeof(buffer));
    const uint16_t size = (uint16_t)net_user_request__pack(&request, buffer);

    TEST_ASSERT_EQUAL_INT(RAD_REQUEST_DISCOVER_UNITS, zweig(buffer, size));

    // Und eine Reserve-Anfrage ist keine Einheiten-Anfrage.
    NetDiscoverReserveRequest reserve = NET_DISCOVER_RESERVE_REQUEST__INIT;
    NetUserRequest reserve_request = NET_USER_REQUEST__INIT;
    reserve_request.data_case = NET_USER_REQUEST__DATA_DISCOVER_RESERVE_REQUEST;
    reserve_request.discover_reserve_request = &reserve;
    const uint16_t reserve_size = (uint16_t)net_user_request__pack(&reserve_request, buffer);
    TEST_ASSERT_EQUAL_INT(RAD_REQUEST_DISCOVER_RESERVE, zweig(buffer, reserve_size));
}

///
/// Der Angriff auf der Strecke (NetAttackCommand, protobuf/command.proto): aus
/// einer Nachricht wird ein RAD_CommandAttack_t mit Zielfeld, und die Antwort
/// traegt es zurueck.
///

/// Packt einen Angriff, wie ein Client ihn schickt, nach "buffer"; liefert die Laenge.
static uint16_t packe_angriff(uint8_t *buffer, size_t capacity, uint32_t unit, uint32_t x, uint32_t y)
{
    NetAttackCommand attack = NET_ATTACK_COMMAND__INIT;
    attack.unit_id = unit;
    attack.x = x;
    attack.y = y;

    NetCommandRequest command_request = NET_COMMAND_REQUEST__INIT;
    command_request.id = 11;
    command_request.commands_case = NET_COMMAND_REQUEST__COMMANDS_ATTACK;
    command_request.attack = &attack;

    NetUserRequest request = NET_USER_REQUEST__INIT;
    request.data_case = NET_USER_REQUEST__DATA_COMMAND_REQUEST;
    request.command_request = &command_request;

    const size_t size = net_user_request__get_packed_size(&request);
    TEST_ASSERT_TRUE(size <= capacity);
    return (uint16_t)net_user_request__pack(&request, buffer);
}

void test_request_liest_ein_attack_kommando(void)
{
    uint8_t buffer[256];
    const uint16_t size = packe_angriff(buffer, sizeof(buffer), 3, 6, 2);

    RAD_Command_t command;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, lies_kommando(buffer, size, &command));

    TEST_ASSERT_EQUAL_INT(RAD_COMMAND_TYPE_ATTACK, command.header.type);
    TEST_ASSERT_EQUAL_UINT64(11, command.header.sequence);
    // Einen Absender traegt das Kommando nicht; ihn setzt der Aufrufer.
    TEST_ASSERT_EQUAL_UINT64(RAD_USER_NONE, command.header.user);
    TEST_ASSERT_EQUAL_INT(3, command.command.attack.unit);
    TEST_ASSERT_EQUAL_INT(6, command.command.attack.x);
    TEST_ASSERT_EQUAL_INT(2, command.command.attack.y);
}

void test_request_lehnt_ein_angriffsziel_jenseits_von_int16_ab(void)
{
    uint8_t buffer[256];
    const uint16_t size = packe_angriff(buffer, sizeof(buffer), 3, 0, 40000);

    RAD_Command_t command;
    memset(&command, 0x5A, sizeof(command));
    RAD_Command_t vorher = command;

    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE, lies_kommando(buffer, size, &command));
    TEST_ASSERT_EQUAL_MEMORY(&vorher, &command, sizeof(command));
}

///
/// Der Zug auf der Strecke (NetMoveCommand): Feld fuer Feld in den Pfad des
/// Kommandos, und die Antwort traegt ihn zurueck. Zwei bis RAD_PATH_MAX_STEPS
/// Felder, wie beim Client.
///

/// Packt einen Zug ueber "number_of_steps" Felder (x, 1), (x+1, 1), ... nach
/// "buffer"; liefert die Laenge.
static uint16_t packe_zug(uint8_t *buffer, size_t capacity, uint32_t unit, size_t number_of_steps)
{
    NetMoveCommandStep steps[RAD_PATH_MAX_STEPS + 1];
    NetMoveCommandStep *step_pointers[RAD_PATH_MAX_STEPS + 1];
    TEST_ASSERT_TRUE(number_of_steps <= RAD_PATH_MAX_STEPS + 1);
    for(size_t i = 0; i < number_of_steps; ++i)
    {
        net_move_command_step__init(&steps[i]);
        steps[i].x = (uint32_t)(2 + i);
        steps[i].y = 1;
        step_pointers[i] = &steps[i];
    }

    NetMoveCommand move = NET_MOVE_COMMAND__INIT;
    move.unit_id = unit;
    move.n_steps = number_of_steps;
    move.steps = step_pointers;

    NetCommandRequest command_request = NET_COMMAND_REQUEST__INIT;
    command_request.id = 13;
    command_request.commands_case = NET_COMMAND_REQUEST__COMMANDS_MOVE;
    command_request.move = &move;

    NetUserRequest request = NET_USER_REQUEST__INIT;
    request.data_case = NET_USER_REQUEST__DATA_COMMAND_REQUEST;
    request.command_request = &command_request;

    const size_t size = net_user_request__get_packed_size(&request);
    TEST_ASSERT_TRUE(size <= capacity);
    return (uint16_t)net_user_request__pack(&request, buffer);
}

void test_request_liest_ein_move_kommando(void)
{
    uint8_t buffer[256];
    const uint16_t size = packe_zug(buffer, sizeof(buffer), 4, 3);

    RAD_Command_t command;
    memset(&command, 0x5A, sizeof(command));
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, lies_kommando(buffer, size, &command));

    TEST_ASSERT_EQUAL_INT(RAD_COMMAND_TYPE_MOVE_UNIT, command.header.type);
    TEST_ASSERT_EQUAL_UINT64(13, command.header.sequence);
    // Einen Absender traegt das Kommando nicht; ihn setzt der Aufrufer.
    TEST_ASSERT_EQUAL_UINT64(RAD_USER_NONE, command.header.user);
    TEST_ASSERT_EQUAL_INT(4, command.command.move_unit.unit);
    TEST_ASSERT_EQUAL_INT(3, command.command.move_unit.path.number_of_steps);
    TEST_ASSERT_EQUAL_INT(2, command.command.move_unit.path.steps_to[0].x);
    TEST_ASSERT_EQUAL_INT(1, command.command.move_unit.path.steps_to[0].y);
    TEST_ASSERT_EQUAL_INT(3, command.command.move_unit.path.steps_to[1].x);
    TEST_ASSERT_EQUAL_INT(4, command.command.move_unit.path.steps_to[2].x);

    // Die ungenutzten Plaetze sind genullt, nicht was vorher im Speicher stand:
    // dasselbe Kommando ergibt immer dieselbe Struktur.
    TEST_ASSERT_EQUAL_INT(0, command.command.move_unit.path.steps_to[3].x);
    TEST_ASSERT_EQUAL_INT(0, command.command.move_unit.path.steps_to[RAD_PATH_MAX_STEPS - 1].y);
}

void test_request_lehnt_einen_zug_mit_falscher_schrittzahl_ab(void)
{
    uint8_t buffer[512];
    RAD_Command_t command;
    memset(&command, 0x5A, sizeof(command));
    RAD_Command_t vorher = command;

    // Ein Feld ist der Standort und kein Zug.
    uint16_t size = packe_zug(buffer, sizeof(buffer), 4, 1);
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT, lies_kommando(buffer, size, &command));
    TEST_ASSERT_EQUAL_MEMORY(&vorher, &command, sizeof(command));

    // Mehr als RAD_PATH_MAX_STEPS passen nicht in den Pfad.
    size = packe_zug(buffer, sizeof(buffer), 4, RAD_PATH_MAX_STEPS + 1);
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT, lies_kommando(buffer, size, &command));
    TEST_ASSERT_EQUAL_MEMORY(&vorher, &command, sizeof(command));

    // Genau RAD_PATH_MAX_STEPS gehen noch.
    size = packe_zug(buffer, sizeof(buffer), 4, RAD_PATH_MAX_STEPS);
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, lies_kommando(buffer, size, &command));
    TEST_ASSERT_EQUAL_INT(RAD_PATH_MAX_STEPS, command.command.move_unit.path.number_of_steps);
}

///
/// Die Discover-Anfrage (NetDiscoverRequest): der Ausschnitt kommt unveraendert
/// an, und ein Kommando ist sie nicht.
///
void test_request_liest_eine_discover_anfrage(void)
{
    NetDiscoverRequest discover_request = NET_DISCOVER_REQUEST__INIT;
    discover_request.x = 3;
    discover_request.y = 4;
    discover_request.w = 10;
    discover_request.h = 12;

    NetUserRequest request = NET_USER_REQUEST__INIT;
    request.data_case = NET_USER_REQUEST__DATA_DISCOVER_REQUEST;
    request.discover_request = &discover_request;

    uint8_t buffer[64];
    TEST_ASSERT_TRUE(net_user_request__get_packed_size(&request) <= sizeof(buffer));
    const uint16_t size = (uint16_t)net_user_request__pack(&request, buffer);

    RAD_Request_t gelesen;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, RAD_ParseRequestFromMessage(buffer, size, &gelesen));
    TEST_ASSERT_EQUAL_INT(RAD_REQUEST_DISCOVER, gelesen.kind);
    TEST_ASSERT_EQUAL_UINT32(3, gelesen.discover.x);
    TEST_ASSERT_EQUAL_UINT32(4, gelesen.discover.y);
    TEST_ASSERT_EQUAL_UINT32(10, gelesen.discover.w);
    TEST_ASSERT_EQUAL_UINT32(12, gelesen.discover.h);

    // Das Kommando gehoert nicht zum Zweig und ist genullt.
    TEST_ASSERT_EQUAL_INT(RAD_COMMAND_TYPE_NONE, gelesen.command.header.type);

    // Und ein Kommando ist keine Discover-Anfrage.
    uint8_t deploy[256];
    const uint16_t deploy_size = packe_deploy(deploy, sizeof(deploy), 3, 4, 5);
    TEST_ASSERT_EQUAL_INT(RAD_REQUEST_COMMAND, zweig(deploy, deploy_size));
}

///
/// Bytes, die keine NetUserRequest sind: abgelehnt, ohne den Server anzuhalten, und
/// ohne etwas zu schreiben.
///
void test_request_verwirft_kaputte_bytes(void)
{
    // Feld 1, laengenbegrenzt, verspricht 5 Byte und bringt eines.
    const uint8_t kaputt[] = { 0x0A, 0x05, 0x01 };

    RAD_Request_t request;
    memset(&request, 0x5A, sizeof(request));
    RAD_Request_t vorher = request;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_DECODE_FAILED, RAD_ParseRequestFromMessage(kaputt, sizeof(kaputt), &request));
    TEST_ASSERT_EQUAL_MEMORY(&vorher, &request, sizeof(request));
}

///
/// Eine NetUserRequest ganz ohne Zweig -- hier null Bytes, die protobuf-c als leere
/// Nachricht liest: lesbar, aber keine Anfrage.
///
void test_request_lehnt_eine_anfrage_ohne_zweig_ab(void)
{
    const uint8_t leer[1] = { 0 };

    RAD_Request_t request;
    memset(&request, 0x5A, sizeof(request));
    RAD_Request_t vorher = request;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE, RAD_ParseRequestFromMessage(leer, 0, &request));
    TEST_ASSERT_EQUAL_MEMORY(&vorher, &request, sizeof(request));
}

///
/// Ein NetCommandRequest ohne gesetzten Zweig: lesbar, aber kein Kommando, das
/// sich in ein RAD_Command_t uebersetzen laesst.
///
void test_request_lehnt_ein_kommando_ohne_zweig_ab(void)
{
    NetCommandRequest command_request = NET_COMMAND_REQUEST__INIT;
    command_request.id = 15;

    NetUserRequest request = NET_USER_REQUEST__INIT;
    request.data_case = NET_USER_REQUEST__DATA_COMMAND_REQUEST;
    request.command_request = &command_request;

    uint8_t buffer[64];
    TEST_ASSERT_TRUE(net_user_request__get_packed_size(&request) <= sizeof(buffer));
    const uint16_t size = (uint16_t)net_user_request__pack(&request, buffer);

    RAD_Command_t command;
    memset(&command, 0x5A, sizeof(command));
    RAD_Command_t vorher = command;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE, lies_kommando(buffer, size, &command));
    TEST_ASSERT_EQUAL_MEMORY(&vorher, &command, sizeof(command));
}

///
/// Die Correlation-Id der Anfrage (NetUserRequest.correlation_id): sie kommt vom
/// Client, also von aussen, und wird nur uebernommen, wenn sie das Format des Logs
/// hat -- 32 Hex-Zeichen in Kleinbuchstaben. Alles andere zaehlt wie keine Id; die
/// Anfrage selbst gilt trotzdem.
///

/// Packt eine Reserve-Anfrage mit der Correlation-Id "id" (NULL: ohne) und liest sie.
static RAD_Request_t lies_mit_correlation_id(const char *id)
{
    NetDiscoverReserveRequest reserve = NET_DISCOVER_RESERVE_REQUEST__INIT;
    NetUserRequest request = NET_USER_REQUEST__INIT;
    request.data_case = NET_USER_REQUEST__DATA_DISCOVER_RESERVE_REQUEST;
    request.discover_reserve_request = &reserve;
    if(id != NULL)
    {
        request.correlation_id = (char *)id;
    }

    uint8_t buffer[128];
    TEST_ASSERT_TRUE(net_user_request__get_packed_size(&request) <= sizeof(buffer));
    const uint16_t size = (uint16_t)net_user_request__pack(&request, buffer);

    RAD_Request_t parsed;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, RAD_ParseRequestFromMessage(buffer, size, &parsed));
    TEST_ASSERT_EQUAL_INT(RAD_REQUEST_DISCOVER_RESERVE, parsed.kind);
    return parsed;
}

void test_request_liest_die_correlation_id(void)
{
    const RAD_Request_t request = lies_mit_correlation_id("3f2a9c0e5b7d41e800000000000002a1");
    TEST_ASSERT_EQUAL_STRING("3f2a9c0e5b7d41e800000000000002a1", request.correlation_id);
}

void test_request_ohne_correlation_id_bleibt_sie_leer(void)
{
    TEST_ASSERT_EQUAL_STRING("", lies_mit_correlation_id(NULL).correlation_id);
    TEST_ASSERT_EQUAL_STRING("", lies_mit_correlation_id("").correlation_id);
}

void test_request_verwirft_eine_ungueltige_correlation_id(void)
{
    TEST_ASSERT_EQUAL_STRING_MESSAGE("", lies_mit_correlation_id("3f2a9c0e5b7d41e8").correlation_id, "zu kurz");
    TEST_ASSERT_EQUAL_STRING_MESSAGE("", lies_mit_correlation_id("3f2a9c0e5b7d41e800000000000002a10").correlation_id, "zu lang");
    TEST_ASSERT_EQUAL_STRING_MESSAGE("", lies_mit_correlation_id("3F2A9C0E5B7D41E800000000000002A1").correlation_id, "Grossbuchstaben");
    TEST_ASSERT_EQUAL_STRING_MESSAGE("", lies_mit_correlation_id("3f2a9c0e5b7d41e8000000000000][\n1").correlation_id, "Zeichen fuers Log");
}
