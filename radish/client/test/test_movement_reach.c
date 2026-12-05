#include <unity.h>
#include <radish/control/movement_reach.h>

static RAD_ClientWorld_t world;
static RAD_ControlMovementReach_t reach;

static void RAD_TestReachSetTile(int32_t x, int32_t y, RAD_ClientTerrain_t terrain)
{
    RAD_ClientWorldApplyTile(&world, (RAD_ClientPosition_t){ .x = x, .y = y }, RAD_CLIENT_TILE_TYPE_GROUND,
                             RAD_CLIENT_UNIT_ID_NONE, false, terrain);
}

static RAD_ClientTerrain_t RAD_TestReachCosting(int32_t cost)
{
    return (RAD_ClientTerrain_t){ .movement_modifier = 1 - cost };
}

static void RAD_TestReachOpenWorld(void)
{
    RAD_ClientWorldInit(&world);
    for(int32_t y = 0; y < RAD_ISO_MAP_SIZE; y++)
    {
        for(int32_t x = 0; x < RAD_ISO_MAP_SIZE; x++)
        {
            RAD_TestReachSetTile(x, y, RAD_TestReachCosting(1));
        }
    }
}

static RAD_NetPath_t RAD_TestReachPathAlongRow(int32_t y, int32_t from_x, int32_t to_x)
{
    RAD_NetPath_t path = { .number_of_steps = 0 };
    for(int32_t x = from_x; x <= to_x; x++)
    {
        path.steps_to[path.number_of_steps++] = (RAD_NetPosition_t){ .x = (int16_t)x, .y = (int16_t)y };
    }
    return path;
}

void test_reach_zaehlt_schritte_und_kosten_zusammen(void)
{
    RAD_TestReachOpenWorld();
    RAD_TestReachSetTile(13, 1, RAD_TestReachCosting(4));
    RAD_TestReachSetTile(12, 1, RAD_TestReachCosting(2));

    // 14 Felder im Weg: zwei Schritte bleiben.
    const RAD_NetPath_t path = RAD_TestReachPathAlongRow(0, 0, 13);
    RAD_ControlMovementReach(&world, &path, 5, &reach);

    TEST_ASSERT_TRUE_MESSAGE(RAD_ControlMovementReachContains(&reach, 14, 1), "zwei Schritte, Kosten 2");
    TEST_ASSERT_TRUE_MESSAGE(RAD_ControlMovementReachContains(&reach, 13, 1), "teures Feld im Budget");
    TEST_ASSERT_TRUE_MESSAGE(RAD_ControlMovementReachContains(&reach, 13, 2), "kurzer teurer Weg statt langem billigen");
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMovementReachContains(&reach, 14, 2), "drei Schritte");
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMovementReachContains(&reach, 12, 1), "ueber dem Budget");
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMovementReachContains(&reach, 13, 0), "Ende des Weges");
}

void test_reach_meidet_besetzte_unbegehbare_unbekannte_und_eigene_felder(void)
{
    RAD_TestReachOpenWorld();
    RAD_TestReachSetTile(7, 5, (RAD_ClientTerrain_t){ .impassable = true });
    RAD_ClientWorldRemoveTile(&world, 5, 3);

    RAD_ClientUnit_t unit;
    RAD_ClientUnitInit(&unit, 0, 1, "Fremde");
    TEST_ASSERT_TRUE(RAD_ClientWorldShowUnit(&world, &unit, (RAD_ClientPosition_t){ .x = 5, .y = 7 }));

    const RAD_NetPath_t path = RAD_TestReachPathAlongRow(5, 3, 5);
    RAD_ControlMovementReach(&world, &path, 10, &reach);

    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMovementReachContains(&reach, 7, 5), "unbegehbar");
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMovementReachContains(&reach, 5, 7), "besetzt");
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMovementReachContains(&reach, 5, 3), "unbekannt");
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMovementReachContains(&reach, 4, 5), "schon im Weg");
    TEST_ASSERT_TRUE_MESSAGE(RAD_ControlMovementReachContains(&reach, 6, 5), "freier Nachbar");
    TEST_ASSERT_TRUE_MESSAGE(RAD_ControlMovementReachContains(&reach, 8, 5), "Umweg um das unbegehbare Feld");
    TEST_ASSERT_TRUE_MESSAGE(RAD_ControlMovementReachContains(&reach, 5, 8), "Umweg um die Einheit");
}

void test_reach_schritt_an_den_weg_nennt_den_grund(void)
{
    RAD_TestReachOpenWorld();
    RAD_TestReachSetTile(6, 5, (RAD_ClientTerrain_t){ .impassable = true });

    RAD_ClientUnit_t unit;
    RAD_ClientUnitInit(&unit, 0, 1, "Fremde");
    TEST_ASSERT_TRUE(RAD_ClientWorldShowUnit(&world, &unit, (RAD_ClientPosition_t){ .x = 5, .y = 4 }));

    const RAD_NetPath_t path = RAD_TestReachPathAlongRow(5, 3, 5);
    TEST_ASSERT_NULL(RAD_ControlMovementStepRejection(&path, 1, RAD_ClientWorldTileAt(&world, 5, 6)));
    TEST_ASSERT_EQUAL_STRING("Reichweite reicht nicht", RAD_ControlMovementStepRejection(&path, 0, RAD_ClientWorldTileAt(&world, 5, 6)));
    TEST_ASSERT_EQUAL_STRING("schon im Weg", RAD_ControlMovementStepRejection(&path, 1, RAD_ClientWorldTileAt(&world, 4, 5)));
    TEST_ASSERT_EQUAL_STRING("kein Nachbar des letzten Feldes", RAD_ControlMovementStepRejection(&path, 9, RAD_ClientWorldTileAt(&world, 5, 7)));
    TEST_ASSERT_EQUAL_STRING("besetzt", RAD_ControlMovementStepRejection(&path, 1, RAD_ClientWorldTileAt(&world, 5, 4)));
    TEST_ASSERT_EQUAL_STRING("unbegehbar", RAD_ControlMovementStepRejection(&path, 1, RAD_ClientWorldTileAt(&world, 6, 5)));

    const RAD_NetPath_t full_path = RAD_TestReachPathAlongRow(0, 0, RAD_NET_PATH_MAX_STEPS - 1);
    TEST_ASSERT_EQUAL_STRING("Weg ist voll", RAD_ControlMovementStepRejection(&full_path, 9, RAD_ClientWorldTileAt(&world, 15, 1)));
}
