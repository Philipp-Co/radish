#include <unity.h>
#include <string.h>
#include <radish/game/game.h>

// Der Test gehoert zum Modul und sieht deshalb den Spielzustand: er liest an der
// Einheit nach, was der Angriff hinterlassen hat. Die Begruendung fuer diesen
// Suchpfad steht in test/CMakeLists.txt.
#include <radish/game/model/game.h>
#include <radish/game/model/world/world.h>

///
/// Der Angriff auf ein Feld (RAD_COMMAND_TYPE_ATTACK): die Fabrik, die Regel
/// (RAD_GameCheckAttack), was er an der Einheit hinterlaesst (RAD_Unit_t.turn),
/// und der Kampf selbst (RAD_AttackResult_t).
///
/// **Die Kampftests kennen die Wuerfelfolge nicht und brauchen sie nicht.** Ein
/// W10 zeigt 1 bis 10: gegen 1 gelingt jeder Wurf, gegen 11 keiner. So laesst
/// sich jede Stufe eines Schusses erzwingen oder verhindern.
///
/// Ein Spieler genuegt: gibt er ab, ist er wieder dran, und es ist ein neuer Zug
/// (RAD_GameEndTurn).
///

static const RAD_UserId_t angreifer = (RAD_UserId_t)0x4711;

/// Sichtweite der Einheiten aus bewaffnete_figur: weiter als jede Entfernung in den Tests.
#define RAD_TEST_SICHTWEITE 20

static RAD_EventManager_t *events;
static RAD_Game_t *game;

static void aufbauen(void)
{
    events = RAD_CreateEventManager();
    TEST_ASSERT_NOT_NULL(events);
    game = RAD_CreateGame(events, angreifer);
    TEST_ASSERT_NOT_NULL(game);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddPlayer(game, angreifer));
}

static void abbauen(void)
{
    RAD_DestroyGame(&game);
    RAD_DestroyEventManager(&events);
}

static void greife_an(RAD_UnitId_t figur, int16_t x, int16_t y)
{
    RAD_Command_t command = {0};
    TEST_ASSERT_TRUE(RAD_GameAttack(game, figur, x, y, &command));
    RAD_GameExecuteCommand(game, &command);
}

static bool hat_angegriffen(RAD_UnitId_t figur)
{
    return RAD_WorldUnitById(&game->world, figur)->turn.attacked;
}

/// Gibt der Einheit ein Mitglied mit einer Waffe von "min_range" bis "max_range".
static void bewaffne(RAD_UnitId_t figur, int16_t min_range, int16_t max_range)
{
    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, figur);
    TEST_ASSERT_NOT_NULL(unit);
    unit->number_of_members = 1;
    unit->members[0].number_of_weapons = 1;
    unit->members[0].weapons[0].min_range = min_range;
    unit->members[0].weapons[0].max_range = max_range;
}

///
/// Eine Einheit des Angreifers auf (x, y), deren Waffe "max_range" Felder weit
/// reicht. Sie sieht weit (RAD_TEST_SICHTWEITE) -- angegriffen wird nur, was
/// ihr Besitzer sieht, und die meisten Tests wollen davon nichts wissen.
///
static RAD_UnitId_t bewaffnete_figur(int16_t x, int16_t y, int16_t max_range)
{
    const RAD_UnitId_t figur = RAD_WorldSpawnUnit(&game->world, RAD_UNIT_TYPE_PLAYER, x, y, NULL);
    TEST_ASSERT_NOT_EQUAL(RAD_UNIT_NONE, figur);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, angreifer, figur));
    RAD_WorldUnitById(&game->world, figur)->sight_range = RAD_TEST_SICHTWEITE;
    bewaffne(figur, 0, max_range);
    // Ein Feld weit ziehen koennen, wie eine aus einer Armee.
    RAD_WorldUnitById(&game->world, figur)->movement = 1;
    return figur;
}

///
/// Die Fabrik fuellt Kopf und Ziel; eine Id unter 0 weist sie ab, ohne "output"
/// anzufassen und ohne eine Nummer zu verbrauchen.
///
void test_attack_fabrik_fuellt_das_kommando(void)
{
    aufbauen();

    RAD_Command_t command = {0};
    TEST_ASSERT_TRUE(RAD_GameAttack(game, 3, 5, 6, &command));
    TEST_ASSERT_EQUAL_INT(RAD_COMMAND_TYPE_ATTACK, command.header.type);
    TEST_ASSERT_EQUAL_UINT64(angreifer, command.header.user);
    TEST_ASSERT_EQUAL_UINT64(1, command.header.sequence);
    TEST_ASSERT_EQUAL_INT(3, command.command.attack.unit);
    TEST_ASSERT_EQUAL_INT(5, command.command.attack.x);
    TEST_ASSERT_EQUAL_INT(6, command.command.attack.y);

    TEST_ASSERT_FALSE(RAD_GameAttack(game, RAD_UNIT_NONE, 1, 1, &command));
    TEST_ASSERT_EQUAL_INT(3, command.command.attack.unit);
    TEST_ASSERT_FALSE(RAD_GameAttack(NULL, 3, 1, 1, &command));
    TEST_ASSERT_FALSE(RAD_GameAttack(game, 3, 1, 1, NULL));

    TEST_ASSERT_TRUE(RAD_GameAttack(game, 3, 5, 6, &command));
    TEST_ASSERT_EQUAL_UINT64(2, command.header.sequence);

    abbauen();
}

///
/// **Eine gerade aufgestellte Einheit greift nicht an** -- erst im naechsten Zug.
///
void test_attack_frisch_aufgestellt_greift_nicht_an(void)
{
    aufbauen();

    RAD_Unit_t values = { .number_of_members = 1, .sight_range = RAD_TEST_SICHTWEITE };
    RAD_UnitId_t figur = RAD_UNIT_NONE;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddUnit(game, angreifer, &values, &figur));

    bewaffne(figur, 0, 3);

    RAD_Command_t deploy = {0};
    TEST_ASSERT_TRUE(RAD_GameDeployUnit(game, figur, 3, 4, &deploy));
    RAD_GameExecuteCommand(game, &deploy);

    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_UNIT_JUST_DEPLOYED, RAD_GameCheckAttack(game, angreifer, figur, 5, 4));
    TEST_ASSERT_FALSE(RAD_GameUnitCanAttack(game, figur));

    greife_an(figur, 5, 4);
    TEST_ASSERT_FALSE(hat_angegriffen(figur));

    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameEndTurn(game, angreifer));
    TEST_ASSERT_TRUE(RAD_GameUnitCanAttack(game, figur));

    greife_an(figur, 5, 4);
    TEST_ASSERT_TRUE(hat_angegriffen(figur));

    abbauen();
}

///
/// **Einmal je Zug:** der zweite Angriff im selben Zug wird abgelehnt, nach dem
/// Zugwechsel geht es wieder. Ein leeres Feld ist ein gueltiges Ziel.
///
void test_attack_nur_einmal_je_zug(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 3);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));

    greife_an(figur, 4, 2);
    TEST_ASSERT_TRUE(hat_angegriffen(figur));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_UNIT_ALREADY_ATTACKED, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));
    TEST_ASSERT_FALSE(RAD_GameUnitCanAttack(game, figur));

    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameEndTurn(game, angreifer));
    TEST_ASSERT_FALSE(hat_angegriffen(figur));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));

    abbauen();
}

