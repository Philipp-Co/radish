#include <radish/server/interface/event.h>
#include <radish/logging/logging.h>

#include <stdbool.h>
#include <stdint.h>
#include <string.h>

// Gemeinsame Hilfen und der generierte Code aus protobuf/*.proto; beides bleibt in
// den Quelldateien von interface/ (codec_internal.h).
#include "codec_internal.h"

///
/// @brief Eine NetUnit samt allem, worauf sie zeigt.
///
/// protobuf-c packt ueber Zeiger: die Mitglieder und Waffen muessen leben, bis
/// gepackt ist, und stehen deshalb hier und nicht in RAD_NetUnitFromUnit(). Der
/// Aufrufer legt sie auf seinen Stapel.
///
typedef struct
{
    /// Die Einheit selbst; zeigt auf die Felder unten.
    NetUnit unit;

    /// Die Mitglieder, je eines je Platz in RAD_Unit_t.
    NetUnitMember members[RAD_UNIT_MAX_MEMBERS];

    /// Zeiger auf @c members -- repeated ist in protobuf-c ein Array von Zeigern.
    NetUnitMember *member_pointers[RAD_UNIT_MAX_MEMBERS];

    /// Die Waffen je Mitglied.
    NetWeapon weapons[RAD_UNIT_MAX_MEMBERS][RAD_UNIT_MAX_WEAPONS];

    /// Zeiger auf @c weapons, je Mitglied eine Zeile.
    NetWeapon *weapon_pointers[RAD_UNIT_MAX_MEMBERS][RAD_UNIT_MAX_WEAPONS];
} RAD_NetUnitStorage_t;

///
/// @brief Begrenzt eine Anzahl aus dem Spiel auf [0, @p maximum].
///
/// Mehr Platz ist in #RAD_NetUnitStorage_t nicht.
///
/// @param[in] count   Die Anzahl aus dem Spiel, auch negativ.
/// @param[in] maximum Die Obergrenze, nicht negativ.
///
/// @return Die begrenzte Anzahl.
///
static size_t RAD_NetClampCount(int32_t count, int32_t maximum)
{
    return (size_t)((count < 0) ? 0 : (count > maximum) ? maximum : count);
}

///
/// @brief Macht aus einem Wert des Spiels einen fuer ein uint32-Feld.
///
/// Negativ ist keiner; kaeme doch einer, wird er 0 statt riesig.
///
/// @param[in] value Der Wert aus dem Spiel.
///
/// @return @p value, oder 0, wenn er negativ ist.
///
static uint32_t RAD_NetUnsigned(int16_t value)
{
    return (value < 0) ? 0u : (uint32_t)value;
}

///
/// @brief Prueft, ob ein Feld aus dem Spiel auf die Strecke passt.
///
/// Koordinaten gehen als uint32 hinaus. Eine negative ist keine dieser Welt und
/// wuerde beim Umwandeln eine riesige -- oder, auf 0 begrenzt, ein anderes, echtes
/// Feld. Beides waere falsch, deshalb wird sie abgelehnt.
///
/// @param[in] x Spalte.
/// @param[in] y Zeile.
///
/// @return true, wenn beide nicht negativ sind.
///
static bool RAD_NetFieldValid(int32_t x, int32_t y)
{
    return (x >= 0) && (y >= 0);
}

