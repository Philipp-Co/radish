#include <unity.h>
#include <stdint.h>
#include <string.h>

#include <radish/server/interface/event.h>
#include <radish/logging/logging.h>

// Der Test sieht den generierten Code, weil er die Gegenseite spielt; die
// Header von interface/ halten ihn nach aussen verborgen (codec.h).
#include "message.pb-c.h"

///
/// Die Ereignisse des Spiels als Nachrichten (event.h): ausgepackt mit dem
/// generierten Code, wie ein Client sie liest.
///

void test_event_packt_eine_einheit_der_reserve(void)
{
    RAD_Unit_t unit;
    memset(&unit, 0, sizeof(unit));
    unit.id = 5;
    unit.owner = 0x614233784B397051ull;
    unit.state = RAD_UNIT_STATE_RESERVE;
    // Der laengste Name, den eine Einheit tragen kann.
    memset(unit.name, 'T', RAD_UNIT_NAME_MAX - 1);
    // Und der laengste Bild-Schluessel.
    memset(unit.sprite, 's', RAD_UNIT_SPRITE_KEY_MAX - 1);
    unit.number_of_members = 10;

    // Ein Ringpuffer-Platz (1024 Byte, ZUC_RING_BUFFER_SLOT_SIZE) reicht mit Abstand.
    uint8_t buffer[1024];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeReserveUnitEventToMessage(&unit, buffer, sizeof(buffer), &size));
    TEST_ASSERT_TRUE(size < 128);

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_EVENT, message->data_case);
    TEST_ASSERT_EQUAL_INT(NET_EVENT__EVENT_GAME, message->event->event_case);

    const NetGameEvent *game_event = message->event->game;
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_RESERVE_UNIT, game_event->event_case);

    const NetUnit *net_unit = game_event->reserve_unit->unit;
    TEST_ASSERT_EQUAL_UINT32(5, net_unit->unit_id);
    TEST_ASSERT_EQUAL_UINT64(0x614233784B397051ull, net_unit->owner_id);
    TEST_ASSERT_EQUAL_STRING(unit.name, net_unit->name);
    TEST_ASSERT_EQUAL_STRING(unit.sprite, net_unit->sprite);
    TEST_ASSERT_EQUAL_UINT32(10, net_unit->number_of_members);

    net_server_message__free_unpacked(message, NULL);

    // Zu wenig Platz: abgelehnt, ohne zu schreiben.
    uint8_t klein[8];
    size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL,
        RAD_SerializeReserveUnitEventToMessage(&unit, klein, sizeof(klein), &size));
    TEST_ASSERT_EQUAL_UINT16(0, size);
}

///
/// Eine aufgestellte Einheit (NetUnitDeployedEvent): dieselbe Einheit wie in der
/// Reserve, dazu das Feld, auf dem sie jetzt steht.
///
void test_event_packt_eine_aufgestellte_einheit(void)
{
    RAD_Unit_t unit;
    memset(&unit, 0, sizeof(unit));
    unit.id = 5;
    unit.owner = 0x614233784B397051ull;
    unit.state = RAD_UNIT_STATE_DEPLOYED;
    memset(unit.name, 'T', RAD_UNIT_NAME_MAX - 1);
    // Und der laengste Bild-Schluessel.
    memset(unit.sprite, 's', RAD_UNIT_SPRITE_KEY_MAX - 1);
    unit.number_of_members = 10;

    uint8_t buffer[1024];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitDeployedEventToMessage(&unit, 3, 7, buffer, sizeof(buffer), &size));
    TEST_ASSERT_TRUE(size < 128);

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_EVENT, message->data_case);
    TEST_ASSERT_EQUAL_INT(NET_EVENT__EVENT_GAME, message->event->event_case);

    const NetGameEvent *game_event = message->event->game;
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_UNIT_DEPLOYED, game_event->event_case);
    TEST_ASSERT_EQUAL_UINT32(3, game_event->unit_deployed->x);
    TEST_ASSERT_EQUAL_UINT32(7, game_event->unit_deployed->y);

    const NetUnit *net_unit = game_event->unit_deployed->unit;
    TEST_ASSERT_NOT_NULL(net_unit);
    TEST_ASSERT_EQUAL_UINT32(5, net_unit->unit_id);
    TEST_ASSERT_EQUAL_UINT64(0x614233784B397051ull, net_unit->owner_id);
    TEST_ASSERT_EQUAL_STRING(unit.name, net_unit->name);
    TEST_ASSERT_EQUAL_STRING(unit.sprite, net_unit->sprite);
    TEST_ASSERT_EQUAL_UINT32(10, net_unit->number_of_members);

    net_server_message__free_unpacked(message, NULL);

    // Zu wenig Platz: abgelehnt, ohne zu schreiben.
    uint8_t klein[8];
    size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL,
        RAD_SerializeUnitDeployedEventToMessage(&unit, 3, 7, klein, sizeof(klein), &size));
    TEST_ASSERT_EQUAL_UINT16(0, size);
}