///
/// **Ziehen und Angreifen zaehlen getrennt**, in beiden Reihenfolgen.
///
void test_attack_und_move_sind_unabhaengig(void)
{
    aufbauen();

    const RAD_UnitId_t erst_zug = bewaffnete_figur(1, 1, 3);
    const RAD_UnitId_t erst_angriff = bewaffnete_figur(1, 5, 3);

    // Erst ziehen, dann angreifen.
    const RAD_Path_t weg = {
        .steps_to = { { .x = 1, .y = 1 }, { .x = 2, .y = 1 } },
        .number_of_steps = 2
    };
    RAD_Command_t move = {0};
    TEST_ASSERT_TRUE(RAD_GameMoveUnit(game, erst_zug, &weg, &move));
    RAD_GameExecuteCommand(game, &move);
    TEST_ASSERT_TRUE(RAD_WorldUnitById(&game->world, erst_zug)->turn.moved);
    TEST_ASSERT_TRUE(RAD_GameUnitCanAttack(game, erst_zug));

    greife_an(erst_zug, 4, 1);
    TEST_ASSERT_TRUE(hat_angegriffen(erst_zug));

    // Erst angreifen, dann ziehen.
    greife_an(erst_angriff, 4, 5);
    TEST_ASSERT_TRUE(hat_angegriffen(erst_angriff));
    TEST_ASSERT_TRUE(RAD_GameUnitCanMove(game, erst_angriff));

    const RAD_Path_t danach = {
        .steps_to = { { .x = 1, .y = 5 }, { .x = 2, .y = 5 } },
        .number_of_steps = 2
    };
    TEST_ASSERT_TRUE(RAD_GameMoveUnit(game, erst_angriff, &danach, &move));
    RAD_GameExecuteCommand(game, &move);
    TEST_ASSERT_EQUAL_INT(2, RAD_WorldUnitById(&game->world, erst_angriff)->x);
    TEST_ASSERT_TRUE(RAD_WorldUnitById(&game->world, erst_angriff)->turn.moved);

    abbauen();
}

///
/// **Ein Ziel ausserhalb der Welt ist keins:** abgelehnt, und es zaehlt nicht.
/// Ebenso wenig greift an, was nicht auf dem Feld steht.
///
void test_attack_ohne_gueltiges_ziel_oder_figur_zaehlt_nicht(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 20);
    const int16_t draussen = (int16_t)RAD_WORLD_WIDTH;

    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_OUT_OF_BOUNDS, RAD_GameCheckAttack(game, angreifer, figur, draussen, 2));
    greife_an(figur, draussen, 2);
    TEST_ASSERT_FALSE(hat_angegriffen(figur));

    RAD_Unit_t values = { .number_of_members = 1 };
    RAD_UnitId_t reserve = RAD_UNIT_NONE;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddUnit(game, angreifer, &values, &reserve));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_UNIT_NOT_DEPLOYED, RAD_GameCheckAttack(game, angreifer, reserve, 2, 3));
    greife_an(reserve, 2, 3);
    TEST_ASSERT_FALSE(hat_angegriffen(reserve));

    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NO_UNIT, RAD_GameCheckAttack(game, angreifer, 99, 2, 3));

    abbauen();
}

///
/// **Die Reichweite:** wenigstens eine Waffe muss die Entfernung abdecken, in
/// Feldern waagerecht plus senkrecht, von min_range bis max_range. Das eigene
/// Feld ist nie ein Ziel. Was nicht reicht, zaehlt nicht als Angriff.
///
void test_attack_prueft_die_reichweite(void)
{
    aufbauen();

    // Eine Waffe von 2 bis 3 Feldern.
    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 3);
    bewaffne(figur, 2, 3);

    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_OUT_OF_RANGE, RAD_GameCheckAttack(game, angreifer, figur, 2, 2));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_OUT_OF_RANGE, RAD_GameCheckAttack(game, angreifer, figur, 3, 2));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 3, 4));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_OUT_OF_RANGE, RAD_GameCheckAttack(game, angreifer, figur, 4, 4));

    greife_an(figur, 4, 4);
    TEST_ASSERT_FALSE(hat_angegriffen(figur));

    // Eine zweite Waffe ohne Mindestweite deckt das Nachbarfeld ab.
    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, figur);
    unit->members[0].number_of_weapons = 2;
    unit->members[0].weapons[1].min_range = 0;
    unit->members[0].weapons[1].max_range = 1;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 3, 2));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_OUT_OF_RANGE, RAD_GameCheckAttack(game, angreifer, figur, 2, 2));

    // Ohne Waffen reicht nichts.
    const RAD_UnitId_t unbewaffnet = RAD_WorldSpawnUnit(&game->world, RAD_UNIT_TYPE_PLAYER, 6, 6, NULL);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, angreifer, unbewaffnet));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_OUT_OF_RANGE, RAD_GameCheckAttack(game, angreifer, unbewaffnet, 6, 5));

    abbauen();
}

///
/// Mitschrift des attacked-Ereignisses (event_manager.h).
///
typedef struct
{
    int32_t attacked;
    int32_t destroyed;
    RAD_AttackResult_t result;
} RAD_AngriffMitschrift_t;

static RAD_AngriffMitschrift_t angriffe;

static void notiere_angriff(void *user_argument, const RAD_AttackResult_t *result)
{
    RAD_AngriffMitschrift_t *m = user_argument;
    m->attacked++;
    m->result = *result;
}

static void notiere_zerstoerung(void *user_argument, const RAD_Unit_t *unit, int32_t x, int32_t y)
{
    RAD_AngriffMitschrift_t *m = user_argument;
    (void)unit; (void)x; (void)y;
    m->destroyed++;
}

static void ohne_belang(void *user_argument, const RAD_Unit_t *unit, int32_t x, int32_t y)
{
    (void)user_argument; (void)unit; (void)x; (void)y;
}

static void ohne_zug(void *user_argument, const RAD_Unit_t *unit, const RAD_Path_t *path, int32_t result)
{
    (void)user_argument; (void)unit; (void)path; (void)result;
}

/// Meldet die Ereignisse der Einheiten in "angriffe", vorher geleert.
static void mitschreiben(void)
{
    memset(&angriffe, 0, sizeof(angriffe));
    RAD_EventManagerSubscribeToUnitEvents(events, (RAD_EventsUnitChangedCallback_t){
        .user_argument = &angriffe,
        .spawned = ohne_belang,
        .destroyed = notiere_zerstoerung,
        .moved = ohne_zug,
        .attacked = notiere_angriff
    });
}

///
/// **Ein angenommener Angriff wird gemeldet** -- einmal, mit Einheit und Ziel,
/// und erst, nachdem er gezaehlt ist. Ein abgelehnter wird nicht gemeldet.
///
void test_attack_meldet_den_angriff(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 3);

    mitschreiben();

    // Ausser Reichweite: abgelehnt, nichts gemeldet.
    greife_an(figur, 7, 7);
    TEST_ASSERT_EQUAL_INT(0, angriffe.attacked);

    greife_an(figur, 4, 2);
    TEST_ASSERT_EQUAL_INT(1, angriffe.attacked);
    TEST_ASSERT_EQUAL_INT(figur, angriffe.result.attacker);
    TEST_ASSERT_EQUAL_INT(4, angriffe.result.x);
    TEST_ASSERT_EQUAL_INT(2, angriffe.result.y);

    // Ein zweiter im selben Zug ist abgelehnt.
    greife_an(figur, 3, 2);
    TEST_ASSERT_EQUAL_INT(1, angriffe.attacked);

    abbauen();
}

///
/// Ein Schuetze auf (x, y): ein Mitglied mit Genauigkeit "accuracy" und einer
/// Waffe, die bis 5 Felder reicht, mit "shots" Schuessen, Staerke "strength"
/// und Durchschlag "penetration".
///
static RAD_UnitId_t schuetze(int16_t x, int16_t y, int16_t accuracy, int16_t shots, int16_t strength, int16_t penetration)
{
    const RAD_UnitId_t figur = bewaffnete_figur(x, y, 5);
    RAD_UnitMember_t *member = &RAD_WorldUnitById(&game->world, figur)->members[0];
    member->accuracy = accuracy;
    member->weapons[0].shots = shots;
    member->weapons[0].strength = strength;
    member->weapons[0].penetration = penetration;
    return figur;
}

