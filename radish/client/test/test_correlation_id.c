#include <unity.h>
#include <radish/io/correlation_id.h>

#include <string.h>

void test_correlation_id_hat_32_hexzeichen_in_kleinbuchstaben(void)
{
    char id[RAD_LOG_CORRELATION_ID_LENGTH + 1];
    memset(id, 'X', sizeof(id));

    TEST_ASSERT_TRUE(RAD_NewCorrelationId(id));
    TEST_ASSERT_EQUAL_size_t(RAD_LOG_CORRELATION_ID_LENGTH, strlen(id));
    TEST_ASSERT_EQUAL_size_t_MESSAGE(RAD_LOG_CORRELATION_ID_LENGTH, strspn(id, "0123456789abcdef"),
                                     "nur 0-9 und a-f");
}

void test_correlation_id_ist_jedes_mal_neu(void)
{
    char first[RAD_LOG_CORRELATION_ID_LENGTH + 1];
    char second[RAD_LOG_CORRELATION_ID_LENGTH + 1];

    TEST_ASSERT_TRUE(RAD_NewCorrelationId(first));
    TEST_ASSERT_TRUE(RAD_NewCorrelationId(second));
    TEST_ASSERT_NOT_EQUAL_INT(0, strcmp(first, second));
}