///
/// @brief Uebersetzt eine RAD_Unit_t vollstaendig in eine NetUnit.
///
/// Fuer die Reserve, die Einheiten, das Aufstellen und die Sicht.
///
/// @param[in]  unit    Die Einheit; ihre Namen werden nicht kopiert.
/// @param[out] storage Danach ist @c storage->unit die NetUnit. Sie zeigt auf die
///                     Namen in @p unit und auf den Rest von @p storage und gilt
///                     nur, solange beide leben.
///
static void RAD_NetUnitFromUnit(const RAD_Unit_t *unit, RAD_NetUnitStorage_t *storage)
{
    NetUnit *net_unit = &storage->unit;
    net_unit__init(net_unit);
    net_unit->unit_id = (uint32_t)unit->id;
    net_unit->owner_id = (uint64_t)unit->owner;
    // Wie bei "description" in der Antwort: protobuf-c will einen String und nimmt
    // ihn nur zum Lesen; der Cast nimmt die Konstanz weg, die es nicht kennt.
    net_unit->name = (char *)unit->name;
    net_unit->sprite = (char *)unit->sprite;
    net_unit->number_of_members = (uint32_t)unit->number_of_members;
    net_unit->movement = RAD_NetUnsigned(unit->movement);
    net_unit->transport_capacity = RAD_NetUnsigned(unit->transport_capacity);
    net_unit->can_capture = unit->can_capture;
    net_unit->deployed = unit->turn.deployed;
    net_unit->moved = unit->turn.moved;
    net_unit->attacked = unit->turn.attacked;
    net_unit->prepared = unit->conditions.prepared;
    net_unit->sight_range = (uint32_t)unit->sight_range;

    const size_t number_of_members = RAD_NetClampCount(unit->number_of_members, RAD_UNIT_MAX_MEMBERS);
    for(size_t m = 0; m < number_of_members; ++m)
    {
        const RAD_UnitMember_t *member = &unit->members[m];
        NetUnitMember *net_member = &storage->members[m];
        net_unit_member__init(net_member);
        net_member->profile = (char *)member->profile;
        net_member->health = RAD_NetUnsigned(member->health);
        net_member->health_max = RAD_NetUnsigned(member->health_max);
        net_member->armor = RAD_NetUnsigned(member->armor);
        net_member->toughness = RAD_NetUnsigned(member->toughness);
        net_member->strength = RAD_NetUnsigned(member->strength);
        net_member->accuracy = RAD_NetUnsigned(member->accuracy);

        const size_t number_of_weapons = RAD_NetClampCount(member->number_of_weapons, RAD_UNIT_MAX_WEAPONS);
        for(size_t w = 0; w < number_of_weapons; ++w)
        {
            const RAD_Weapon_t *weapon = &member->weapons[w];
            NetWeapon *net_weapon = &storage->weapons[m][w];
            net_weapon__init(net_weapon);
            net_weapon->name = (char *)weapon->name;
            net_weapon->weapon_class = (uint32_t)weapon->weapon_class;
            net_weapon->shots = RAD_NetUnsigned(weapon->shots);
            net_weapon->strength = RAD_NetUnsigned(weapon->strength);
            net_weapon->min_range = RAD_NetUnsigned(weapon->min_range);
            net_weapon->max_range = RAD_NetUnsigned(weapon->max_range);
            net_weapon->penetration = RAD_NetUnsigned(weapon->penetration);
            net_weapon->requires_preparation = weapon->requires_preparation;
            net_weapon->indirect_fire = weapon->indirect_fire;
            storage->weapon_pointers[m][w] = net_weapon;
        }
        net_member->n_weapons = number_of_weapons;
        net_member->weapons = storage->weapon_pointers[m];

        storage->member_pointers[m] = net_member;
    }
    net_unit->n_members = number_of_members;
    net_unit->members = storage->member_pointers;
}