///
/// Ein Ziel auf (x, y) mit "members" Mitgliedern, jedes mit "health"
/// Lebenspunkten, Ruestung "armor" und Widerstand "toughness". Die Profile
/// heissen "A", "B", "C" ... in ihrer Reihenfolge.
///
static RAD_UnitId_t ziel(int16_t x, int16_t y, int32_t members, int16_t health, int16_t armor, int16_t toughness)
{
    const RAD_UnitId_t figur = RAD_WorldSpawnUnit(&game->world, RAD_UNIT_TYPE_PLAYER, x, y, NULL);
    TEST_ASSERT_NOT_EQUAL(RAD_UNIT_NONE, figur);
    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, figur);
    unit->number_of_members = members;
    for(int32_t m = 0; m < members; ++m)
    {
        unit->members[m].profile[0] = (char)('A' + m);
        unit->members[m].health = health;
        unit->members[m].health_max = health;
        unit->members[m].armor = armor;
        unit->members[m].toughness = toughness;
    }
    return figur;
}

static const RAD_Unit_t* einheit(RAD_UnitId_t figur)
{
    return RAD_WorldUnitById(&game->world, figur);
}

/// Stufe 1 scheitert immer: kein Treffer, keine weitere Stufe, kein Schaden.
void test_kampf_verfehlt(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 11, 5, 10, 10);
    const RAD_UnitId_t getroffene = ziel(4, 2, 1, 3, 0, 0);

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(angreifende, angriffe.result.attacker);
    TEST_ASSERT_EQUAL_INT(getroffene, angriffe.result.target);
    TEST_ASSERT_EQUAL_INT(5, angriffe.result.shots);
    TEST_ASSERT_EQUAL_INT(0, angriffe.result.hits);
    TEST_ASSERT_EQUAL_INT(3, einheit(getroffene)->members[0].health);

    abbauen();
}

/// Stufe 2 scheitert immer: getroffen, aber nicht durch die Ruestung.
void test_kampf_prallt_an_der_ruestung_ab(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 1, 5, 10, 0);
    const RAD_UnitId_t getroffene = ziel(4, 2, 1, 3, 11, 0);

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(5, angriffe.result.hits);
    TEST_ASSERT_EQUAL_INT(0, angriffe.result.penetrations);
    TEST_ASSERT_EQUAL_INT(3, einheit(getroffene)->members[0].health);

    abbauen();
}

/// Durchschlag zaehlt zum Wurf: gegen Ruestung 11 kommt Durchschlag 10 immer durch.
void test_kampf_durchschlag_hilft_gegen_ruestung(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 1, 5, 0, 10);
    ziel(4, 2, 1, 3, 11, 11);

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(5, angriffe.result.penetrations);
    TEST_ASSERT_EQUAL_INT(0, angriffe.result.wounds);

    abbauen();
}

/// Stufe 3 scheitert immer: durch die Ruestung, aber ohne Wirkung.
void test_kampf_ohne_wirkung_gegen_den_widerstand(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 1, 5, 0, 0);
    const RAD_UnitId_t getroffene = ziel(4, 2, 1, 3, 0, 11);

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(5, angriffe.result.penetrations);
    TEST_ASSERT_EQUAL_INT(0, angriffe.result.wounds);
    TEST_ASSERT_EQUAL_INT(3, einheit(getroffene)->members[0].health);

    abbauen();
}

/// Alles gelingt: jeder Schuss kostet einen Lebenspunkt, der Hoechstwert bleibt.
void test_kampf_jeder_wirkende_schuss_kostet_einen_lebenspunkt(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 1, 3, 0, 0);
    const RAD_UnitId_t getroffene = ziel(4, 2, 1, 5, 0, 0);

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(3, angriffe.result.shots);
    TEST_ASSERT_EQUAL_INT(3, angriffe.result.hits);
    TEST_ASSERT_EQUAL_INT(3, angriffe.result.penetrations);
    TEST_ASSERT_EQUAL_INT(3, angriffe.result.wounds);
    TEST_ASSERT_EQUAL_INT(0, angriffe.result.members_killed);
    TEST_ASSERT_FALSE(angriffe.result.target_destroyed);
    TEST_ASSERT_EQUAL_INT(2, einheit(getroffene)->members[0].health);
    TEST_ASSERT_EQUAL_INT(5, einheit(getroffene)->members[0].health_max);

    abbauen();
}

///
/// Ein Mitglied ohne Lebenspunkte ist weg; die anderen ruecken auf, in ihrer
/// Reihenfolge. Welches getroffen wird, entscheidet der Wurf -- geprueft wird
/// deshalb, was davon unabhaengig gilt.
///
void test_kampf_ein_mitglied_faellt_und_die_anderen_ruecken_auf(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 1, 1, 0, 0);
    const RAD_UnitId_t getroffene = ziel(4, 2, 3, 1, 0, 0);

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(1, angriffe.result.members_killed);
    TEST_ASSERT_FALSE(angriffe.result.target_destroyed);

    const RAD_Unit_t *unit = einheit(getroffene);
    TEST_ASSERT_EQUAL_INT(2, unit->number_of_members);
    TEST_ASSERT_EQUAL_INT(RAD_UNIT_STATE_DEPLOYED, unit->state);
    TEST_ASSERT_TRUE(unit->members[0].profile[0] < unit->members[1].profile[0]);
    TEST_ASSERT_EQUAL_INT(1, unit->members[0].health);
    TEST_ASSERT_EQUAL_INT(1, unit->members[1].health);
    TEST_ASSERT_EQUAL_INT(0, unit->members[2].profile[0]);

    abbauen();
}

///
/// Das letzte Mitglied faellt: die Einheit ist zerstoert und vom Feld, und der
/// Angriff ist zu Ende -- die uebrigen neun Schuesse werden nicht abgegeben.
///
void test_kampf_die_einheit_faellt_und_der_angriff_endet(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 1, 10, 0, 0);
    const RAD_UnitId_t getroffene = ziel(4, 2, 1, 1, 0, 0);

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(1, angriffe.result.shots);
    TEST_ASSERT_EQUAL_INT(1, angriffe.result.members_killed);
    TEST_ASSERT_TRUE(angriffe.result.target_destroyed);
    TEST_ASSERT_EQUAL_INT(getroffene, angriffe.result.target);
    TEST_ASSERT_EQUAL_INT(1, angriffe.destroyed);

    TEST_ASSERT_EQUAL_INT(RAD_UNIT_STATE_DESTROYED, einheit(getroffene)->state);
    TEST_ASSERT_EQUAL_INT(RAD_UNIT_NONE, RAD_WorldTileAt(&game->world, 4, 2)->unit);
    TEST_ASSERT_TRUE(RAD_WorldIsConsistent(&game->world));

    abbauen();
}

/// Faellt die letzte Einheit eines Spielers, hat er verloren.
void test_kampf_die_letzte_einheit_faellt_und_das_spiel_endet(void)
{
    aufbauen();
    const RAD_UserId_t verteidiger = (RAD_UserId_t)0x0815;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddPlayer(game, verteidiger));

    RAD_Unit_t values = { .number_of_members = 1, .sight_range = RAD_TEST_SICHTWEITE };
    RAD_UnitId_t angreifende = RAD_UNIT_NONE;
    RAD_UnitId_t getroffene = RAD_UNIT_NONE;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddUnit(game, angreifer, &values, &angreifende));
    values.members[0].health = 1;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddUnit(game, verteidiger, &values, &getroffene));
    TEST_ASSERT_TRUE(RAD_WorldDeployUnit(&game->world, angreifende, 2, 2, NULL));
    TEST_ASSERT_TRUE(RAD_WorldDeployUnit(&game->world, getroffene, 4, 2, NULL));

    bewaffne(angreifende, 0, 5);
    RAD_UnitMember_t *member = &RAD_WorldUnitById(&game->world, angreifende)->members[0];
    member->accuracy = 1;
    member->weapons[0].shots = 1;

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_TRUE(RAD_GameIsFinished(game));
    TEST_ASSERT_EQUAL_UINT64(angreifer, RAD_GameWinner(game));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_END_ELIMINATED, RAD_GameEndReason(game));

    abbauen();
}