void test_event_packt_eine_einheit(void)
{
    RAD_Unit_t unit;
    memset(&unit, 0, sizeof(unit));
    unit.id = 4;
    unit.owner = 0x614233784B397051ull;
    unit.state = RAD_UNIT_STATE_DEPLOYED;
    strcpy(unit.name, "Trupp");
    strcpy(unit.sprite, "heavy_tank");
    unit.number_of_members = 3;

    uint8_t buffer[1024];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitEventToMessage(&unit, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_EVENT, message->data_case);
    TEST_ASSERT_EQUAL_INT(NET_EVENT__EVENT_GAME, message->event->event_case);

    const NetGameEvent *game_event = message->event->game;
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_UNIT, game_event->event_case);

    const NetUnit *net_unit = game_event->unit->unit;
    TEST_ASSERT_EQUAL_UINT32(4, net_unit->unit_id);
    TEST_ASSERT_EQUAL_UINT64(0x614233784B397051ull, net_unit->owner_id);
    TEST_ASSERT_EQUAL_STRING("Trupp", net_unit->name);
    TEST_ASSERT_EQUAL_STRING("heavy_tank", net_unit->sprite);
    TEST_ASSERT_EQUAL_UINT32(3, net_unit->number_of_members);

    net_server_message__free_unpacked(message, NULL);
}

