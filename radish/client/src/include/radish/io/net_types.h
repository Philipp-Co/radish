#ifndef __RAD_IO_NET_TYPES_H__
#define __RAD_IO_NET_TYPES_H__

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

///
/// Die Typen, in denen der Client mit dem Server spricht -- eigene, kleine
/// Abbilder von protobuf/command.proto und tile.proto, keine aus game/.
///
/// **Der Client kennt das Spielmodul nicht.** Was er ueber die Welt weiss, kommt
/// ueber die Verbindung (net_codec.h) und steht in diesen Typen; die Regeln des
/// Spiels wendet der Server an. Die einzige Schnittstelle zwischen beiden ist
/// damit das .proto -- aendert sich game/, muss der Client davon nichts merken,
/// solange die Nachrichten gleich bleiben.
///

///
/// Id einer Figur, wie der Server sie schickt: -1 heisst keine
/// (RAD_NET_ENTITY_NONE), jede andere Zahl ist eine, die 0 eingeschlossen.
///
typedef int32_t RAD_NetEntityId_t;
#define RAD_NET_ENTITY_NONE ((RAD_NetEntityId_t)-1)

///
/// Uuid eines Benutzers. 0 heisst niemand.
///
typedef uint64_t RAD_NetUserId_t;

/// Kein Spieler -- solange der Client seine eigene Id nicht kennt.
#define RAD_NET_USER_NONE ((RAD_NetUserId_t)0)

