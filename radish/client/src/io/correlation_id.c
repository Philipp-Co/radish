#include <radish/io/correlation_id.h>

#include <stddef.h>
#include <stdint.h>
#include <sys/random.h>

bool RAD_NewCorrelationId(char out[RAD_LOG_CORRELATION_ID_LENGTH + 1])
{
    static const char hex_digits[] = "0123456789abcdef";
    uint8_t random_bytes[RAD_LOG_CORRELATION_ID_LENGTH / 2];

    out[0] = '\0';
    if(getentropy(random_bytes, sizeof(random_bytes)) != 0)
    {
        return false;
    }

    for(size_t i = 0; i < sizeof(random_bytes); ++i)
    {
        out[2 * i] = hex_digits[random_bytes[i] >> 4];
        out[2 * i + 1] = hex_digits[random_bytes[i] & 0x0F];
    }
    out[RAD_LOG_CORRELATION_ID_LENGTH] = '\0';
    return true;
}