///
/// Die Einheit vollstaendig (NetUnit mit Mitgliedern und Waffen): alles, was
/// sie ausmacht, kommt in der einen Nachricht an.
///
void test_event_packt_die_ganze_einheit(void)
{
    RAD_Unit_t unit;
    memset(&unit, 0, sizeof(unit));
    unit.id = 6;
    unit.owner = 0x614233784B397051ull;
    strcpy(unit.name, "Sturmtrupp");
    unit.movement = 4;
    unit.transport_capacity = 2;
    unit.can_capture = true;
    unit.number_of_members = 2;
    // Im laufenden Zug gezogen, aber noch nicht angegriffen.
    unit.turn.moved = 1;
    unit.conditions.prepared = 1;

    RAD_UnitMember_t *offizier = &unit.members[0];
    strcpy(offizier->profile, "Offizier");
    offizier->health = 7;
    offizier->health_max = 10;
    offizier->armor = 2;
    offizier->toughness = 5;
    offizier->strength = 3;
    offizier->accuracy = 4;

    RAD_UnitMember_t *grenadier = &unit.members[1];
    strcpy(grenadier->profile, "Grenadier");
    grenadier->health = 8;
    grenadier->number_of_weapons = 2;
    strcpy(grenadier->weapons[0].name, "Gewehr");
    grenadier->weapons[0].weapon_class = RAD_WEAPON_CLASS_STANDARD;
    grenadier->weapons[0].shots = 2;
    grenadier->weapons[0].strength = 3;
    grenadier->weapons[0].min_range = 0;
    grenadier->weapons[0].max_range = 24;
    grenadier->weapons[0].penetration = 1;
    strcpy(grenadier->weapons[1].name, "Granate");
    grenadier->weapons[1].weapon_class = RAD_WEAPON_CLASS_HEAVY;
    grenadier->weapons[1].requires_preparation = true;
    grenadier->weapons[1].indirect_fire = true;
    grenadier->weapons[1].min_range = 2;
    grenadier->weapons[1].max_range = 6;

    uint8_t buffer[1024];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitEventToMessage(&unit, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    const NetUnit *net_unit = message->event->game->unit->unit;

    TEST_ASSERT_EQUAL_UINT32(6, net_unit->unit_id);
    TEST_ASSERT_EQUAL_STRING("Sturmtrupp", net_unit->name);
    TEST_ASSERT_EQUAL_UINT32(4, net_unit->movement);
    TEST_ASSERT_EQUAL_UINT32(2, net_unit->transport_capacity);
    TEST_ASSERT_TRUE(net_unit->can_capture);
    TEST_ASSERT_EQUAL_size_t(2, net_unit->n_members);
    TEST_ASSERT_FALSE(net_unit->deployed);
    TEST_ASSERT_TRUE(net_unit->moved);
    TEST_ASSERT_FALSE(net_unit->attacked);
    TEST_ASSERT_TRUE(net_unit->prepared);

    const NetUnitMember *erstes = net_unit->members[0];
    TEST_ASSERT_EQUAL_STRING("Offizier", erstes->profile);
    TEST_ASSERT_EQUAL_UINT32(7, erstes->health);
    TEST_ASSERT_EQUAL_UINT32(10, erstes->health_max);
    TEST_ASSERT_EQUAL_UINT32(2, erstes->armor);
    TEST_ASSERT_EQUAL_UINT32(5, erstes->toughness);
    TEST_ASSERT_EQUAL_UINT32(3, erstes->strength);
    TEST_ASSERT_EQUAL_UINT32(4, erstes->accuracy);
    TEST_ASSERT_EQUAL_size_t(0, erstes->n_weapons);

    const NetUnitMember *zweites = net_unit->members[1];
    TEST_ASSERT_EQUAL_STRING("Grenadier", zweites->profile);
    TEST_ASSERT_EQUAL_size_t(2, zweites->n_weapons);
    TEST_ASSERT_EQUAL_STRING("Gewehr", zweites->weapons[0]->name);
    TEST_ASSERT_EQUAL_UINT32(2, zweites->weapons[0]->shots);
    TEST_ASSERT_EQUAL_UINT32(3, zweites->weapons[0]->strength);
    TEST_ASSERT_EQUAL_UINT32(24, zweites->weapons[0]->max_range);
    TEST_ASSERT_EQUAL_UINT32(1, zweites->weapons[0]->penetration);
    TEST_ASSERT_FALSE(zweites->weapons[0]->requires_preparation);
    TEST_ASSERT_TRUE(zweites->weapons[1]->requires_preparation);
    TEST_ASSERT_FALSE(zweites->weapons[0]->indirect_fire);
    TEST_ASSERT_TRUE(zweites->weapons[1]->indirect_fire);
    TEST_ASSERT_EQUAL_STRING("Granate", zweites->weapons[1]->name);
    TEST_ASSERT_EQUAL_UINT32(RAD_WEAPON_CLASS_HEAVY, zweites->weapons[1]->weapon_class);
    TEST_ASSERT_EQUAL_UINT32(2, zweites->weapons[1]->min_range);
    TEST_ASSERT_EQUAL_UINT32(6, zweites->weapons[1]->max_range);

    net_server_message__free_unpacked(message, NULL);
}

///
/// Ein Zug als Ereignis (NetUnitMovedEvent): die Id der Einheit und der Weg,
/// den sie wirklich gegangen ist, Feld fuer Feld. Unter zwei Feldern ist es
/// kein Zug.
///
void test_event_packt_einen_zug(void)
{
    const RAD_Path_t weg = {
        .steps_to = { { .x = 2, .y = 3 }, { .x = 3, .y = 3 }, { .x = 3, .y = 4 } },
        .number_of_steps = 3
    };

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitMovedEventToMessage(5, &weg, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_EVENT, message->data_case);
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_UNIT_MOVED, message->event->game->event_case);

    const NetUnitMovedEvent *zug = message->event->game->unit_moved;
    TEST_ASSERT_EQUAL_UINT32(5, zug->unit_id);
    TEST_ASSERT_EQUAL_size_t(3, zug->n_steps);
    TEST_ASSERT_EQUAL_UINT32(2, zug->steps[0]->x);
    TEST_ASSERT_EQUAL_UINT32(3, zug->steps[0]->y);
    TEST_ASSERT_EQUAL_UINT32(3, zug->steps[1]->x);
    TEST_ASSERT_EQUAL_UINT32(3, zug->steps[1]->y);
    TEST_ASSERT_EQUAL_UINT32(3, zug->steps[2]->x);
    TEST_ASSERT_EQUAL_UINT32(4, zug->steps[2]->y);

    net_server_message__free_unpacked(message, NULL);

    // Ein Feld ist der Standort und kein Zug.
    const RAD_Path_t stehen = { .steps_to = { { .x = 2, .y = 3 } }, .number_of_steps = 1 };
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT,
        RAD_SerializeUnitMovedEventToMessage(5, &stehen, buffer, sizeof(buffer), &size));
}

///
/// Ein Angriff als Ereignis (NetUnitAttackedEvent): wer, auf welches Feld und
/// was er bewirkt hat.
///
void test_event_packt_einen_angriff(void)
{
    const RAD_AttackResult_t result = {
        .attacker = 7, .target = 9, .x = 4, .y = 6,
        .shots = 10, .hits = 6, .penetrations = 4, .wounds = 3,
        .members_killed = 2, .target_destroyed = true
    };

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitAttackedEventToMessage(&result, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_EVENT, message->data_case);
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_UNIT_ATTACKED, message->event->game->event_case);

    const NetUnitAttackedEvent *angriff = message->event->game->unit_attacked;
    TEST_ASSERT_EQUAL_UINT32(7, angriff->unit_id);
    TEST_ASSERT_EQUAL_UINT32(4, angriff->x);
    TEST_ASSERT_EQUAL_UINT32(6, angriff->y);
    TEST_ASSERT_TRUE(angriff->has_target);
    TEST_ASSERT_EQUAL_UINT32(9, angriff->target_id);
    TEST_ASSERT_EQUAL_UINT32(10, angriff->shots);
    TEST_ASSERT_EQUAL_UINT32(6, angriff->hits);
    TEST_ASSERT_EQUAL_UINT32(4, angriff->penetrations);
    TEST_ASSERT_EQUAL_UINT32(3, angriff->wounds);
    TEST_ASSERT_EQUAL_UINT32(2, angriff->members_killed);
    TEST_ASSERT_TRUE(angriff->target_destroyed);

    net_server_message__free_unpacked(message, NULL);
}