///
/// Es feuert jede Waffe jedes Mitglieds, die das Feld erreicht -- mit allen
/// ihren Schuessen und der Genauigkeit ihres Traegers. Eine Waffe ausser
/// Reichweite schweigt.
///
void test_kampf_jede_waffe_in_reichweite_feuert(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 11, 2, 0, 0);
    ziel(4, 2, 1, 100, 11, 11);

    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, angreifende);
    // Das erste Mitglied traegt dazu eine Waffe, die nur das Nachbarfeld erreicht.
    unit->members[0].number_of_weapons = 2;
    unit->members[0].weapons[1].max_range = 1;
    unit->members[0].weapons[1].shots = 7;
    // Ein zweites Mitglied, das immer trifft, mit drei Schuessen.
    unit->number_of_members = 2;
    unit->members[1] = unit->members[0];
    unit->members[1].accuracy = 1;
    unit->members[1].number_of_weapons = 1;
    unit->members[1].weapons[0].shots = 3;

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(5, angriffe.result.shots);
    TEST_ASSERT_EQUAL_INT(3, angriffe.result.hits);

    abbauen();
}

///
/// **Gezaehlt wird je Waffe** (RAD_AttackWeaponResult_t): ein Eintrag je Waffe,
/// die geschossen hat, in der Reihenfolge des Kampfes -- die ausser Reichweite
/// fehlt. Zusammen ergeben die Eintraege die Zaehler des Angriffs.
///
void test_kampf_zaehlt_je_waffe(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 11, 2, 0, 0);
    ziel(4, 2, 1, 100, 0, 11);

    // Wie oben: Mitglied 0 verfehlt mit Waffe 0, seine Waffe 1 reicht nicht,
    // Mitglied 1 trifft mit seiner einen Waffe immer und kommt immer durch.
    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, angreifende);
    unit->members[0].number_of_weapons = 2;
    unit->members[0].weapons[1].max_range = 1;
    unit->members[0].weapons[1].shots = 7;
    unit->number_of_members = 2;
    unit->members[1] = unit->members[0];
    unit->members[1].accuracy = 1;
    unit->members[1].number_of_weapons = 1;
    unit->members[1].weapons[0].shots = 3;

    greife_an(angreifende, 4, 2);

    const RAD_AttackResult_t *result = &angriffe.result;
    TEST_ASSERT_EQUAL_INT(2, result->number_of_weapons);

    TEST_ASSERT_EQUAL_INT(0, result->weapons[0].member);
    TEST_ASSERT_EQUAL_INT(0, result->weapons[0].weapon);
    TEST_ASSERT_EQUAL_INT(2, result->weapons[0].shots);
    TEST_ASSERT_EQUAL_INT(0, result->weapons[0].hits);

    TEST_ASSERT_EQUAL_INT(1, result->weapons[1].member);
    TEST_ASSERT_EQUAL_INT(0, result->weapons[1].weapon);
    TEST_ASSERT_EQUAL_INT(3, result->weapons[1].shots);
    TEST_ASSERT_EQUAL_INT(3, result->weapons[1].hits);
    TEST_ASSERT_EQUAL_INT(3, result->weapons[1].penetrations);
    TEST_ASSERT_EQUAL_INT(0, result->weapons[1].wounds);

    TEST_ASSERT_EQUAL_INT(result->shots, result->weapons[0].shots + result->weapons[1].shots);
    TEST_ASSERT_EQUAL_INT(result->hits, result->weapons[0].hits + result->weapons[1].hits);
    TEST_ASSERT_EQUAL_INT(result->penetrations,
                          result->weapons[0].penetrations + result->weapons[1].penetrations);

    abbauen();
}

///
/// Faellt das Ziel, kommt keine Waffe mehr dran -- und bekommt keinen Eintrag.
/// Die Waffe, deren Schuss es fallen liess, zaehlt das gefallene Mitglied.
///
void test_kampf_nach_dem_fall_keine_waffe_mehr(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 1, 4, 0, 0);
    ziel(4, 2, 1, 1, 0, 0);

    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, angreifende);
    unit->number_of_members = 2;
    unit->members[1] = unit->members[0];

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_TRUE(angriffe.result.target_destroyed);
    TEST_ASSERT_EQUAL_INT(1, angriffe.result.number_of_weapons);
    TEST_ASSERT_EQUAL_INT(0, angriffe.result.weapons[0].member);
    TEST_ASSERT_EQUAL_INT(1, angriffe.result.weapons[0].shots);
    TEST_ASSERT_EQUAL_INT(1, angriffe.result.weapons[0].wounds);
    TEST_ASSERT_EQUAL_INT(1, angriffe.result.weapons[0].members_killed);

    abbauen();
}

/// Ein leeres Feld: der Angriff zaehlt, aber es wird nicht gewuerfelt.
void test_kampf_auf_ein_leeres_feld_wird_nicht_gewuerfelt(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t angreifende = schuetze(2, 2, 1, 5, 0, 0);
    const uint64_t vorher = game->dice.state;

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_TRUE(hat_angegriffen(angreifende));
    TEST_ASSERT_EQUAL_INT(1, angriffe.attacked);
    TEST_ASSERT_EQUAL_INT(RAD_UNIT_NONE, angriffe.result.target);
    TEST_ASSERT_EQUAL_INT(0, angriffe.result.shots);
    TEST_ASSERT_EQUAL_INT(0, angriffe.result.number_of_weapons);
    TEST_ASSERT_EQUAL_UINT64(vorher, game->dice.state);

    abbauen();
}

/// Eine eigene Einheit wird getroffen wie jede andere.
void test_kampf_trifft_auch_eigene_einheiten(void)
{
    aufbauen();
    mitschreiben();

    RAD_Unit_t values = { .number_of_members = 1 };
    RAD_UnitId_t angreifende = RAD_UNIT_NONE;
    RAD_UnitId_t eigene = RAD_UNIT_NONE;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddUnit(game, angreifer, &values, &angreifende));
    values.members[0].health = 4;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddUnit(game, angreifer, &values, &eigene));
    TEST_ASSERT_TRUE(RAD_WorldDeployUnit(&game->world, angreifende, 2, 2, NULL));
    TEST_ASSERT_TRUE(RAD_WorldDeployUnit(&game->world, eigene, 4, 2, NULL));

    bewaffne(angreifende, 0, 5);
    RAD_UnitMember_t *member = &RAD_WorldUnitById(&game->world, angreifende)->members[0];
    member->accuracy = 1;
    member->weapons[0].shots = 1;

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(eigene, angriffe.result.target);
    TEST_ASSERT_EQUAL_INT(1, angriffe.result.wounds);
    TEST_ASSERT_EQUAL_INT(3, einheit(eigene)->members[0].health);

    abbauen();
}

/// Zum selben Seed derselbe Kampf: der Wuerfel ist der einzige Zufall.
void test_kampf_derselbe_seed_derselbe_kampf(void)
{
    RAD_AttackResult_t ergebnisse[2];
    for(int32_t lauf = 0; lauf < 2; ++lauf)
    {
        aufbauen();
        mitschreiben();
        RAD_DiceSeed(&game->dice, 42);
        const RAD_UnitId_t angreifende = schuetze(2, 2, 5, 20, 3, 2);
        ziel(4, 2, 5, 3, 5, 5);

        greife_an(angreifende, 4, 2);
        ergebnisse[lauf] = angriffe.result;
        abbauen();
    }

    TEST_ASSERT_EQUAL_INT(ergebnisse[0].hits, ergebnisse[1].hits);
    TEST_ASSERT_EQUAL_INT(ergebnisse[0].penetrations, ergebnisse[1].penetrations);
    TEST_ASSERT_EQUAL_INT(ergebnisse[0].wounds, ergebnisse[1].wounds);
    TEST_ASSERT_EQUAL_INT(ergebnisse[0].members_killed, ergebnisse[1].members_killed);
    // Bei 20 Schuessen mit 60 % Trefferchance faellt nicht alles auf eine Stufe.
    TEST_ASSERT_TRUE(ergebnisse[0].hits > 0);
    TEST_ASSERT_TRUE(ergebnisse[0].hits < 20);
}

