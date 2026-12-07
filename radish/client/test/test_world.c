#include <unity.h>
#include <radish/model/world.h>

static RAD_ClientWorld_t world;

typedef struct
{
    int32_t count;
    const RAD_ClientDeployZone_t *zone;
} RAD_TestWorldZoneReport_t;

static void RAD_TestWorldOnDeployZoneChanged(void *user_argument, const RAD_ClientWorld_t *changed,
                                             const RAD_ClientDeployZone_t *zone)
{
    (void)changed;
    RAD_TestWorldZoneReport_t *report = (RAD_TestWorldZoneReport_t*)user_argument;
    report->count++;
    report->zone = zone;
}

void test_world_aufstellzone_meldet_nur_aenderungen(void)
{
    RAD_ClientWorldInit(&world);
    RAD_TestWorldZoneReport_t report = { 0 };
    TEST_ASSERT_TRUE(RAD_ClientWorldSubscribe(&world, (RAD_ClientWorldObserver_t){
        .user_argument = &report,
        .deploy_zone_changed = RAD_TestWorldOnDeployZoneChanged
    }));

    const RAD_ClientDeployZone_t zone = { .owner = 1, .min_x = 0, .min_y = 0, .max_x = 2, .max_y = 9 };
    TEST_ASSERT_TRUE(RAD_ClientWorldSetDeployZone(&world, &zone));
    TEST_ASSERT_EQUAL_INT32_MESSAGE(1, report.count, "neue Zone");
    TEST_ASSERT_EQUAL_PTR(RAD_ClientWorldDeployZone(&world, 1), report.zone);

    TEST_ASSERT_TRUE(RAD_ClientWorldSetDeployZone(&world, &zone));
    TEST_ASSERT_EQUAL_INT32_MESSAGE(1, report.count, "dieselbe Zone noch einmal");

    TEST_ASSERT_TRUE(RAD_ClientWorldSetDeployZone(&world, &(RAD_ClientDeployZone_t){
        .owner = 1, .min_x = 0, .min_y = 0, .max_x = 3, .max_y = 9 }));
    TEST_ASSERT_EQUAL_INT32_MESSAGE(2, report.count, "geaenderte Zone");
    TEST_ASSERT_EQUAL_INT32(3, report.zone->max_x);

    TEST_ASSERT_FALSE(RAD_ClientWorldSetDeployZone(&world, &(RAD_ClientDeployZone_t){
        .owner = 2, .min_x = 5, .min_y = 0, .max_x = 4, .max_y = 9 }));
    TEST_ASSERT_EQUAL_INT32_MESSAGE(2, report.count, "abgelehnt");
}
