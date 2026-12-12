#include <unity.h>
#include <stdint.h>
#include <string.h>

#include <radish/server/interface/codec.h>

///
/// Das gemeinsame Ergebnis der Uebersetzung (codec.h).
///

///
/// Jedes Ergebnis hat einen eigenen Text, und ein Wert ausserhalb der Aufzaehlung
/// bekommt trotzdem einen.
///
void test_codec_nennt_jedes_ergebnis(void)
{
    const RAD_NetCodecResult_t results[] = {
        RAD_NET_CODEC_OK,
        RAD_NET_CODEC_ERROR_UNSUPPORTED_COMMAND_TYPE,
        RAD_NET_CODEC_ERROR_INVALID_STEP_COUNT,
        RAD_NET_CODEC_ERROR_BUFFER_TOO_SMALL,
        RAD_NET_CODEC_ERROR_DECODE_FAILED,
        RAD_NET_CODEC_ERROR_UNEXPECTED_MESSAGE,
        RAD_NET_CODEC_ERROR_NO_SENDER,
        RAD_NET_CODEC_ERROR_OUT_OF_RANGE
    };
    const char *unbekannt = RAD_NetCodecResultText((RAD_NetCodecResult_t)99);
    TEST_ASSERT_NOT_NULL(unbekannt);

    for(size_t i = 0; i < sizeof(results) / sizeof(results[0]); ++i)
    {
        const char *text = RAD_NetCodecResultText(results[i]);
        TEST_ASSERT_NOT_NULL(text);
        TEST_ASSERT_NOT_EQUAL(0, strcmp(text, unbekannt));
        for(size_t j = 0; j < i; ++j)
        {
            TEST_ASSERT_NOT_EQUAL(0, strcmp(text, RAD_NetCodecResultText(results[j])));
        }
    }
}