///
/// Die oeffentliche Spieler-Id zur Kennung (Player.identifier im Backend): die
/// acht Zeichen als Big-Endian-Zahl, "aB3xK9pQ" -> 0x614233784B397051. Dieselbe
/// Rechnung wie RAD_ControlUserIdFromIdentifier im Spielserver
/// (game-server-core/src/include/radish/server/control/game_start.h) und
/// access.player_id im Backend -- nur so erkennt der Client sich selbst in dem,
/// was der Server schickt.
///
/// RAD_NET_USER_NONE fuer alles, was nicht genau acht Zeichen aus [A-Za-z0-9] ist.
///
static inline RAD_NetUserId_t RAD_NetUserIdFromIdentifier(const char *identifier)
{
    if(identifier == 0)
    {
        return RAD_NET_USER_NONE;
    }

    RAD_NetUserId_t user = 0;
    for(int i = 0; i < 8; ++i)
    {
        const char c = identifier[i];
        const int valid = (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9');
        if(!valid)
        {
            return RAD_NET_USER_NONE;
        }
        user = (user << 8) | (RAD_NetUserId_t)(unsigned char)c;
    }
    return (identifier[8] == '\0') ? user : RAD_NET_USER_NONE;
}

///
/// Sequenznummer eines Kommandos. Der Client vergibt sie selbst und zaehlt je
/// Kommando weiter; der Server schickt sie in der Antwort zurueck.
///
typedef uint64_t RAD_NetSequence_t;

typedef struct
{
    int16_t x;
    int16_t y;
} RAD_NetPosition_t;

///
/// Hoechstzahl der Felder eines Weges, das Startfeld eingeschlossen. Dieselbe
/// Grenze, die der Server anlegt -- ein laengerer Weg wird dort abgelehnt.
///
#define RAD_NET_PATH_MAX_STEPS 16

///
/// Ein Weg ueber das Raster. **steps_to[0] ist das Startfeld**, der Standort der
/// Figur, und kein Schritt fuer sich; steps_to[number_of_steps - 1] ist das Ziel.
/// Ein Weg braucht also mindestens zwei Felder.
///
typedef struct
{
    RAD_NetPosition_t steps_to[RAD_NET_PATH_MAX_STEPS];
    int8_t number_of_steps;
} RAD_NetPath_t;

///
/// Ein Zug, wie er hinausgeht (command.proto NetMoveCommand in einem
/// NetCommandRequest).
///
typedef struct
{
    RAD_NetSequence_t sequence;
    RAD_NetUserId_t user;
    RAD_NetEntityId_t entity;
    RAD_NetPath_t path;
} RAD_NetMoveRequest_t;

///
/// Ein Deployment, wie es hinausgeht (command.proto NetDeployCommand in einem
/// NetCommandRequest): die Einheit "entity" aus der Reserve des Absenders auf
/// das Feld "position", in Weltkoordinaten.
///
typedef struct
{
    RAD_NetSequence_t sequence;
    RAD_NetUserId_t user;
    RAD_NetEntityId_t entity;
    RAD_NetPosition_t position;
} RAD_NetDeployRequest_t;

///
/// Ein Angriff, wie er hinausgeht (command.proto NetAttackCommand in einem
/// NetCommandRequest): die Einheit "entity" des Absenders greift das Feld
/// "target" an, in Weltkoordinaten. Auch ein leeres Feld ist ein Ziel.
///
typedef struct
{
    RAD_NetSequence_t sequence;
    RAD_NetUserId_t user;
    RAD_NetEntityId_t entity;
    RAD_NetPosition_t target;
} RAD_NetAttackRequest_t;

///
/// Das Abgeben des Zuges, wie es hinausgeht (command.proto NetEndTurnCommand in
/// einem NetCommandRequest). Ohne Nutzlast: wer abgibt, ist der Absender.
///
typedef struct
{
    RAD_NetSequence_t sequence;
    RAD_NetUserId_t user;
} RAD_NetEndTurnRequest_t;

///
/// Platz fuer den Namen einer Einheit samt abschliessender Null -- derselbe wie im
/// Spiel (RAD_UNIT_NAME_MAX). Ein laengerer Name aus der Nachricht wird gekuerzt:
/// der Client zeigt ihn nur an.
///
#define RAD_NET_UNIT_NAME_MAX 32

///
/// Platz fuer den Bild-Schluessel einer Einheit samt Null -- derselbe wie im
/// Spiel (RAD_UNIT_SPRITE_KEY_MAX). Anders als ein Name wird er **nicht
/// gekuerzt**: ein gekuerzter Schluessel naennte ein anderes Bild. Ist er zu
/// lang, bleibt er leer, und der Client zeichnet ein Rechteck.
///
#define RAD_NET_UNIT_SPRITE_KEY_MAX 32

///
/// Hoechstzahl der Mitglieder einer Einheit und der Waffen eines Mitglieds --
/// dieselben wie im Spiel (RAD_UNIT_MAX_MEMBERS, RAD_UNIT_MAX_WEAPONS). Eine
/// Nachricht mit mehr liest der Codec nicht (net_codec.h).
///
#define RAD_NET_UNIT_MEMBERS_MAX 10
#define RAD_NET_MEMBER_WEAPONS_MAX 4

///
/// Eine Waffe eines Mitglieds (game.proto NetWeapon). "weapon_class" wie im
/// Spiel: 0 standard, 1 heavy, 2 super heavy.
///
typedef struct
{
    char name[RAD_NET_UNIT_NAME_MAX];
    uint32_t weapon_class;
    uint32_t shots;
    uint32_t strength;
    uint32_t min_range;
    uint32_t max_range;
    uint32_t penetration;
    bool requires_preparation;
    bool indirect_fire;
} RAD_NetWeapon_t;

///
/// Ein Mitglied einer Einheit (game.proto NetUnitMember).
///
typedef struct
{
    char profile[RAD_NET_UNIT_NAME_MAX];
    uint32_t health;
    uint32_t health_max;
    uint32_t armor;
    uint32_t toughness;
    uint32_t strength;
    uint32_t accuracy;
    RAD_NetWeapon_t weapons[RAD_NET_MEMBER_WEAPONS_MAX];
    uint32_t number_of_weapons;
} RAD_NetUnitMember_t;

///
/// Eine Einheit, vollstaendig (game.proto NetUnit): wer sie ist, wem sie
/// gehoert -- "owner" ist die oeffentliche Spieler-Id --, ihre Werte und alle
/// Mitglieder mit ihren Waffen. Wo sie steht, sagt sie nicht.
///
/// So kommt sie als Antwort auf eine Einheiten-Anfrage (NetUnitEvent), und so
/// steckt sie in RAD_NetReserveUnit_t und RAD_NetUnitDeployed_t.
/// "number_of_members" ist die Zahl der Mitglieder in "members" -- nicht das
/// gleichnamige Feld der Nachricht, das daneben ueberzaehlig ist.
///
typedef struct
{
    RAD_NetEntityId_t unit;
    RAD_NetUserId_t owner;
    char name[RAD_NET_UNIT_NAME_MAX];
    /// Welches Bild sie hat (NetUnit.sprite); leer fuer keins.
    char sprite[RAD_NET_UNIT_SPRITE_KEY_MAX];
    uint32_t movement;
    /// Wie weit sie sieht, in Feldern waagerecht plus senkrecht (NetUnit.sight_range).
    uint32_t sight_range;
    uint32_t transport_capacity;
    bool can_capture;
    RAD_NetUnitMember_t members[RAD_NET_UNIT_MEMBERS_MAX];
    uint32_t number_of_members;

    /// Was sie im laufenden Zug schon getan hat (NetUnit.deployed, moved,
    /// attacked): aufgestellt, gezogen, angegriffen.
    bool deployed;
    bool moved;
    bool attacked;

    /// Vorbereitet (NetUnit.prepared): einen ganzen eigenen Zug stillgestanden.
    bool prepared;
} RAD_NetUnit_t;

///
/// Eine Einheit in der Reserve (game.proto NetReserveUnitEvent, eine Nachricht je
/// Einheit): dem Spiel bekannt, auf dem Feld noch nicht. Die Nachricht ist nur
/// die Einheit selbst.
///
typedef RAD_NetUnit_t RAD_NetReserveUnit_t;

///
/// Eine Einheit, die jetzt auf dem Feld "position" steht (game.proto
/// NetUnitDeployedEvent). Der Server schickt es jedem Client, sobald eine
/// Einheit aufgestellt wurde, noch vor der Antwort auf das Kommando -- und mit
/// der ganzen Einheit, damit auch ein Client sie aufstellen kann, der die Reserve
/// nicht kennt.
///
typedef struct
{
    RAD_NetUnit_t unit;
    RAD_NetPosition_t position;
} RAD_NetUnitDeployed_t;

///
/// Eine Einheit ist gezogen (game.proto NetUnitMovedEvent): ihre Id und der Weg,
/// den sie wirklich gegangen ist -- steps_to[0] ihr alter Standort, der letzte
/// Eintrag das Feld, auf dem sie jetzt steht, dazwischen jedes Feld, damit sich
/// der Zug nachzeichnen laesst. Mindestens zwei Felder. Der Server schickt es
/// jedem Client, noch vor dem neuen Stand der Einheit und vor der Antwort auf
/// das Kommando.
///
typedef struct
{
    RAD_NetEntityId_t entity;
    RAD_NetPath_t path;
} RAD_NetUnitMoved_t;

///
/// Die Aufstellzone eines Spielers (game.proto NetDeployZoneEvent): das Rechteck
/// von "min" bis "max", beide Ecken eingeschlossen, in Weltkoordinaten. Der
/// Server schickt je Mitspieler eines auf eine Discover-Anfrage.
///
typedef struct
{
    RAD_NetUserId_t user;
    RAD_NetPosition_t min;
    RAD_NetPosition_t max;
} RAD_NetDeployZone_t;

///
/// Hoechstzahl der Eintraege je Waffe in einem Angriff: jede Waffe jedes
/// Mitglieds hoechstens einmal.
///
#define RAD_NET_ATTACK_WEAPONS_MAX (RAD_NET_UNIT_MEMBERS_MAX * RAD_NET_MEMBER_WEAPONS_MAX)

///
/// Was eine Waffe in einem Angriff bewirkt hat (game.proto
/// NetAttackWeaponResult): die Waffe "weapon" des Mitglieds "member" der
/// angreifenden Einheit, als Indizes in ihrer Reihenfolge (RAD_NetUnit_t). Die
/// Zaehler wie in RAD_NetUnitAttacked_t.
///
typedef struct
{
    uint32_t member;
    uint32_t weapon;
    uint32_t shots;
    uint32_t hits;
    uint32_t penetrations;
    uint32_t wounds;
    uint32_t members_killed;
} RAD_NetAttackWeapon_t;

///
/// Eine Einheit hat das Feld "target" angegriffen (game.proto
/// NetUnitAttackedEvent), in Weltkoordinaten, und was es bewirkt hat. Der Server
/// schickt es jedem Client fuer jeden Angriff, den er angenommen hat, noch vor
/// dem neuen Stand der beiden Einheiten und vor der Antwort auf das Kommando.
///
/// "victim" ist die Einheit, die auf dem Feld stand, RAD_NET_ENTITY_NONE fuer
/// ein leeres Feld. Die Zaehler sind die Stufen ihrer Schuesse: abgegeben,
/// getroffen, durch die Ruestung, gewirkt (= abgezogene Lebenspunkte).
///
/// "weapons" schluesselt sie nach Waffen auf (RAD_NetAttackWeapon_t), ein
/// Eintrag je Waffe, die geschossen hat. Leer, wenn der Schuetze unbekannt ist
/// oder der Server die Liste nicht mehr in die Nachricht bekam.
///
typedef struct
{
    RAD_NetEntityId_t entity;
    RAD_NetPosition_t target;
    RAD_NetEntityId_t victim;
    uint32_t shots;
    uint32_t hits;
    uint32_t penetrations;
    uint32_t wounds;
    uint32_t members_killed;
    bool victim_destroyed;
    uint32_t number_of_weapons;
    RAD_NetAttackWeapon_t weapons[RAD_NET_ATTACK_WEAPONS_MAX];
} RAD_NetUnitAttacked_t;

///
/// Eine Einheit ist zerstoert und vom Feld "position" genommen (game.proto
/// NetUnitDestroyedEvent). Der Client vergisst sie.
///
typedef struct
{
    RAD_NetEntityId_t entity;
    RAD_NetPosition_t position;
} RAD_NetUnitDestroyed_t;

///
/// Eine fremde Einheit ist in die Sicht gekommen (game.proto
/// NetUnitSightedEvent): ganz, wie beim Aufstellen, und das Feld, auf dem sie
/// steht. Der Client kennt sie womoeglich noch nicht.
///
typedef struct
{
    RAD_NetUnit_t unit;
    RAD_NetPosition_t position;
} RAD_NetUnitSighted_t;

///
/// Eine fremde Einheit ist aus der Sicht verschwunden (game.proto
/// NetUnitLostEvent): ihre Id und das Feld, auf dem sie zuletzt zu sehen war.
/// Zerstoert ist sie nicht -- der Client nimmt sie vom Feld und behaelt sie.
///
typedef struct
{
    RAD_NetEntityId_t entity;
    RAD_NetPosition_t position;
} RAD_NetUnitLost_t;

///
/// Wie viele Mitspieler ein Spielende hoechstens mit Punkten nennt; was der Server
/// darueber hinaus schickt, faellt weg.
///
#define RAD_NET_GAME_FINISHED_PLAYERS_MAX 2

///
/// Warum ein Spiel vorbei ist (game.proto NetGameEndReason): nach der letzten
/// Runde nach Punkten, oder weil einer keine Einheit mehr hat.
///
typedef enum
{
    RAD_NET_GAME_END_NONE = 0,
    RAD_NET_GAME_END_ROUNDS,
    RAD_NET_GAME_END_ELIMINATED
} RAD_NetGameEndReason_t;

///
/// Das Ende des Spiels (game.proto NetGameFinishedEvent): wer gewonnen hat --
/// RAD_NET_USER_NONE bei einem Unentschieden --, warum, und die Punkte der
/// Mitspieler, "number_of_players" belegt.
///
typedef struct
{
    RAD_NetUserId_t winner;
    RAD_NetGameEndReason_t reason;
    RAD_NetUserId_t users[RAD_NET_GAME_FINISHED_PLAYERS_MAX];
    uint32_t scores[RAD_NET_GAME_FINISHED_PLAYERS_MAX];
    size_t number_of_players;
} RAD_NetGameFinished_t;

///
/// Die Antwort des Servers auf einen Zug (command.proto NetCommandResponse). Der
/// Server wiederholt darin das Kommando, also den angefragten Weg; "success" sagt,
/// ob er es angenommen hat. Wie weit die Einheit wirklich kam, sagt das Ereignis
/// davor (RAD_NetUnitMoved_t). Die Beschreibung, die er mitschickt, faellt weg.
///
typedef struct
{
    RAD_NetSequence_t sequence;
    RAD_NetUserId_t user;
    bool success;
    RAD_NetEntityId_t entity;
    RAD_NetPath_t path;
} RAD_NetCommandResponse_t;

///
/// Die Antwort des Servers auf ein Deployment (command.proto NetCommandResponse
/// mit NetDeployCommand), wie RAD_NetCommandResponse_t fuer einen Zug: der
/// Server wiederholt darin das Kommando, "success" sagt, ob er die Einheit
/// "entity" auf "position" gestellt hat. Er schickt sie jedem Client, nicht nur
/// dem, der deployt hat -- "user" nennt den.
///
typedef struct
{
    RAD_NetSequence_t sequence;
    RAD_NetUserId_t user;
    bool success;
    RAD_NetEntityId_t entity;
    RAD_NetPosition_t position;
} RAD_NetDeployResponse_t;

///
/// Platz fuer die Beschreibung in einer Antwort (command.proto
/// NetCommandResponse.description) samt abschliessender Null. Eine laengere
/// wird gekuerzt -- sie ist nur zum Anzeigen.
///
#define RAD_NET_DESCRIPTION_MAX 96

///
/// Die Antwort des Servers auf einen Angriff (command.proto NetCommandResponse
/// mit NetAttackCommand), wie RAD_NetDeployResponse_t: an jeden Client, "user"
/// nennt den, der angegriffen hat; "success" sagt, ob der Server den Angriff
/// angenommen hat, "description" sonst den Grund.
///
typedef struct
{
    RAD_NetSequence_t sequence;
    RAD_NetUserId_t user;
    bool success;
    RAD_NetEntityId_t entity;
    RAD_NetPosition_t target;
    char description[RAD_NET_DESCRIPTION_MAX];
} RAD_NetAttackResponse_t;

///
/// Die Antwort des Servers auf ein Abgeben (command.proto NetCommandResponse
/// mit NetEndTurnCommand), wie RAD_NetDeployResponse_t: an jeden Client, "user"
/// nennt den, der abgegeben hat. Wer danach dran ist, steht nicht darin -- das
/// kommt vorher als eigenes Ereignis (game.proto NetCurrentPlayerEvent).
///
typedef struct
{
    RAD_NetSequence_t sequence;
    RAD_NetUserId_t user;
    bool success;
} RAD_NetEndTurnResponse_t;

///
/// Wire-Typ eines Tiles (tile.proto NetTileType). Die Wire-Werte sind eine eigene
/// Tabelle (0 unbekannt, 1 ground, 2 water, 3 void, ab 4 die spaeteren). WATER
/// ist auf der Strecke das seichte Wasser.
///
typedef enum
{
    RAD_NET_TILE_TYPE_UNKNOWN = 0,
    RAD_NET_TILE_TYPE_GROUND,
    RAD_NET_TILE_TYPE_WATER,
    RAD_NET_TILE_TYPE_VOID,
    RAD_NET_TILE_TYPE_MUD,
    RAD_NET_TILE_TYPE_MEADOW,
    RAD_NET_TILE_TYPE_FOREST,
    RAD_NET_TILE_TYPE_WATER_DEEP,
    RAD_NET_TILE_TYPE_CITY,
    RAD_NET_TILE_TYPE_ROAD,
    RAD_NET_TILE_TYPE_FORTIFICATION,
    RAD_NET_TILE_TYPE_DRAGONS_TEETH,
    RAD_NET_TILE_TYPE_HIGH_GRASS
} RAD_NetTileType_t;

///
/// Wire-Abbild eines Tiles (tile.proto NetTile).
///
typedef struct RAD_NetTile RAD_NetTile_t;
struct RAD_NetTile
{
    uint32_t x;
    uint32_t y;
    uint32_t z;
    RAD_NetTileType_t type;
    RAD_NetEntityId_t entity_id;

    /// Ein Siegfeld (NetTile.victory).
    bool victory;

    ///
    /// Das Gelaende, wie der Server es fuehrt (NetTile.movement_modifier, cover,
    /// impassable, blocks_sight): MV, CV, ob das Feld zu betreten ist und ob es
    /// die Sicht dahinter versperrt.
    ///
    int32_t movement_modifier;
    uint32_t cover;
    bool impassable;
    bool blocks_sight;
};

///
/// Name eines Wire-Typs fuers Log: "ground", "water", "void", "unbekannt".
/// Immer ein gueltiger Zeiger.
///
const char* RAD_NetTileTypeText(RAD_NetTileType_t type);

#endif