///
/// @brief Uebersetzt einen RAD_TileType_t in seinen NetTileType.
///
/// Ohne default: kommt im Spiel ein Gelaendetyp dazu, meldet -Wswitch hier, dass er
/// auf der Strecke noch keinen Namen hat -- dasselbe Muster wie RAD_NetFillTile()
/// beim Client in der Gegenrichtung.
///
/// @param[in] type Der Typ des Feldes.
///
/// @return Sein NetTileType; NET_TILE_TYPE__TILE_TYPE_UNKNOWN fuer einen Wert
///         ausserhalb der Aufzaehlung.
///
static NetTileType RAD_NetTileTypeFromTileType(RAD_TileType_t type)
{
    switch(type)
    {
        case RAD_TILE_TYPE_VOID:          return NET_TILE_TYPE__TILE_TYPE_VOID;
        case RAD_TILE_TYPE_GROUND:        return NET_TILE_TYPE__TILE_TYPE_GROUND;
        case RAD_TILE_TYPE_WATER_SHALLOW: return NET_TILE_TYPE__TILE_TYPE_WATER;
        case RAD_TILE_TYPE_MUD:           return NET_TILE_TYPE__TILE_TYPE_MUD;
        case RAD_TILE_TYPE_MEADOW:        return NET_TILE_TYPE__TILE_TYPE_MEADOW;
        case RAD_TILE_TYPE_FOREST:        return NET_TILE_TYPE__TILE_TYPE_FOREST;
        case RAD_TILE_TYPE_WATER_DEEP:    return NET_TILE_TYPE__TILE_TYPE_WATER_DEEP;
        case RAD_TILE_TYPE_CITY:          return NET_TILE_TYPE__TILE_TYPE_CITY;
        case RAD_TILE_TYPE_ROAD:          return NET_TILE_TYPE__TILE_TYPE_ROAD;
        case RAD_TILE_TYPE_FORTIFICATION: return NET_TILE_TYPE__TILE_TYPE_FORTIFICATION;
        case RAD_TILE_TYPE_DRAGONS_TEETH: return NET_TILE_TYPE__TILE_TYPE_DRAGONS_TEETH;
        case RAD_TILE_TYPE_HIGH_GRASS:    return NET_TILE_TYPE__TILE_TYPE_HIGH_GRASS;
    }

    // Ein Wert ausserhalb der Aufzaehlung -- auf der Strecke ist das "unbekannt".
    return NET_TILE_TYPE__TILE_TYPE_UNKNOWN;
}