///
/// Die Eintraege je Waffe (NetAttackWeaponResult) gehen mit, in ihrer
/// Reihenfolge und mit Mitglied und Waffe als Indizes.
///
void test_event_packt_einen_angriff_je_waffe(void)
{
    const RAD_AttackResult_t result = {
        .attacker = 7, .target = 9, .x = 4, .y = 6,
        .shots = 5, .hits = 3, .penetrations = 2, .wounds = 1, .members_killed = 1,
        .number_of_weapons = 2,
        .weapons = {
            { .member = 0, .weapon = 1, .shots = 2 },
            { .member = 3, .weapon = 0, .shots = 3, .hits = 3, .penetrations = 2, .wounds = 1, .members_killed = 1 }
        }
    };

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitAttackedEventToMessage(&result, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    const NetUnitAttackedEvent *angriff = message->event->game->unit_attacked;
    TEST_ASSERT_EQUAL_size_t(2, angriff->n_weapons);

    TEST_ASSERT_EQUAL_UINT32(0, angriff->weapons[0]->member);
    TEST_ASSERT_EQUAL_UINT32(1, angriff->weapons[0]->weapon);
    TEST_ASSERT_EQUAL_UINT32(2, angriff->weapons[0]->shots);
    TEST_ASSERT_EQUAL_UINT32(0, angriff->weapons[0]->hits);

    TEST_ASSERT_EQUAL_UINT32(3, angriff->weapons[1]->member);
    TEST_ASSERT_EQUAL_UINT32(0, angriff->weapons[1]->weapon);
    TEST_ASSERT_EQUAL_UINT32(3, angriff->weapons[1]->shots);
    TEST_ASSERT_EQUAL_UINT32(3, angriff->weapons[1]->hits);
    TEST_ASSERT_EQUAL_UINT32(2, angriff->weapons[1]->penetrations);
    TEST_ASSERT_EQUAL_UINT32(1, angriff->weapons[1]->wounds);
    TEST_ASSERT_EQUAL_UINT32(1, angriff->weapons[1]->members_killed);

    net_server_message__free_unpacked(message, NULL);
}

///
/// Passt der Angriff mit allen Eintraegen je Waffe nicht in die Nachricht, geht
/// er ohne sie hinaus -- die Zaehler des ganzen Angriffs kommen immer an.
///
void test_event_packt_einen_zu_grossen_angriff_ohne_waffen(void)
{
    RAD_AttackResult_t result = {
        .attacker = 7, .target = 9, .x = 4, .y = 6,
        .number_of_weapons = RAD_ATTACK_MAX_WEAPONS
    };
    for(int32_t i = 0; i < RAD_ATTACK_MAX_WEAPONS; ++i)
    {
        result.weapons[i] = (RAD_AttackWeaponResult_t){
            .member = i / RAD_UNIT_MAX_WEAPONS, .weapon = i % RAD_UNIT_MAX_WEAPONS,
            .shots = 32767, .hits = 32767, .penetrations = 32767, .wounds = 32767, .members_killed = 1
        };
        result.shots += 32767;
    }

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitAttackedEventToMessage(&result, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    const NetUnitAttackedEvent *angriff = message->event->game->unit_attacked;
    TEST_ASSERT_EQUAL_size_t(0, angriff->n_weapons);
    TEST_ASSERT_EQUAL_UINT32(7, angriff->unit_id);
    TEST_ASSERT_EQUAL_UINT32((uint32_t)result.shots, angriff->shots);

    net_server_message__free_unpacked(message, NULL);
}

///
/// Ein Angriff ins Leere: ohne Ziel, und die Id bleibt 0 statt eines
/// umgedeuteten RAD_UNIT_NONE.
///
void test_event_packt_einen_angriff_ohne_ziel(void)
{
    const RAD_AttackResult_t result = { .attacker = 7, .target = RAD_UNIT_NONE, .x = 4, .y = 6 };

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitAttackedEventToMessage(&result, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    const NetUnitAttackedEvent *angriff = message->event->game->unit_attacked;
    TEST_ASSERT_FALSE(angriff->has_target);
    TEST_ASSERT_EQUAL_UINT32(0, angriff->target_id);
    TEST_ASSERT_EQUAL_UINT32(0, angriff->shots);

    net_server_message__free_unpacked(message, NULL);
}

///
/// Eine zerstoerte Einheit als Ereignis (NetUnitDestroyedEvent): ihre Id und das
/// Feld, auf dem sie stand.
///
void test_event_packt_eine_zerstoerung(void)
{
    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitDestroyedEventToMessage(9, 4, 6, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_UNIT_DESTROYED, message->event->game->event_case);

    const NetUnitDestroyedEvent *zerstoerung = message->event->game->unit_destroyed;
    TEST_ASSERT_EQUAL_UINT32(9, zerstoerung->unit_id);
    TEST_ASSERT_EQUAL_UINT32(4, zerstoerung->x);
    TEST_ASSERT_EQUAL_UINT32(6, zerstoerung->y);

    net_server_message__free_unpacked(message, NULL);
}

///
/// Die Aufstellzone als Ereignis (NetDeployZoneEvent): wem sie gehoert, ungekuerzt
/// als uint64, und ihr Rechteck mit beiden Ecken.
///
void test_event_packt_eine_aufstellzone(void)
{
    uint8_t buffer[256];
    uint16_t size = 0;
    const RAD_UserId_t user = (RAD_UserId_t)0x1122334455667788ULL;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeDeployZoneEventToMessage(user, 4, 0, 7, 7, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_EVENT, message->data_case);
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_DEPLOY_ZONE, message->event->game->event_case);

    const NetDeployZoneEvent *zone = message->event->game->deploy_zone;
    TEST_ASSERT_EQUAL_UINT64(user, zone->user_id);
    TEST_ASSERT_EQUAL_UINT32(4, zone->min_x);
    TEST_ASSERT_EQUAL_UINT32(0, zone->min_y);
    TEST_ASSERT_EQUAL_UINT32(7, zone->max_x);
    TEST_ASSERT_EQUAL_UINT32(7, zone->max_y);

    net_server_message__free_unpacked(message, NULL);

    // Zu klein: nichts geschrieben.
    uint8_t klein[4];
    size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL,
        RAD_SerializeDeployZoneEventToMessage(user, 4, 0, 7, 7, klein, sizeof(klein), &size));
    TEST_ASSERT_EQUAL_UINT16(0, size);
}

///
/// Die Runde als Ereignis (NetRoundEvent): die laufende und wie viele es gibt.
///
void test_event_packt_die_runde(void)
{
    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, RAD_SerializeRoundEventToMessage(3, 10, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_ROUND, message->event->game->event_case);
    TEST_ASSERT_EQUAL_UINT32(3, message->event->game->round->round);
    TEST_ASSERT_EQUAL_UINT32(10, message->event->game->round->rounds);
    net_server_message__free_unpacked(message, NULL);
}

///
/// Das Ende als Ereignis (NetGameFinishedEvent): Sieger, Grund und die Punkte
/// jedes Mitspielers -- und ein Unentschieden ohne Sieger.
///
void test_event_packt_das_ende(void)
{
    uint8_t buffer[256];
    uint16_t size = 0;
    const RAD_UserId_t users[2] = { (RAD_UserId_t)0x1122334455667788ULL, (RAD_UserId_t)0x0815 };
    const int32_t scores[2] = { 25, 10 };
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeGameFinishedEventToMessage(users[0], RAD_GAME_END_ROUNDS, users, scores, 2,
                                                buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_FINISHED, message->event->game->event_case);
    const NetGameFinishedEvent *ende = message->event->game->finished;
    TEST_ASSERT_EQUAL_UINT64(users[0], ende->winner_id);
    TEST_ASSERT_EQUAL_INT(NET_GAME_END_REASON__GAME_END_ROUNDS, ende->reason);
    TEST_ASSERT_EQUAL_size_t(2, ende->n_scores);
    TEST_ASSERT_EQUAL_UINT64(users[0], ende->scores[0]->user_id);
    TEST_ASSERT_EQUAL_UINT32(25, ende->scores[0]->score);
    TEST_ASSERT_EQUAL_UINT64(users[1], ende->scores[1]->user_id);
    TEST_ASSERT_EQUAL_UINT32(10, ende->scores[1]->score);
    net_server_message__free_unpacked(message, NULL);

    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeGameFinishedEventToMessage(RAD_USER_NONE, RAD_GAME_END_ELIMINATED, NULL, NULL, 0,
                                                buffer, sizeof(buffer), &size));
    message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_UINT64(0, message->event->game->finished->winner_id);
    TEST_ASSERT_EQUAL_INT(NET_GAME_END_REASON__GAME_END_ELIMINATED, message->event->game->finished->reason);
    TEST_ASSERT_EQUAL_size_t(0, message->event->game->finished->n_scores);
    net_server_message__free_unpacked(message, NULL);
}