///
/// **Deckung erschwert den Treffer nicht** (RAD_Terrain_t.cover): weder die des
/// Zielfeldes noch die des Schuetzen. Genauigkeit 1 trifft immer -- auch mit
/// Deckung 10, die frueher eine 11 verlangt haette.
///
void test_kampf_deckung_erschwert_den_treffer_nicht(void)
{
    aufbauen();
    mitschreiben();
    const RAD_UnitId_t gedeckt = schuetze(2, 4, 1, 5, 0, 0);
    ziel(4, 4, 1, 3, 11, 0);
    RAD_WorldTileAt(&game->world, 2, 4)->terrain.cover = 10;
    RAD_WorldTileAt(&game->world, 4, 4)->terrain.cover = 10;
    greife_an(gedeckt, 4, 4);
    TEST_ASSERT_EQUAL_INT(5, angriffe.result.shots);
    TEST_ASSERT_EQUAL_INT(5, angriffe.result.hits);

    abbauen();
}

///
/// Macht das Feld (x, y) sichtblockierend (RAD_Terrain_t.blocks_sight). Am Feld
/// selbst, nicht ueber die Tabelle der Welt -- der Test will einzelne Felder.
///
static void versperre(int32_t x, int32_t y)
{
    RAD_WorldTileAt(&game->world, x, y)->terrain.blocks_sight = true;
}

///
/// **Gelaende versperrt die Sicht dahinter**, nicht auf sich selbst: ein Ziel im
/// Wald ist zu sehen, eines hinter dem Wald nicht. Ein abgelehnter Angriff zaehlt
/// nicht.
///
void test_sicht_gelaende_versperrt_was_dahinter_liegt(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 5);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));

    versperre(3, 2);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 3, 2));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NO_LINE_OF_SIGHT, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NO_LINE_OF_SIGHT, RAD_GameCheckAttack(game, angreifer, figur, 6, 2));
    // Daneben vorbei ist frei -- nach (4,3) nicht: die Linie dorthin streift (3,2).
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 3, 4));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NO_LINE_OF_SIGHT, RAD_GameCheckAttack(game, angreifer, figur, 4, 3));

    greife_an(figur, 4, 2);
    TEST_ASSERT_FALSE(hat_angegriffen(figur));

    // Unter dem Schuetzen versperrt nichts.
    versperre(2, 2);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 2, 4));

    abbauen();
}

///
/// **Einheiten versperren die Sicht** wie Gelaende -- gleich wessen. Die Einheit
/// selbst ist ein Ziel.
///
void test_sicht_einheiten_versperren(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 5);
    const RAD_UnitId_t davor = RAD_WorldSpawnUnit(&game->world, RAD_UNIT_TYPE_PLAYER, 2, 3, NULL);
    TEST_ASSERT_NOT_EQUAL(RAD_UNIT_NONE, davor);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, angreifer, davor));

    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 2, 3));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NO_LINE_OF_SIGHT, RAD_GameCheckAttack(game, angreifer, figur, 2, 5));

    // Ist sie weg, ist die Sicht frei.
    RAD_WorldRemoveUnit(&game->world, davor, NULL);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 2, 5));

    abbauen();
}

///
/// **Die Linie nimmt jedes Feld, durch das sie geht, und keins daneben.** Von
/// (0,0) nach (4,1) kreuzt sie die Mittellinie bei x = 2: dort geht sie durch
/// (2,0) und (2,1), an (3,0) und (1,1) vorbei.
///
void test_sicht_die_linie_geht_von_mitte_zu_mitte(void)
{
    aufbauen();

    versperre(3, 0);
    versperre(1, 1);
    TEST_ASSERT_TRUE(RAD_GameHasLineOfSight(game, 0, 0, 4, 1));

    versperre(2, 1);
    TEST_ASSERT_FALSE(RAD_GameHasLineOfSight(game, 0, 0, 4, 1));
    TEST_ASSERT_FALSE(RAD_GameHasLineOfSight(game, 4, 1, 0, 0));

    abbauen();
}

///
/// **Durch eine Ecke** sieht man, solange nur eines der beiden Felder daneben die
/// Sicht versperrt.
///
void test_sicht_durch_die_ecke(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 4);

    versperre(3, 2);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 3, 3));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 4, 4));

    versperre(2, 3);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NO_LINE_OF_SIGHT, RAD_GameCheckAttack(game, angreifer, figur, 3, 3));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NO_LINE_OF_SIGHT, RAD_GameCheckAttack(game, angreifer, figur, 4, 4));

    abbauen();
}

///
/// Nachbarn sehen sich immer, ein Feld sich selbst auch; ausserhalb der Welt und
/// ohne Spiel sieht niemand.
///
void test_sicht_grenzfaelle(void)
{
    aufbauen();

    versperre(1, 1);
    versperre(2, 1);
    TEST_ASSERT_TRUE(RAD_GameHasLineOfSight(game, 1, 1, 2, 1));
    TEST_ASSERT_TRUE(RAD_GameHasLineOfSight(game, 1, 1, 1, 1));

    TEST_ASSERT_FALSE(RAD_GameHasLineOfSight(NULL, 0, 0, 1, 0));
    TEST_ASSERT_FALSE(RAD_GameHasLineOfSight(game, -1, 0, 1, 0));
    TEST_ASSERT_FALSE(RAD_GameHasLineOfSight(game, 0, 0, game->world.width, 0));

    abbauen();
}

///
/// **Die Sicht ist gegenseitig:** auf zufaellig verstelltem Gelaende sieht jedes
/// Feld genau die Felder, die es sehen.
///
void test_sicht_ist_gegenseitig(void)
{
    aufbauen();

    enum { GROESSE = 9 };
    uint32_t zufall = 12345u;
    for(int32_t y = 0; y < GROESSE; ++y)
    {
        for(int32_t x = 0; x < GROESSE; ++x)
        {
            zufall = zufall * 1103515245u + 12345u;
            if(((zufall >> 16) % 4u) == 0u)
            {
                versperre(x, y);
            }
        }
    }

    int32_t gesehen = 0;
    int32_t verdeckt = 0;
    for(int32_t a = 0; a < GROESSE * GROESSE; ++a)
    {
        for(int32_t b = 0; b < GROESSE * GROESSE; ++b)
        {
            const bool hin = RAD_GameHasLineOfSight(game, a % GROESSE, a / GROESSE, b % GROESSE, b / GROESSE);
            const bool zurueck = RAD_GameHasLineOfSight(game, b % GROESSE, b / GROESSE, a % GROESSE, a / GROESSE);
            TEST_ASSERT_EQUAL(hin, zurueck);
            gesehen += hin ? 1 : 0;
            verdeckt += hin ? 0 : 1;
        }
    }
    // Beides kommt vor -- sonst prueft der Test nichts.
    TEST_ASSERT_TRUE(gesehen > 0);
    TEST_ASSERT_TRUE(verdeckt > 0);

    abbauen();
}

///
/// Wer von einer Zerstoerung erfaehrt, bestimmt das Spiel (RAD_GameDestroyUnit,
/// control/victory.c): der Besitzer der zerstoerten Einheit und jeder, der ihr
/// Feld sieht -- also auch der Angreifer, denn angegriffen wird nur, was er
/// sieht. Der Abonnent ohne Empfaenger bekommt sie wie immer.
///
void test_kampf_zerstoerung_meldet_dem_besitzer(void)
{
    aufbauen();
    const RAD_UserId_t verteidiger = (RAD_UserId_t)0x0815;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddPlayer(game, verteidiger));

    mitschreiben();
    RAD_AngriffMitschrift_t vom_angreifer, vom_verteidiger;
    memset(&vom_angreifer, 0, sizeof(vom_angreifer));
    memset(&vom_verteidiger, 0, sizeof(vom_verteidiger));
    TEST_ASSERT_TRUE(RAD_EventManagerSubscribeToUnitEventsOf(events, angreifer, (RAD_EventsUnitChangedCallback_t){
        .user_argument = &vom_angreifer,
        .destroyed = notiere_zerstoerung
    }));
    TEST_ASSERT_TRUE(RAD_EventManagerSubscribeToUnitEventsOf(events, verteidiger, (RAD_EventsUnitChangedCallback_t){
        .user_argument = &vom_verteidiger,
        .destroyed = notiere_zerstoerung
    }));

    const RAD_UnitId_t angreifende = schuetze(2, 2, 1, 10, 0, 0);
    const RAD_UnitId_t getroffene = ziel(4, 2, 1, 1, 0, 0);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, angreifer, angreifende));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, verteidiger, getroffene));

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_TRUE(angriffe.result.target_destroyed);
    TEST_ASSERT_EQUAL_INT(1, angriffe.destroyed);
    TEST_ASSERT_EQUAL_INT(1, vom_verteidiger.destroyed);
    TEST_ASSERT_EQUAL_INT(1, vom_angreifer.destroyed);

    abbauen();
}

