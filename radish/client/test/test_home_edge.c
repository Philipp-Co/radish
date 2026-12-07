#include <unity.h>
#include <radish/control/home_edge.h>

static RAD_ClientWorld_t world;

void test_home_edge_folgt_der_aufstellzone(void)
{
    RAD_ClientWorldInit(&world);
    RAD_ClientWorldSetSize(&world, 12, 10);
    TEST_ASSERT_TRUE(RAD_ClientWorldSetDeployZone(&world, &(RAD_ClientDeployZone_t){
        .owner = 1, .min_x = 0, .min_y = 0, .max_x = 2, .max_y = 9 }));
    TEST_ASSERT_TRUE(RAD_ClientWorldSetDeployZone(&world, &(RAD_ClientDeployZone_t){
        .owner = 2, .min_x = 9, .min_y = 0, .max_x = 11, .max_y = 9 }));

    int32_t grid_x = -1;
    TEST_ASSERT_TRUE(RAD_ControlHomeEdge(&world, 1, &grid_x));
    TEST_ASSERT_EQUAL_INT32_MESSAGE(0, grid_x, "Westrand");
    TEST_ASSERT_TRUE(RAD_ControlHomeEdge(&world, 2, &grid_x));
    TEST_ASSERT_EQUAL_INT32_MESSAGE(12, grid_x, "Ostrand");

    grid_x = -1;
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlHomeEdge(&world, 3, &grid_x), "ohne Zone");
    TEST_ASSERT_TRUE(RAD_ClientWorldSetDeployZone(&world, &(RAD_ClientDeployZone_t){
        .owner = 2, .min_x = 4, .min_y = 0, .max_x = 6, .max_y = 9 }));
    TEST_ASSERT_FALSE_MESSAGE(RAD_ControlHomeEdge(&world, 2, &grid_x), "Zone an keinem Rand");
    TEST_ASSERT_EQUAL_INT32(-1, grid_x);
}