///
/// Ein Siegfeld geht als NetTile.victory hinaus, ein gewoehnliches Feld ohne.
///
void test_event_packt_das_siegfeld(void)
{
    const RAD_Tile_t tiles[2] = {
        { .x = 3, .y = 1, .z = 0, .type = RAD_TILE_TYPE_GROUND, .unit = RAD_UNIT_NONE, .victory = true },
        { .x = 4, .y = 1, .z = 0, .type = RAD_TILE_TYPE_GROUND, .unit = RAD_UNIT_NONE, .victory = false }
    };
    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, RAD_SerializeTilesEventToMessage(tiles, 2, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_size_t(2, message->event->game->tiles->n_tiles);
    TEST_ASSERT_TRUE(message->event->game->tiles->tiles[0]->victory);
    TEST_ASSERT_FALSE(message->event->game->tiles->tiles[1]->victory);
    net_server_message__free_unpacked(message, NULL);
}

///
/// Das Gelaende eines Feldes geht mit: MV mit Vorzeichen, CV, unbegehbar und
/// sichtblockierend.
///
void test_event_packt_das_gelaende(void)
{
    const RAD_Tile_t tiles[2] = {
        { .x = 0, .y = 0, .type = RAD_TILE_TYPE_FOREST, .unit = RAD_UNIT_NONE,
          .terrain = { .movement_modifier = -1, .cover = 2, .impassable = false, .blocks_sight = true } },
        { .x = 1, .y = 0, .type = RAD_TILE_TYPE_WATER_DEEP, .unit = RAD_UNIT_NONE,
          .terrain = { .movement_modifier = 0, .cover = 0, .impassable = true } }
    };
    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, RAD_SerializeTilesEventToMessage(tiles, 2, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    const NetTile *wald = message->event->game->tiles->tiles[0];
    TEST_ASSERT_EQUAL_INT(-1, wald->movement_modifier);
    TEST_ASSERT_EQUAL_UINT32(2, wald->cover);
    TEST_ASSERT_FALSE(wald->impassable);
    TEST_ASSERT_TRUE(wald->blocks_sight);
    TEST_ASSERT_TRUE(message->event->game->tiles->tiles[1]->impassable);
    TEST_ASSERT_FALSE(message->event->game->tiles->tiles[1]->blocks_sight);
    net_server_message__free_unpacked(message, NULL);
}

///
/// Eine Einheit kommt in Sicht (NetUnitSightedEvent): ganz, mit ihrer Sichtweite,
/// und dem Feld, auf dem sie steht.
///
void test_event_packt_eine_einheit_in_sicht(void)
{
    RAD_Unit_t unit;
    memset(&unit, 0, sizeof(unit));
    unit.id = 6;
    unit.owner = 0x0815;
    unit.state = RAD_UNIT_STATE_DEPLOYED;
    strcpy(unit.name, "Spaeher");
    unit.number_of_members = 1;
    unit.sight_range = 255;

    uint8_t buffer[1024];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitSightedEventToMessage(&unit, 4, 9, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    const NetGameEvent *game_event = message->event->game;
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_UNIT_SIGHTED, game_event->event_case);
    TEST_ASSERT_EQUAL_UINT32(4, game_event->unit_sighted->x);
    TEST_ASSERT_EQUAL_UINT32(9, game_event->unit_sighted->y);
    TEST_ASSERT_EQUAL_UINT32(6, game_event->unit_sighted->unit->unit_id);
    TEST_ASSERT_EQUAL_UINT64(0x0815, game_event->unit_sighted->unit->owner_id);
    TEST_ASSERT_EQUAL_STRING("Spaeher", game_event->unit_sighted->unit->name);
    TEST_ASSERT_EQUAL_UINT32(255, game_event->unit_sighted->unit->sight_range);
    net_server_message__free_unpacked(message, NULL);

    uint8_t klein[8];
    size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL,
        RAD_SerializeUnitSightedEventToMessage(&unit, 4, 9, klein, sizeof(klein), &size));
    TEST_ASSERT_EQUAL_UINT16(0, size);
}

///
/// Eine Einheit verschwindet aus der Sicht (NetUnitLostEvent): ihre Id und das
/// Feld, auf dem sie zuletzt zu sehen war.
///
void test_event_packt_eine_einheit_aus_der_sicht(void)
{
    uint8_t buffer[64];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitLostEventToMessage(6, 3, 2, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    const NetGameEvent *game_event = message->event->game;
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_UNIT_LOST, game_event->event_case);
    TEST_ASSERT_EQUAL_UINT32(6, game_event->unit_lost->unit_id);
    TEST_ASSERT_EQUAL_UINT32(3, game_event->unit_lost->x);
    TEST_ASSERT_EQUAL_UINT32(2, game_event->unit_lost->y);
    net_server_message__free_unpacked(message, NULL);
}

///
/// Ein Angriff, dessen Schuetzen der Empfaenger nicht sieht: die Id ist
/// RAD_UNIT_NONE als uint32 -- zurueck gewandelt wieder -1 (game.proto).
///
void test_event_packt_einen_angriff_ohne_schuetzen(void)
{
    const RAD_AttackResult_t result = { .attacker = RAD_UNIT_NONE, .target = 9, .x = 4, .y = 6, .shots = 3 };

    uint8_t buffer[256];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitAttackedEventToMessage(&result, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    const NetUnitAttackedEvent *angriff = message->event->game->unit_attacked;
    TEST_ASSERT_EQUAL_UINT32(UINT32_MAX, angriff->unit_id);
    TEST_ASSERT_EQUAL_INT32(RAD_UNIT_NONE, (int32_t)angriff->unit_id);
    TEST_ASSERT_TRUE(angriff->has_target);
    TEST_ASSERT_EQUAL_UINT32(9, angriff->target_id);
    net_server_message__free_unpacked(message, NULL);
}

///
/// Wer am Zug ist (NetCurrentPlayerEvent): die Id ungekuerzt als uint64, auch
/// RAD_USER_NONE, wenn niemand dran ist.
///
void test_event_packt_den_spieler_am_zug(void)
{
    uint8_t buffer[64];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeCurrentPlayerEventToMessage(0x614233784B397051ull, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_SERVER_MESSAGE__DATA_EVENT, message->data_case);
    TEST_ASSERT_EQUAL_INT(NET_EVENT__EVENT_GAME, message->event->event_case);
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_CURRENT_PLAYER, message->event->game->event_case);
    TEST_ASSERT_EQUAL_UINT64(0x614233784B397051ull, message->event->game->current_player->user_id);
    net_server_message__free_unpacked(message, NULL);

    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeCurrentPlayerEventToMessage(RAD_USER_NONE, buffer, sizeof(buffer), &size));
    message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_UINT64(RAD_USER_NONE, message->event->game->current_player->user_id);
    net_server_message__free_unpacked(message, NULL);

    uint8_t klein[2];
    size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL,
        RAD_SerializeCurrentPlayerEventToMessage(0x614233784B397051ull, klein, sizeof(klein), &size));
    TEST_ASSERT_EQUAL_UINT16(0, size);
}