///
/// Wer von einem Angriff erfaehrt, bestimmt das Spiel (control/attack_unit.c):
/// bisher der Besitzer der angreifenden und der der getroffenen Einheit. Ein
/// Dritter, der abonniert hat, bekommt nichts -- mitspielen kann er nicht, das
/// Spiel kennt zwei Spieler, aber abonnieren kann jeder.
///
void test_kampf_angriff_meldet_beiden_besitzern(void)
{
    aufbauen();
    const RAD_UserId_t verteidiger = (RAD_UserId_t)0x0815;
    const RAD_UserId_t zuschauer = (RAD_UserId_t)0x0042;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddPlayer(game, verteidiger));

    mitschreiben();
    RAD_AngriffMitschrift_t vom_angreifer, vom_verteidiger, vom_zuschauer;
    memset(&vom_angreifer, 0, sizeof(vom_angreifer));
    memset(&vom_verteidiger, 0, sizeof(vom_verteidiger));
    memset(&vom_zuschauer, 0, sizeof(vom_zuschauer));
    RAD_EventManagerSubscribeToUnitEventsOf(events, angreifer, (RAD_EventsUnitChangedCallback_t){
        .user_argument = &vom_angreifer, .attacked = notiere_angriff
    });
    RAD_EventManagerSubscribeToUnitEventsOf(events, verteidiger, (RAD_EventsUnitChangedCallback_t){
        .user_argument = &vom_verteidiger, .attacked = notiere_angriff
    });
    RAD_EventManagerSubscribeToUnitEventsOf(events, zuschauer, (RAD_EventsUnitChangedCallback_t){
        .user_argument = &vom_zuschauer, .attacked = notiere_angriff
    });

    const RAD_UnitId_t angreifende = schuetze(2, 2, 11, 1, 0, 0);
    const RAD_UnitId_t getroffene = ziel(4, 2, 1, 3, 0, 0);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, angreifer, angreifende));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, verteidiger, getroffene));

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(1, angriffe.attacked);
    TEST_ASSERT_EQUAL_INT(angreifende, angriffe.result.attacker);
    TEST_ASSERT_EQUAL_INT(1, vom_angreifer.attacked);
    TEST_ASSERT_EQUAL_INT(angreifende, vom_angreifer.result.attacker);
    TEST_ASSERT_EQUAL_INT(1, vom_verteidiger.attacked);
    TEST_ASSERT_EQUAL_INT(getroffene, vom_verteidiger.result.target);
    TEST_ASSERT_EQUAL_INT(0, vom_zuschauer.attacked);

    // Ihre Einheit sieht nichts (Sichtweite 0): der Verteidiger erfaehrt, was
    // ankam, aber nicht von wem -- und nicht, womit.
    TEST_ASSERT_EQUAL_INT(RAD_UNIT_NONE, vom_verteidiger.result.attacker);
    TEST_ASSERT_EQUAL_INT(1, vom_verteidiger.result.shots);
    TEST_ASSERT_EQUAL_INT(0, vom_verteidiger.result.number_of_weapons);
    TEST_ASSERT_EQUAL_INT(1, vom_angreifer.result.number_of_weapons);

    // Auf ein leeres Feld: nur der Angreifer.
    RAD_WorldUnitById(&game->world, angreifende)->turn.attacked = 0;
    greife_an(angreifende, 3, 3);
    TEST_ASSERT_EQUAL_INT(2, vom_angreifer.attacked);
    TEST_ASSERT_EQUAL_INT(1, vom_verteidiger.attacked);
    TEST_ASSERT_EQUAL_INT(0, vom_zuschauer.attacked);

    abbauen();
}

///
/// Sieht der Verteidiger den Schuetzen, erfaehrt er auch, wer geschossen hat; und
/// sieht der Angreifer das Ziel, erfaehrt er von dessen Zerstoerung. Der
/// Abonnent ohne Empfaenger bekommt jedes Ereignis genau einmal.
///
void test_kampf_wer_sieht_erfaehrt_mehr(void)
{
    aufbauen();
    const RAD_UserId_t verteidiger = (RAD_UserId_t)0x0815;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddPlayer(game, verteidiger));

    mitschreiben();
    RAD_AngriffMitschrift_t vom_angreifer, vom_verteidiger;
    memset(&vom_angreifer, 0, sizeof(vom_angreifer));
    memset(&vom_verteidiger, 0, sizeof(vom_verteidiger));
    RAD_EventManagerSubscribeToUnitEventsOf(events, angreifer, (RAD_EventsUnitChangedCallback_t){
        .user_argument = &vom_angreifer, .attacked = notiere_angriff, .destroyed = notiere_zerstoerung
    });
    RAD_EventManagerSubscribeToUnitEventsOf(events, verteidiger, (RAD_EventsUnitChangedCallback_t){
        .user_argument = &vom_verteidiger, .attacked = notiere_angriff, .destroyed = notiere_zerstoerung
    });

    const RAD_UnitId_t angreifende = schuetze(2, 2, 1, 10, 0, 0);
    const RAD_UnitId_t getroffene = ziel(4, 2, 1, 1, 0, 0);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, angreifer, angreifende));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, verteidiger, getroffene));
    RAD_WorldUnitById(&game->world, angreifende)->sight_range = 2;
    RAD_WorldUnitById(&game->world, getroffene)->sight_range = 2;

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_TRUE(angriffe.result.target_destroyed);
    TEST_ASSERT_EQUAL_INT(1, angriffe.attacked);
    TEST_ASSERT_EQUAL_INT(1, angriffe.destroyed);
    TEST_ASSERT_EQUAL_INT(1, vom_verteidiger.attacked);
    TEST_ASSERT_EQUAL_INT(angreifende, vom_verteidiger.result.attacker);
    TEST_ASSERT_EQUAL_INT(1, vom_verteidiger.destroyed);
    TEST_ASSERT_EQUAL_INT(1, vom_angreifer.attacked);
    TEST_ASSERT_EQUAL_INT(1, vom_angreifer.destroyed);

    abbauen();
}

///
/// **Waffen, die Vorbereitung brauchen** (RAD_Weapon_t.requires_preparation):
/// ohne Vorbereitung der Einheit erreichen sie kein Feld -- reicht sonst keine
/// Waffe, ist der Angriff abgelehnt und zaehlt nicht.
///
void test_vorbereitung_ohne_sie_reicht_die_waffe_nicht(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 3);
    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, figur);
    unit->members[0].weapons[0].requires_preparation = true;

    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_OUT_OF_RANGE, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));
    greife_an(figur, 4, 2);
    TEST_ASSERT_FALSE(hat_angegriffen(figur));

    unit->conditions.prepared = 1;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));
    greife_an(figur, 4, 2);
    TEST_ASSERT_TRUE(hat_angegriffen(figur));

    abbauen();
}

