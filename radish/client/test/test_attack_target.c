#include <unity.h>
#include <radish/control/attack_target.h>

#define RAD_TEST_OWN ((RAD_ClientPlayerId_t)1)
#define RAD_TEST_ENEMY ((RAD_ClientPlayerId_t)2)

static RAD_ClientWorld_t world;

///
/// Ein Gewehr fuer 1 bis 4 Felder und ein Moerser, der indirekt 5 bis 8 Felder
/// weit feuert.
///
static const RAD_ControlAttackRanges_t RAD_TEST_RANGES = {
    .ranges = {
        { .min_range = 1, .max_range = 4, .indirect = false },
        { .min_range = 5, .max_range = 8, .indirect = true }
    },
    .count = 2
};

static void RAD_TestAttackSetTile(int32_t x, int32_t y, RAD_ClientTerrain_t terrain)
{
    RAD_ClientWorldApplyTile(&world, (RAD_ClientPosition_t){ .x = x, .y = y }, RAD_CLIENT_TILE_TYPE_GROUND,
                             RAD_CLIENT_UNIT_ID_NONE, false, terrain);
}

static void RAD_TestAttackOpenWorld(void)
{
    RAD_ClientWorldInit(&world);
    RAD_ClientWorldSetSize(&world, RAD_ISO_MAP_SIZE, RAD_ISO_MAP_SIZE);
    for(int32_t y = 0; y < RAD_ISO_MAP_SIZE; y++)
    {
        for(int32_t x = 0; x < RAD_ISO_MAP_SIZE; x++)
        {
            RAD_TestAttackSetTile(x, y, (RAD_ClientTerrain_t){ 0 });
        }
    }
}

static void RAD_TestAttackPlaceUnit(RAD_ClientUnitId_t id, RAD_ClientPlayerId_t owner, int16_t sight_range, int32_t x, int32_t y)
{
    RAD_ClientUnit_t unit;
    RAD_ClientUnitInit(&unit, id, owner, "Einheit");
    unit.sight_range = sight_range;
    TEST_ASSERT_TRUE(RAD_ClientWorldShowUnit(&world, &unit, (RAD_ClientPosition_t){ .x = x, .y = y }));
}

static const char* RAD_TestAttackFromTwoTwo(int32_t x, int32_t y)
{
    return RAD_ControlAttackRejection(&world, RAD_TEST_OWN, &RAD_TEST_RANGES,
                                      (RAD_ClientPosition_t){ .x = 2, .y = 2 }, (RAD_ClientPosition_t){ .x = x, .y = y });
}

void test_attack_waffe_mit_vorbereitung_zaehlt_erst_vorbereitet(void)
{
    RAD_ClientUnit_t unit;
    RAD_ClientUnitInit(&unit, 0, RAD_TEST_OWN, "Moerser");
    RAD_ClientMember_t member = { .number_of_weapons = 2 };
    member.weapons[0] = (RAD_ClientWeapon_t){ .min_range = 0, .max_range = 3 };
    member.weapons[1] = (RAD_ClientWeapon_t){ .min_range = 2, .max_range = 8, .requires_preparation = true, .indirect_fire = true };
    TEST_ASSERT_TRUE(RAD_ClientUnitAddMember(&unit, &member));

    RAD_ControlAttackRanges_t ranges;
    RAD_ControlReadAttackRanges(&unit, &ranges);
    TEST_ASSERT_EQUAL_INT32(1, ranges.count);
    TEST_ASSERT_EQUAL_INT32(3, RAD_ControlAttackMaxRange(&ranges));

    unit.prepared = true;
    RAD_ControlReadAttackRanges(&unit, &ranges);
    TEST_ASSERT_EQUAL_INT32(2, ranges.count);
    TEST_ASSERT_TRUE(ranges.ranges[1].indirect);
    TEST_ASSERT_EQUAL_INT32(8, RAD_ControlAttackMaxRange(&ranges));

    RAD_ControlReadAttackRanges(NULL, &ranges);
    TEST_ASSERT_EQUAL_INT32(0, RAD_ControlAttackMaxRange(&ranges));
}