///
/// Die Mitspieler (NetPlayersEvent): in Zugreihenfolge, und keiner ist auch eine
/// Antwort.
///
void test_event_packt_die_mitspieler(void)
{
    const RAD_UserId_t users[3] = { 0x614233784B397051ull, 0x0815, 0x1122334455667788ull };

    uint8_t buffer[128];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializePlayersEventToMessage(users, 3, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_PLAYERS, message->event->game->event_case);
    const NetPlayersEvent *players = message->event->game->players;
    TEST_ASSERT_EQUAL_size_t(3, players->n_user_ids);
    TEST_ASSERT_EQUAL_UINT64(users[0], players->user_ids[0]);
    TEST_ASSERT_EQUAL_UINT64(users[1], players->user_ids[1]);
    TEST_ASSERT_EQUAL_UINT64(users[2], players->user_ids[2]);
    net_server_message__free_unpacked(message, NULL);

    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializePlayersEventToMessage(NULL, 0, buffer, sizeof(buffer), &size));
    message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_PLAYERS, message->event->game->event_case);
    TEST_ASSERT_EQUAL_size_t(0, message->event->game->players->n_user_ids);
    net_server_message__free_unpacked(message, NULL);
}

///
/// Die Groesse der Welt (NetWorldSizeEvent): Breite und Hoehe in Feldern.
///
void test_event_packt_die_weltgroesse(void)
{
    uint8_t buffer[64];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, RAD_SerializeWorldSizeEventToMessage(40, 25, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_INT(NET_GAME_EVENT__EVENT_WORLD_SIZE, message->event->game->event_case);
    TEST_ASSERT_EQUAL_UINT32(40, message->event->game->world_size->width);
    TEST_ASSERT_EQUAL_UINT32(25, message->event->game->world_size->height);
    net_server_message__free_unpacked(message, NULL);
}

///
/// Eine negative Koordinate geht nicht hinaus: weder riesig als uint32 noch als
/// ein anderes, echtes Feld. Geschrieben wird dann nichts.
///
void test_event_lehnt_negative_koordinaten_ab(void)
{
    RAD_Unit_t unit;
    memset(&unit, 0, sizeof(unit));
    unit.id = 3;
    strcpy(unit.name, "Trupp");

    uint8_t buffer[1024];
    uint16_t size = 0;

    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_OUT_OF_RANGE,
        RAD_SerializeUnitDeployedEventToMessage(&unit, -1, 2, buffer, sizeof(buffer), &size));
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_OUT_OF_RANGE,
        RAD_SerializeUnitDestroyedEventToMessage(3, 2, -1, buffer, sizeof(buffer), &size));
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_OUT_OF_RANGE,
        RAD_SerializeUnitSightedEventToMessage(&unit, -5, -5, buffer, sizeof(buffer), &size));
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_OUT_OF_RANGE,
        RAD_SerializeUnitLostEventToMessage(3, 0, -2, buffer, sizeof(buffer), &size));

    const RAD_AttackResult_t angriff = { .attacker = 3, .target = RAD_UNIT_NONE, .x = -1, .y = 4 };
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_OUT_OF_RANGE,
        RAD_SerializeUnitAttackedEventToMessage(&angriff, buffer, sizeof(buffer), &size));

    const RAD_Path_t weg = {
        .steps_to = { { .x = 1, .y = 1 }, { .x = 0, .y = 1 }, { .x = -1, .y = 1 } },
        .number_of_steps = 3
    };
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_OUT_OF_RANGE,
        RAD_SerializeUnitMovedEventToMessage(3, &weg, buffer, sizeof(buffer), &size));

    const RAD_Tile_t links = { .x = -1, .y = 0, .type = RAD_TILE_TYPE_GROUND, .unit = RAD_UNIT_NONE };
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_OUT_OF_RANGE,
        RAD_SerializeTilesEventToMessage(&links, 1, buffer, sizeof(buffer), &size));
    const RAD_Tile_t tief = { .x = 0, .y = 0, .z = -1, .type = RAD_TILE_TYPE_GROUND, .unit = RAD_UNIT_NONE };
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_OUT_OF_RANGE,
        RAD_SerializeTilesEventToMessage(&tief, 1, buffer, sizeof(buffer), &size));

    TEST_ASSERT_EQUAL_UINT16(0, size);

    // Die Ecke (0, 0) ist ein Feld wie jedes andere.
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeUnitLostEventToMessage(3, 0, 0, buffer, sizeof(buffer), &size));
}