///
/// @brief Wickelt ein Spiel-Ereignis in NetEvent und NetServerMessage ein und packt es.
///
/// Das gemeinsame Ende aller Ereignisse in dieser Datei. Hier bekommt jedes
/// Ereignis die Correlation-Id, die gerade im Log gilt (RAD_LogCorrelationId()):
/// waehrend der Bearbeitung einer Anfrage deren Id, sonst keine.
///
/// @param[in]  game_event  Das Ereignis, fertig gefuellt.
/// @param[out] out_message Nimmt die Bytes auf; bei einem Fehler unberuehrt.
/// @param[in]  capacity    Der Platz in @p out_message.
/// @param[out] out_size    Die geschriebene Laenge; bei einem Fehler unberuehrt.
///
/// @return #RAD_NET_CODEC_OK, oder #RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL, wenn
///         @p capacity nicht reicht.
///
static RAD_NetCodecResult_t RAD_PackGameEvent(NetGameEvent *game_event,
                                              uint8_t *out_message,
                                              uint16_t capacity,
                                              uint16_t *out_size)
{
    NetEvent event = NET_EVENT__INIT;
    event.event_case = NET_EVENT__EVENT_GAME;
    event.game = game_event;

    NetServerMessage server_message = NET_SERVER_MESSAGE__INIT;
    server_message.data_case = NET_SERVER_MESSAGE__DATA_EVENT;
    server_message.event = &event;
    // Nur den Text, nicht seine Konstanz: gepackt wird er nur gelesen, und er gilt,
    // bis das Log eine neue Id bekommt -- laenger als dieser Aufruf.
    server_message.correlation_id = (char *)RAD_LogCorrelationId();

    return RAD_NetPackServerMessage(&server_message, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeCurrentPlayerEventToMessage(RAD_UserId_t user,
                                                                uint8_t *out_message,
                                                                uint16_t capacity,
                                                                uint16_t *out_size)
{
    NetCurrentPlayerEvent current_player = NET_CURRENT_PLAYER_EVENT__INIT;
    current_player.user_id = (uint64_t)user;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_CURRENT_PLAYER;
    game_event.current_player = &current_player;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializePlayersEventToMessage(const RAD_UserId_t *users,
                                                          size_t number_of_users,
                                                          uint8_t *out_message,
                                                          uint16_t capacity,
                                                          uint16_t *out_size)
{
    NetPlayersEvent players = NET_PLAYERS_EVENT__INIT;
    players.n_user_ids = number_of_users;
    // RAD_UserId_t ist uint64_t, die Liste geht also ohne Kopie hinein. Der Cast
    // nimmt nur die Konstanz weg, die die generierte Struktur nicht kennt;
    // gepackt wird nur gelesen -- wie bei "description" unten.
    players.user_ids = (uint64_t *)users;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_PLAYERS;
    game_event.players = &players;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeUnitEventToMessage(const RAD_Unit_t *unit,
                                                      uint8_t *out_message,
                                                      uint16_t capacity,
                                                      uint16_t *out_size)
{
    RAD_NetUnitStorage_t storage;
    RAD_NetUnitFromUnit(unit, &storage);

    NetUnitEvent unit_event = NET_UNIT_EVENT__INIT;
    unit_event.unit = &storage.unit;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_UNIT;
    game_event.unit = &unit_event;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeUnitDeployedEventToMessage(const RAD_Unit_t *unit,
                                                               int32_t x,
                                                               int32_t y,
                                                               uint8_t *out_message,
                                                               uint16_t capacity,
                                                               uint16_t *out_size)
{
    if(!RAD_NetFieldValid(x, y))
    {
        return RAD_NET_CODEC_ERROR_OUT_OF_RANGE;
    }

    RAD_NetUnitStorage_t storage;
    RAD_NetUnitFromUnit(unit, &storage);

    NetUnitDeployedEvent unit_deployed = NET_UNIT_DEPLOYED_EVENT__INIT;
    unit_deployed.unit = &storage.unit;
    unit_deployed.x = (uint32_t)x;
    unit_deployed.y = (uint32_t)y;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_UNIT_DEPLOYED;
    game_event.unit_deployed = &unit_deployed;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeUnitMovedEventToMessage(RAD_UnitId_t unit,
                                                           const RAD_Path_t *path,
                                                           uint8_t *out_message,
                                                           uint16_t capacity,
                                                           uint16_t *out_size)
{
    if(!RAD_NetStepCountValid(path->number_of_steps))
    {
        return RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT;
    }
    for(int8_t i = 0; i < path->number_of_steps; ++i)
    {
        if(!RAD_NetFieldValid(path->steps_to[i].x, path->steps_to[i].y))
        {
            return RAD_NET_CODEC_ERROR_OUT_OF_RANGE;
        }
    }

    // Wie in der Antwort auf einen Zug: die Felder auf dem Stapel, protobuf-c
    // packt ueber Zeiger auf sie.
    NetPathStep steps[RAD_PATH_MAX_STEPS];
    NetPathStep *step_pointers[RAD_PATH_MAX_STEPS];
    for(int8_t i = 0; i < path->number_of_steps; ++i)
    {
        net_path_step__init(&steps[i]);
        steps[i].x = (uint32_t)path->steps_to[i].x;
        steps[i].y = (uint32_t)path->steps_to[i].y;
        step_pointers[i] = &steps[i];
    }

    NetUnitMovedEvent unit_moved = NET_UNIT_MOVED_EVENT__INIT;
    unit_moved.unit_id = (uint32_t)unit;
    unit_moved.n_steps = (size_t)path->number_of_steps;
    unit_moved.steps = step_pointers;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_UNIT_MOVED;
    game_event.unit_moved = &unit_moved;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeUnitAttackedEventToMessage(const RAD_AttackResult_t *result,
                                                              uint8_t *out_message,
                                                              uint16_t capacity,
                                                              uint16_t *out_size)
{
    if(!RAD_NetFieldValid(result->x, result->y))
    {
        return RAD_NET_CODEC_ERROR_OUT_OF_RANGE;
    }

    NetUnitAttackedEvent unit_attacked = NET_UNIT_ATTACKED_EVENT__INIT;
    // Ein unbekannter Schuetze (RAD_UNIT_NONE) geht als 4294967295 hinaus, -1 als
    // uint32 -- so steht es in game.proto, und zurueck gewandelt ist es wieder -1.
    unit_attacked.unit_id = (uint32_t)result->attacker;
    unit_attacked.x = (uint32_t)result->x;
    unit_attacked.y = (uint32_t)result->y;

    // RAD_UNIT_NONE ist -1 und hat als uint32 keinen Sinn: ohne Ziel bleibt die
    // Id 0, und has_target sagt, dass sie nichts bedeutet.
    unit_attacked.has_target = (result->target != RAD_UNIT_NONE);
    unit_attacked.target_id = unit_attacked.has_target ? (uint32_t)result->target : 0;
    unit_attacked.shots = (uint32_t)result->shots;
    unit_attacked.hits = (uint32_t)result->hits;
    unit_attacked.penetrations = (uint32_t)result->penetrations;
    unit_attacked.wounds = (uint32_t)result->wounds;
    unit_attacked.members_killed = (uint32_t)result->members_killed;
    unit_attacked.target_destroyed = result->target_destroyed;

    // Je Waffe ein Eintrag; mehr als RAD_ATTACK_MAX_WEAPONS kann das Spiel nicht
    // melden, und mehr wird auch nicht gelesen.
    NetAttackWeaponResult weapons[RAD_ATTACK_MAX_WEAPONS];
    NetAttackWeaponResult *weapon_pointers[RAD_ATTACK_MAX_WEAPONS];
    size_t number_of_weapons = 0;
    for(int32_t i = 0; (i < result->number_of_weapons) && (i < RAD_ATTACK_MAX_WEAPONS); ++i)
    {
        const RAD_AttackWeaponResult_t *counts = &result->weapons[i];
        net_attack_weapon_result__init(&weapons[i]);
        weapons[i].member = (uint32_t)counts->member;
        weapons[i].weapon = (uint32_t)counts->weapon;
        weapons[i].shots = (uint32_t)counts->shots;
        weapons[i].hits = (uint32_t)counts->hits;
        weapons[i].penetrations = (uint32_t)counts->penetrations;
        weapons[i].wounds = (uint32_t)counts->wounds;
        weapons[i].members_killed = (uint32_t)counts->members_killed;
        weapon_pointers[i] = &weapons[i];
        ++number_of_weapons;
    }
    unit_attacked.n_weapons = number_of_weapons;
    unit_attacked.weapons = weapon_pointers;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_UNIT_ATTACKED;
    game_event.unit_attacked = &unit_attacked;

    // Passt es mit den Waffen nicht, dann ohne: die Zaehler des ganzen Angriffs
    // muss der Empfaenger bekommen, sonst sieht er den Angriff gar nicht.
    const RAD_NetCodecResult_t packed = RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
    if((packed != RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL) || (unit_attacked.n_weapons == 0))
    {
        return packed;
    }
    unit_attacked.n_weapons = 0;
    unit_attacked.weapons = NULL;
    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeUnitDestroyedEventToMessage(RAD_UnitId_t unit,
                                                               int32_t x,
                                                               int32_t y,
                                                               uint8_t *out_message,
                                                               uint16_t capacity,
                                                               uint16_t *out_size)
{
    if(!RAD_NetFieldValid(x, y))
    {
        return RAD_NET_CODEC_ERROR_OUT_OF_RANGE;
    }

    NetUnitDestroyedEvent unit_destroyed = NET_UNIT_DESTROYED_EVENT__INIT;
    unit_destroyed.unit_id = (uint32_t)unit;
    unit_destroyed.x = (uint32_t)x;
    unit_destroyed.y = (uint32_t)y;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_UNIT_DESTROYED;
    game_event.unit_destroyed = &unit_destroyed;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeUnitSightedEventToMessage(const RAD_Unit_t *unit,
                                                             int32_t x,
                                                             int32_t y,
                                                             uint8_t *out_message,
                                                             uint16_t capacity,
                                                             uint16_t *out_size)
{
    if(!RAD_NetFieldValid(x, y))
    {
        return RAD_NET_CODEC_ERROR_OUT_OF_RANGE;
    }

    RAD_NetUnitStorage_t storage;
    RAD_NetUnitFromUnit(unit, &storage);

    NetUnitSightedEvent unit_sighted = NET_UNIT_SIGHTED_EVENT__INIT;
    unit_sighted.unit = &storage.unit;
    unit_sighted.x = (uint32_t)x;
    unit_sighted.y = (uint32_t)y;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_UNIT_SIGHTED;
    game_event.unit_sighted = &unit_sighted;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeUnitLostEventToMessage(RAD_UnitId_t unit,
                                                          int32_t x,
                                                          int32_t y,
                                                          uint8_t *out_message,
                                                          uint16_t capacity,
                                                          uint16_t *out_size)
{
    if(!RAD_NetFieldValid(x, y))
    {
        return RAD_NET_CODEC_ERROR_OUT_OF_RANGE;
    }

    NetUnitLostEvent unit_lost = NET_UNIT_LOST_EVENT__INIT;
    unit_lost.unit_id = (uint32_t)unit;
    unit_lost.x = (uint32_t)x;
    unit_lost.y = (uint32_t)y;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_UNIT_LOST;
    game_event.unit_lost = &unit_lost;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeReserveUnitEventToMessage(const RAD_Unit_t *unit,
                                                              uint8_t *out_message,
                                                              uint16_t capacity,
                                                              uint16_t *out_size)
{
    RAD_NetUnitStorage_t storage;
    RAD_NetUnitFromUnit(unit, &storage);

    NetReserveUnitEvent reserve_unit = NET_RESERVE_UNIT_EVENT__INIT;
    reserve_unit.unit = &storage.unit;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_RESERVE_UNIT;
    game_event.reserve_unit = &reserve_unit;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeWorldSizeEventToMessage(uint32_t width,
                                                            uint32_t height,
                                                            uint8_t *out_message,
                                                            uint16_t capacity,
                                                            uint16_t *out_size)
{
    NetWorldSizeEvent world_size = NET_WORLD_SIZE_EVENT__INIT;
    world_size.width = width;
    world_size.height = height;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_WORLD_SIZE;
    game_event.world_size = &world_size;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeRoundEventToMessage(uint32_t round,
                                                        uint32_t rounds,
                                                        uint8_t *out_message,
                                                        uint16_t capacity,
                                                        uint16_t *out_size)
{
    NetRoundEvent round_event = NET_ROUND_EVENT__INIT;
    round_event.round = round;
    round_event.rounds = rounds;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_ROUND;
    game_event.round = &round_event;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeGameFinishedEventToMessage(RAD_UserId_t winner,
                                                               RAD_GameEndReason_t reason,
                                                               const RAD_UserId_t *users,
                                                               const int32_t *scores,
                                                               size_t number_of_players,
                                                               uint8_t *out_message,
                                                               uint16_t capacity,
                                                               uint16_t *out_size)
{
    if(number_of_players > RAD_NET_MAX_PLAYERS_PER_EVENT)
    {
        return RAD_NET_CODEC_ERROR_OUT_OF_RANGE;
    }

    // Wie bei den Feldern: repeated ist ein Array von Zeigern.
    NetPlayerScore net_scores[RAD_NET_MAX_PLAYERS_PER_EVENT];
    NetPlayerScore *score_pointers[RAD_NET_MAX_PLAYERS_PER_EVENT];
    for(size_t i = 0; i < number_of_players; ++i)
    {
        net_player_score__init(&net_scores[i]);
        net_scores[i].user_id = users[i];
        net_scores[i].score = (scores[i] > 0) ? (uint32_t)scores[i] : 0;
        score_pointers[i] = &net_scores[i];
    }

    NetGameFinishedEvent finished = NET_GAME_FINISHED_EVENT__INIT;
    finished.winner_id = winner;
    // Die Nummern des Spiels sind die der Nachricht (game.proto).
    finished.reason = (NetGameEndReason)reason;
    finished.n_scores = number_of_players;
    finished.scores = score_pointers;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_FINISHED;
    game_event.finished = &finished;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeDeployZoneEventToMessage(RAD_UserId_t user,
                                                             uint32_t min_x,
                                                             uint32_t min_y,
                                                             uint32_t max_x,
                                                             uint32_t max_y,
                                                             uint8_t *out_message,
                                                             uint16_t capacity,
                                                             uint16_t *out_size)
{
    NetDeployZoneEvent deploy_zone = NET_DEPLOY_ZONE_EVENT__INIT;
    deploy_zone.user_id = user;
    deploy_zone.min_x = min_x;
    deploy_zone.min_y = min_y;
    deploy_zone.max_x = max_x;
    deploy_zone.max_y = max_y;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_DEPLOY_ZONE;
    game_event.deploy_zone = &deploy_zone;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}

RAD_NetCodecResult_t RAD_SerializeTilesEventToMessage(const RAD_Tile_t *tiles,
                                                        size_t number_of_tiles,
                                                        uint8_t *out_message,
                                                        uint16_t capacity,
                                                        uint16_t *out_size)
{
    if(number_of_tiles > RAD_NET_MAX_TILES_PER_EVENT)
    {
        return RAD_NET_CODEC_ERROR_OUT_OF_RANGE;
    }

    // Eine Kopie in die generierten Strukturen, dazu ein Zeiger je Feld --
    // repeated NetTile ist in protobuf-c ein Array von Zeigern. Gepackt werden nur
    // "number_of_tiles".
    NetTile net_tiles[RAD_NET_MAX_TILES_PER_EVENT];
    NetTile *tile_pointers[RAD_NET_MAX_TILES_PER_EVENT];

    for(size_t i = 0; i < number_of_tiles; ++i)
    {
        const RAD_Tile_t *tile = &tiles[i];
        // Die Hoehe ist so wenig negativ wie die Lage (world_definition.c: 0 bis 9).
        if(!RAD_NetFieldValid(tile->x, tile->y) || (tile->z < 0))
        {
            return RAD_NET_CODEC_ERROR_OUT_OF_RANGE;
        }

        net_tile__init(&net_tiles[i]);
        net_tiles[i].x = (uint32_t)tile->x;
        net_tiles[i].y = (uint32_t)tile->y;
        net_tiles[i].z = (uint32_t)tile->z;
        net_tiles[i].type = RAD_NetTileTypeFromTileType(tile->type);
        net_tiles[i].unit_id = tile->unit;
        net_tiles[i].victory = tile->victory;
        net_tiles[i].movement_modifier = tile->terrain.movement_modifier;
        net_tiles[i].cover = (uint32_t)tile->terrain.cover;
        net_tiles[i].impassable = tile->terrain.impassable;
        net_tiles[i].blocks_sight = tile->terrain.blocks_sight;

        tile_pointers[i] = &net_tiles[i];
    }

    NetTilesEvent tiles_event = NET_TILES_EVENT__INIT;
    tiles_event.n_tiles = number_of_tiles;
    tiles_event.tiles = tile_pointers;

    NetGameEvent game_event = NET_GAME_EVENT__INIT;
    game_event.event_case = NET_GAME_EVENT__EVENT_TILES;
    game_event.tiles = &tiles_event;

    return RAD_PackGameEvent(&game_event, out_message, capacity, out_size);
}