///
/// **Ohne Vorbereitung schweigt nur die Waffe, die sie braucht** -- still, ohne
/// Eintrag im Ergebnis; die anderen feuern. Steht die Einheit einen Zug still,
/// feuert sie mit, und der Angriff nimmt ihr die Vorbereitung nicht. Ein Zug
/// nimmt sie, und die Waffe schweigt wieder.
///
void test_vorbereitung_nur_die_bereiten_waffen_feuern(void)
{
    aufbauen();
    mitschreiben();
    // Trifft nie: gezaehlt werden nur die Schuesse.
    const RAD_UnitId_t angreifende = schuetze(2, 2, 11, 2, 0, 0);
    ziel(4, 2, 1, 100, 11, 11);

    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, angreifende);
    unit->owner = angreifer;
    unit->members[0].number_of_weapons = 2;
    unit->members[0].weapons[1] = unit->members[0].weapons[0];
    unit->members[0].weapons[1].shots = 7;
    unit->members[0].weapons[1].requires_preparation = true;

    // Nicht vorbereitet: nur die erste Waffe.
    greife_an(angreifende, 4, 2);
    TEST_ASSERT_EQUAL_INT(1, angriffe.attacked);
    TEST_ASSERT_EQUAL_INT(2, angriffe.result.shots);
    TEST_ASSERT_EQUAL_INT(1, angriffe.result.number_of_weapons);
    TEST_ASSERT_EQUAL_INT(0, angriffe.result.weapons[0].weapon);

    // Den Zug stillgestanden -- angegriffen zu haben, zaehlt nicht dagegen.
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameEndTurn(game, angreifer));
    TEST_ASSERT_TRUE(einheit(angreifende)->conditions.prepared);

    greife_an(angreifende, 4, 2);
    TEST_ASSERT_EQUAL_INT(2, angriffe.attacked);
    TEST_ASSERT_EQUAL_INT(9, angriffe.result.shots);
    TEST_ASSERT_EQUAL_INT(2, angriffe.result.number_of_weapons);
    TEST_ASSERT_TRUE(einheit(angreifende)->conditions.prepared);

    // Nach einem Schritt schweigt sie wieder.
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameEndTurn(game, angreifer));
    const RAD_Path_t weg = {
        .steps_to = { { .x = 2, .y = 2 }, { .x = 2, .y = 3 } },
        .number_of_steps = 2
    };
    RAD_Command_t move = {0};
    TEST_ASSERT_TRUE(RAD_GameMoveUnit(game, angreifende, &weg, &move));
    RAD_GameExecuteCommand(game, &move);
    TEST_ASSERT_FALSE(einheit(angreifende)->conditions.prepared);

    greife_an(angreifende, 4, 2);
    TEST_ASSERT_EQUAL_INT(3, angriffe.attacked);
    TEST_ASSERT_EQUAL_INT(2, angriffe.result.shots);

    abbauen();
}

///
/// Macht die Waffe "w" des ersten Mitglieds von "figur" indirekt
/// (RAD_Weapon_t.indirect_fire) und gibt die Einheit dem Angreifer -- ein
/// Beobachter muss demselben Besitzer gehoeren.
///
static void indirekt(RAD_UnitId_t figur, int32_t w)
{
    RAD_WorldUnitById(&game->world, figur)->members[0].weapons[w].indirect_fire = true;
    if(RAD_WorldUnitById(&game->world, figur)->owner != angreifer)
    {
        TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, angreifer, figur));
    }
}

/// Ein Beobachter auf (x, y): eine Einheit von "besitzer" ohne Waffe, die "sight_range" Felder weit sieht.
static RAD_UnitId_t beobachter_von(RAD_UserId_t besitzer, int16_t x, int16_t y, uint8_t sight_range)
{
    const RAD_UnitId_t figur = RAD_WorldSpawnUnit(&game->world, RAD_UNIT_TYPE_PLAYER, x, y, NULL);
    TEST_ASSERT_NOT_EQUAL(RAD_UNIT_NONE, figur);
    if(besitzer != RAD_USER_NONE)
    {
        TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, besitzer, figur));
    }
    RAD_WorldUnitById(&game->world, figur)->sight_range = sight_range;
    return figur;
}

static RAD_UnitId_t beobachter(int16_t x, int16_t y, uint8_t sight_range)
{
    return beobachter_von(angreifer, x, y, sight_range);
}

///
/// **Ohne Beobachter kein indirekter Angriff:** hinter dem Wald reicht die
/// indirekte Waffe, aber niemand sieht das Feld -- abgelehnt, und er zaehlt
/// nicht. Sieht die Einheit das Ziel selbst, braucht sie keinen Beobachter.
///
void test_indirekt_ohne_beobachter_kein_ziel(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 5);
    indirekt(figur, 0);
    versperre(3, 2);

    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_NOT_VISIBLE, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));
    greife_an(figur, 4, 2);
    TEST_ASSERT_FALSE(hat_angegriffen(figur));

    // Mit eigener Sichtlinie wie jede Waffe, aber nur so weit, wie der
    // Besitzer sieht: vier Felder weit sieht die Einheit mit drei nicht.
    RAD_WorldUnitById(&game->world, figur)->sight_range = 3;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 2, 5));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_NOT_VISIBLE, RAD_GameCheckAttack(game, angreifer, figur, 2, 6));

    // Eine direkte Waffe bleibt ohne Sicht, was sie war.
    RAD_WorldUnitById(&game->world, figur)->members[0].weapons[0].indirect_fire = false;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NO_LINE_OF_SIGHT, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));

    abbauen();
}

///
/// **Mit Beobachter ueber Gelaende und Einheiten hinweg:** sieht eine andere
/// Einheit des Angreifers das Feld, halten weder der Wald noch eine Einheit
/// dazwischen die indirekte Waffe auf.
///
void test_indirekt_mit_beobachter_ueber_wald_und_einheiten(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 5);
    indirekt(figur, 0);
    versperre(3, 2);
    const RAD_UnitId_t davor = RAD_WorldSpawnUnit(&game->world, RAD_UNIT_TYPE_PLAYER, 2, 3, NULL);
    TEST_ASSERT_NOT_EQUAL(RAD_UNIT_NONE, davor);
    beobachter(4, 5, 3);

    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 2, 5));

    greife_an(figur, 4, 2);
    TEST_ASSERT_TRUE(hat_angegriffen(figur));

    abbauen();
}

///
/// **Beobachter ist nur, wer das Feld sieht und dem Angreifer gehoert:** eine
/// Einheit eines anderen, eine ohne Besitzer, eine, der das Feld zu weit weg
/// ist, und eine, deren eigene Sicht versperrt ist, zaehlen nicht.
///
void test_indirekt_der_beobachter_muss_sehen_und_dazugehoeren(void)
{
    aufbauen();
    const RAD_UserId_t verteidiger = (RAD_UserId_t)0x0815;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddPlayer(game, verteidiger));

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 5);
    indirekt(figur, 0);
    versperre(3, 2);

    beobachter_von(verteidiger, 6, 2, 3);
    beobachter_von(RAD_USER_NONE, 5, 1, 3);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_NOT_VISIBLE, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));

    // Zu weit: vier Felder, er sieht drei.
    beobachter(4, 6, 3);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_NOT_VISIBLE, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));

    // Nah genug, aber hinter dem Wald auf (4,1).
    versperre(4, 1);
    beobachter(4, 0, 3);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_NOT_VISIBLE, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));

    // Ein eigener mit freier Sicht.
    beobachter(5, 3, 3);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));

    abbauen();
}

///
/// **Reichweite und Vorbereitung gelten weiter:** ein Beobachter macht keine
/// Waffe weiter, und eine indirekte, die Vorbereitung braucht, schweigt ohne sie.
///
void test_indirekt_reichweite_und_vorbereitung_gelten_weiter(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 3);
    indirekt(figur, 0);
    versperre(3, 2);
    beobachter(6, 3, 3);

    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_OUT_OF_RANGE, RAD_GameCheckAttack(game, angreifer, figur, 6, 2));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));

    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, figur);
    unit->members[0].weapons[0].requires_preparation = true;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_OUT_OF_RANGE, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));
    unit->conditions.prepared = 1;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));

    abbauen();
}

