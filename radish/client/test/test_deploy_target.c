#include <unity.h>
#include <radish/control/deploy_target.h>

#define RAD_TEST_OWN ((RAD_ClientPlayerId_t)1)

static RAD_ClientWorld_t world;

static void RAD_TestDeploySetTile(int32_t x, int32_t y, RAD_ClientTileType_t type, RAD_ClientTerrain_t terrain)
{
    RAD_ClientWorldApplyTile(&world, (RAD_ClientPosition_t){ .x = x, .y = y }, type, RAD_CLIENT_UNIT_ID_NONE, false, terrain);
}

void test_deploy_ziel_nennt_den_grund(void)
{
    RAD_ClientWorldInit(&world);
    for(int32_t y = 0; y < 6; y++)
    {
        for(int32_t x = 0; x < 6; x++)
        {
            RAD_TestDeploySetTile(x, y, RAD_CLIENT_TILE_TYPE_GROUND, (RAD_ClientTerrain_t){ 0 });
        }
    }
    TEST_ASSERT_TRUE(RAD_ClientWorldSetDeployZone(&world, &(RAD_ClientDeployZone_t){
        .owner = RAD_TEST_OWN, .min_x = 0, .min_y = 0, .max_x = 3, .max_y = 3 }));
    RAD_ClientWorldRemoveTile(&world, 1, 1);
    RAD_TestDeploySetTile(2, 1, RAD_CLIENT_TILE_TYPE_VOID, (RAD_ClientTerrain_t){ 0 });
    RAD_TestDeploySetTile(3, 1, RAD_CLIENT_TILE_TYPE_GROUND, (RAD_ClientTerrain_t){ .impassable = true });

    RAD_ClientUnit_t unit;
    RAD_ClientUnitInit(&unit, 0, RAD_TEST_OWN, "Eigene");
    TEST_ASSERT_TRUE(RAD_ClientWorldShowUnit(&world, &unit, (RAD_ClientPosition_t){ .x = 0, .y = 1 }));

    TEST_ASSERT_NULL(RAD_ControlDeployRejection(&world, RAD_TEST_OWN, 0, 0));
    TEST_ASSERT_EQUAL_STRING("ausserhalb der Aufstellzone", RAD_ControlDeployRejection(&world, RAD_TEST_OWN, 5, 5));
    TEST_ASSERT_EQUAL_STRING("ausserhalb der Aufstellzone", RAD_ControlDeployRejection(&world, RAD_CLIENT_PLAYER_NONE, 0, 0));
    TEST_ASSERT_EQUAL_STRING("ausserhalb der Aufstellzone", RAD_ControlDeployRejection(NULL, RAD_TEST_OWN, 0, 0));
    TEST_ASSERT_EQUAL_STRING("Feld unbekannt", RAD_ControlDeployRejection(&world, RAD_TEST_OWN, 1, 1));
    TEST_ASSERT_EQUAL_STRING("kein Gelaende", RAD_ControlDeployRejection(&world, RAD_TEST_OWN, 2, 1));
    TEST_ASSERT_EQUAL_STRING("unbegehbar", RAD_ControlDeployRejection(&world, RAD_TEST_OWN, 3, 1));
    TEST_ASSERT_EQUAL_STRING("besetzt", RAD_ControlDeployRejection(&world, RAD_TEST_OWN, 0, 1));
}

void test_deploy_nur_am_eigenen_zug_mit_reserve(void)
{
    RAD_ClientWorldInit(&world);
    RAD_ClientWorldSetCurrentPlayer(&world, RAD_TEST_OWN);
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMayDeploy(&world, RAD_TEST_OWN), "ohne Reserve");

    RAD_ClientUnit_t unit;
    RAD_ClientUnitInit(&unit, 0, RAD_TEST_OWN, "Reserve");
    TEST_ASSERT_TRUE(RAD_ClientWorldAddReserveUnit(&world, &unit));
    TEST_ASSERT_TRUE(RAD_ControlMayDeploy(&world, RAD_TEST_OWN));
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMayDeploy(&world, RAD_CLIENT_PLAYER_NONE), "ohne Spieler");

    RAD_ClientWorldSetCurrentPlayer(&world, (RAD_ClientPlayerId_t)2);
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMayDeploy(&world, RAD_TEST_OWN), "Gegner am Zug");

    RAD_ClientWorldSetCurrentPlayer(&world, RAD_TEST_OWN);
    RAD_ClientWorldSetResult(&world, &(RAD_ClientGameResult_t){ .finished = true });
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlMayDeploy(&world, RAD_TEST_OWN), "Spiel vorbei");
}

void test_deploy_mitte_der_aufstellzone(void)
{
    RAD_ClientWorldInit(&world);
    float grid_x = -1.0f, grid_y = -1.0f;
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlDeployZoneCenter(&world, RAD_TEST_OWN, &grid_x, &grid_y), "ohne Zone");
    TEST_ASSERT_EQUAL_FLOAT(-1.0f, grid_x);

    TEST_ASSERT_TRUE(RAD_ClientWorldSetDeployZone(&world, &(RAD_ClientDeployZone_t){
        .owner = RAD_TEST_OWN, .min_x = 9, .min_y = 0, .max_x = 11, .max_y = 9 }));
    TEST_ASSERT_TRUE(RAD_ControlDeployZoneCenter(&world, RAD_TEST_OWN, &grid_x, &grid_y));
    TEST_ASSERT_EQUAL_FLOAT(10.5f, grid_x);
    TEST_ASSERT_EQUAL_FLOAT(5.0f, grid_y);
}