///
/// Mehr Felder oder Spieler, als ein Ereignis traegt, werden abgelehnt; genau so
/// viele gehen noch.
///
void test_event_lehnt_zu_viele_felder_und_spieler_ab(void)
{
    RAD_Tile_t tiles[RAD_NET_MAX_TILES_PER_EVENT + 1];
    memset(tiles, 0, sizeof(tiles));
    for(int32_t i = 0; i < RAD_NET_MAX_TILES_PER_EVENT + 1; ++i)
    {
        tiles[i].x = i;
        tiles[i].type = RAD_TILE_TYPE_GROUND;
        tiles[i].unit = RAD_UNIT_NONE;
    }

    uint8_t buffer[4096];
    uint16_t size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_OUT_OF_RANGE,
        RAD_SerializeTilesEventToMessage(tiles, RAD_NET_MAX_TILES_PER_EVENT + 1, buffer, sizeof(buffer), &size));
    TEST_ASSERT_EQUAL_UINT16(0, size);
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeTilesEventToMessage(tiles, RAD_NET_MAX_TILES_PER_EVENT, buffer, sizeof(buffer), &size));

    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_size_t(RAD_NET_MAX_TILES_PER_EVENT, message->event->game->tiles->n_tiles);
    net_server_message__free_unpacked(message, NULL);

    RAD_UserId_t users[RAD_NET_MAX_PLAYERS_PER_EVENT + 1];
    int32_t scores[RAD_NET_MAX_PLAYERS_PER_EVENT + 1];
    for(int32_t i = 0; i < RAD_NET_MAX_PLAYERS_PER_EVENT + 1; ++i)
    {
        users[i] = (RAD_UserId_t)(i + 1);
        scores[i] = i;
    }
    size = 0;
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_ERROR_OUT_OF_RANGE,
        RAD_SerializeGameFinishedEventToMessage(users[0], RAD_GAME_END_ROUNDS, users, scores,
                                                RAD_NET_MAX_PLAYERS_PER_EVENT + 1, buffer, sizeof(buffer), &size));
    TEST_ASSERT_EQUAL_UINT16(0, size);
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK,
        RAD_SerializeGameFinishedEventToMessage(users[0], RAD_GAME_END_ROUNDS, users, scores,
                                                RAD_NET_MAX_PLAYERS_PER_EVENT, buffer, sizeof(buffer), &size));
}