///
/// **Ohne eigene Sicht feuern nur die indirekten Waffen** -- die direkte
/// schweigt still, ohne Eintrag im Ergebnis. Sieht die Einheit das Ziel, feuern
/// beide.
///
void test_indirekt_ohne_sicht_feuern_nur_die_indirekten(void)
{
    aufbauen();
    mitschreiben();
    // Trifft nie: gezaehlt werden nur die Schuesse.
    const RAD_UnitId_t angreifende = schuetze(2, 2, 11, 2, 0, 0);
    ziel(4, 2, 1, 100, 11, 11);

    RAD_Unit_t *unit = RAD_WorldUnitById(&game->world, angreifende);
    unit->members[0].number_of_weapons = 2;
    unit->members[0].weapons[1] = unit->members[0].weapons[0];
    unit->members[0].weapons[1].shots = 7;
    indirekt(angreifende, 1);
    versperre(3, 2);
    beobachter(5, 3, 3);

    greife_an(angreifende, 4, 2);
    TEST_ASSERT_EQUAL_INT(1, angriffe.attacked);
    TEST_ASSERT_EQUAL_INT(7, angriffe.result.shots);
    TEST_ASSERT_EQUAL_INT(1, angriffe.result.number_of_weapons);
    TEST_ASSERT_EQUAL_INT(1, angriffe.result.weapons[0].weapon);

    // Freie Sicht im naechsten Zug: beide.
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameEndTurn(game, angreifer));
    RAD_WorldTileAt(&game->world, 3, 2)->terrain.blocks_sight = false;
    greife_an(angreifende, 4, 2);
    TEST_ASSERT_EQUAL_INT(2, angriffe.attacked);
    TEST_ASSERT_EQUAL_INT(9, angriffe.result.shots);
    TEST_ASSERT_EQUAL_INT(2, angriffe.result.number_of_weapons);

    abbauen();
}

///
/// **Der Getroffene erfaehrt nicht, woher es kam:** er sieht sein Feld, aber
/// nicht den Schuetzen hinter dem Wald -- er bekommt den Angriff ohne
/// Angreifer. Der Angreifer bekommt ihn ganz.
///
void test_indirekt_der_getroffene_erfaehrt_nicht_woher(void)
{
    aufbauen();
    const RAD_UserId_t verteidiger = (RAD_UserId_t)0x0815;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddPlayer(game, verteidiger));

    mitschreiben();
    RAD_AngriffMitschrift_t vom_angreifer, vom_verteidiger;
    memset(&vom_angreifer, 0, sizeof(vom_angreifer));
    memset(&vom_verteidiger, 0, sizeof(vom_verteidiger));
    RAD_EventManagerSubscribeToUnitEventsOf(events, angreifer, (RAD_EventsUnitChangedCallback_t){
        .user_argument = &vom_angreifer, .attacked = notiere_angriff, .destroyed = notiere_zerstoerung
    });
    RAD_EventManagerSubscribeToUnitEventsOf(events, verteidiger, (RAD_EventsUnitChangedCallback_t){
        .user_argument = &vom_verteidiger, .attacked = notiere_angriff, .destroyed = notiere_zerstoerung
    });

    const RAD_UnitId_t angreifende = schuetze(2, 2, 11, 1, 0, 0);
    indirekt(angreifende, 0);
    const RAD_UnitId_t getroffene = ziel(4, 2, 1, 100, 11, 11);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameBindUnit(game, verteidiger, getroffene));
    RAD_WorldUnitById(&game->world, getroffene)->sight_range = 5;
    versperre(3, 2);
    beobachter(5, 3, 3);

    greife_an(angreifende, 4, 2);

    TEST_ASSERT_EQUAL_INT(1, vom_angreifer.attacked);
    TEST_ASSERT_EQUAL_INT(angreifende, vom_angreifer.result.attacker);
    TEST_ASSERT_EQUAL_INT(getroffene, vom_angreifer.result.target);
    TEST_ASSERT_EQUAL_INT(1, vom_verteidiger.attacked);
    TEST_ASSERT_EQUAL_INT(RAD_UNIT_NONE, vom_verteidiger.result.attacker);
    TEST_ASSERT_EQUAL_INT(getroffene, vom_verteidiger.result.target);

    abbauen();
}

///
/// **Angegriffen wird nur, was der Besitzer sieht** -- auch mit einer direkten
/// Waffe und freier Sichtlinie: weiter, als die Einheit sieht, nur, wenn eine
/// andere eigene Einheit das Feld sieht. Ein abgelehnter Angriff zaehlt nicht.
///
void test_sicht_nur_was_der_besitzer_sieht(void)
{
    aufbauen();

    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 5);
    RAD_WorldUnitById(&game->world, figur)->sight_range = 2;

    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 2, 4));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_NOT_VISIBLE, RAD_GameCheckAttack(game, angreifer, figur, 2, 5));
    greife_an(figur, 2, 5);
    TEST_ASSERT_FALSE(hat_angegriffen(figur));

    // Eine Einheit eines anderen hilft nicht, eine eigene schon.
    const RAD_UserId_t verteidiger = (RAD_UserId_t)0x0815;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddPlayer(game, verteidiger));
    beobachter_von(verteidiger, 4, 5, 3);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_TARGET_NOT_VISIBLE, RAD_GameCheckAttack(game, angreifer, figur, 2, 5));
    beobachter(3, 6, 3);
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameCheckAttack(game, angreifer, figur, 2, 5));
    greife_an(figur, 2, 5);
    TEST_ASSERT_TRUE(hat_angegriffen(figur));

    abbauen();
}

///
/// **Ohne Besitzer kein Angriff:** eine herrenlose Einheit gehoert keinem
/// Absender, also darf ihr auch keiner befehlen -- gleich, wie weit sie sieht.
/// Abgelehnt wird schon beim Besitz, bevor die Sicht gefragt wird.
///
void test_sicht_ohne_besitzer_kein_angriff(void)
{
    aufbauen();

    const RAD_UnitId_t figur = RAD_WorldSpawnUnit(&game->world, RAD_UNIT_TYPE_PLAYER, 2, 2, NULL);
    TEST_ASSERT_NOT_EQUAL(RAD_UNIT_NONE, figur);
    bewaffne(figur, 0, 5);
    RAD_WorldUnitById(&game->world, figur)->sight_range = RAD_TEST_SICHTWEITE;

    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NOT_OWNED, RAD_GameCheckAttack(game, angreifer, figur, 2, 4));
    greife_an(figur, 2, 4);
    TEST_ASSERT_FALSE(hat_angegriffen(figur));

    abbauen();
}

///
/// **Das Spiel prueft Besitz und Zug selbst** -- auch an der Vorpruefung des
/// Servers vorbei (control/commands.h). Mit einer fremden Einheit greift keiner
/// an, und auch der Besitzer nicht, solange ein anderer dran ist.
///
void test_attack_nur_mit_eigener_einheit_im_eigenen_zug(void)
{
    aufbauen();
    const RAD_UserId_t verteidiger = (RAD_UserId_t)0x0815;
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameAddPlayer(game, verteidiger));
    const RAD_UnitId_t figur = bewaffnete_figur(2, 2, 3);

    // Erst wer dran ist, dann wessen Einheit: der Verteidiger ist noch nicht dran.
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NOT_YOUR_TURN, RAD_GameCheckAttack(game, verteidiger, figur, 4, 2));

    // Jetzt ist der Verteidiger dran: der Besitzer greift nicht ausser der Reihe an.
    TEST_ASSERT_EQUAL_INT(RAD_GAME_OK, RAD_GameEndTurn(game, angreifer));
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NOT_YOUR_TURN, RAD_GameCheckAttack(game, angreifer, figur, 4, 2));
    greife_an(figur, 4, 2);
    TEST_ASSERT_FALSE(hat_angegriffen(figur));

    // Und der, der dran ist, nicht mit der fremden Einheit.
    TEST_ASSERT_EQUAL_INT(RAD_GAME_ERROR_NOT_OWNED, RAD_GameCheckAttack(game, verteidiger, figur, 4, 2));
    RAD_Command_t command = {0};
    TEST_ASSERT_TRUE(RAD_GameAttack(game, figur, 4, 2, &command));
    command.header.user = verteidiger;
    RAD_GameExecuteCommand(game, &command);
    TEST_ASSERT_FALSE(hat_angegriffen(figur));

    abbauen();
}