void test_attack_ziel_nennt_den_grund(void)
{
    RAD_TestAttackOpenWorld();
    RAD_TestAttackSetTile(2, 3, (RAD_ClientTerrain_t){ .blocks_sight = true });
    RAD_ClientWorldRemoveTile(&world, 0, 2);
    RAD_TestAttackPlaceUnit(0, RAD_TEST_OWN, 1, 2, 2);
    RAD_TestAttackPlaceUnit(1, RAD_TEST_OWN, 0, 3, 2);
    RAD_TestAttackPlaceUnit(2, RAD_TEST_OWN, 3, 4, 8);
    RAD_TestAttackPlaceUnit(3, RAD_TEST_ENEMY, 0, 1, 2);

    TEST_ASSERT_EQUAL_STRING("Feld der Einheit", RAD_TestAttackFromTwoTwo(2, 2));
    TEST_ASSERT_EQUAL_STRING("Feld unbekannt", RAD_TestAttackFromTwoTwo(0, 2));
    TEST_ASSERT_EQUAL_STRING("eigene Einheit", RAD_TestAttackFromTwoTwo(3, 2));
    TEST_ASSERT_EQUAL_STRING("keine Waffe reicht so weit", RAD_TestAttackFromTwoTwo(11, 2));
    TEST_ASSERT_EQUAL_STRING("nicht in Sicht", RAD_TestAttackFromTwoTwo(2, 4));
    TEST_ASSERT_EQUAL_STRING("im Nebel", RAD_TestAttackFromTwoTwo(2, 0));
    TEST_ASSERT_NULL_MESSAGE(RAD_TestAttackFromTwoTwo(1, 2), "fremde Einheit in Sicht");
    TEST_ASSERT_NULL_MESSAGE(RAD_TestAttackFromTwoTwo(2, 8), "indirekt auf ein leeres Feld, das eine andere Einheit sieht");
}

void test_attack_angreifen_darf_nur_eigene_einheit_am_eigenen_zug(void)
{
    RAD_ClientWorldInit(&world);
    RAD_ClientWorldSetCurrentPlayer(&world, RAD_TEST_OWN);
    RAD_ClientUnit_t unit;
    RAD_ClientUnitInit(&unit, 0, RAD_TEST_OWN, "Panzer");

    TEST_ASSERT_TRUE(RAD_ControlMayAttack(&world, RAD_TEST_OWN, &unit));
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMayAttack(&world, RAD_TEST_ENEMY, &unit), "fremde Einheit");
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMayAttack(&world, RAD_TEST_OWN, NULL), "keine Einheit");

    unit.moved = true;
    TEST_ASSERT_TRUE_MESSAGE(RAD_ControlMayAttack(&world, RAD_TEST_OWN, &unit), "nach dem Ziehen noch");
    unit.attacked = true;
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMayAttack(&world, RAD_TEST_OWN, &unit), "schon angegriffen");
    unit.attacked = false;
    unit.deployed = true;
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMayAttack(&world, RAD_TEST_OWN, &unit), "eben aufgestellt");
    unit.deployed = false;

    RAD_ClientWorldSetCurrentPlayer(&world, RAD_TEST_ENEMY);
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMayAttack(&world, RAD_TEST_OWN, &unit), "Gegner am Zug");
}

void test_attack_einheit_als_ziel_braucht_eine_einheit(void)
{
    RAD_TestAttackOpenWorld();
    RAD_TestAttackPlaceUnit(0, RAD_TEST_OWN, 3, 2, 2);
    RAD_TestAttackPlaceUnit(1, RAD_TEST_ENEMY, 0, 3, 2);
    RAD_TestAttackPlaceUnit(2, RAD_TEST_ENEMY, 0, 12, 2);

    const RAD_ClientPosition_t from = { .x = 2, .y = 2 };
    TEST_ASSERT_NULL(RAD_ControlUnitAttackRejection(&world, RAD_TEST_OWN, &RAD_TEST_RANGES, from,
                                                    (RAD_ClientPosition_t){ .x = 3, .y = 2 }));
    TEST_ASSERT_EQUAL_STRING("keine Einheit", RAD_ControlUnitAttackRejection(&world, RAD_TEST_OWN, &RAD_TEST_RANGES, from,
                                                                             (RAD_ClientPosition_t){ .x = 2, .y = 3 }));
    TEST_ASSERT_EQUAL_STRING("keine Waffe reicht so weit", RAD_ControlUnitAttackRejection(&world, RAD_TEST_OWN, &RAD_TEST_RANGES, from,
                                                                                          (RAD_ClientPosition_t){ .x = 12, .y = 2 }));
}