///
/// Ein Ereignis traegt die Correlation-Id, die beim Packen im Log gilt
/// (RAD_LogCorrelationId): die der Anfrage, waehrend der es entsteht. Ohne Id im
/// Log -- beim Spielstart, bei Zeitereignissen -- bleibt das Feld leer.
///
void test_event_traegt_die_gesetzte_correlation_id(void)
{
    uint8_t buffer[64];
    uint16_t size = 0;

    RAD_LogSetCorrelationId("3f2a9c0e5b7d41e800000000000002a1");
    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, RAD_SerializeRoundEventToMessage(3, 10, buffer, sizeof(buffer), &size));
    RAD_LogClearCorrelationId();
    NetServerMessage *message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_STRING("3f2a9c0e5b7d41e800000000000002a1", message->correlation_id);
    net_server_message__free_unpacked(message, NULL);

    TEST_ASSERT_EQUAL_INT(RAD_NET_CODEC_OK, RAD_SerializeRoundEventToMessage(3, 10, buffer, sizeof(buffer), &size));
    message = net_server_message__unpack(NULL, size, buffer);
    TEST_ASSERT_NOT_NULL(message);
    TEST_ASSERT_EQUAL_STRING("", message->correlation_id);
    net_server_message__free_unpacked(message, NULL);
}
