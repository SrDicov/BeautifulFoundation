#include "config.h"

#include <stddef.h>
#include <string.h>

static int parse_number(const char *text, size_t length, int *out) {
    long value = 0;
    if (length == 0) {
        return -1;
    }
    for (size_t index = 0; index < length; index++) {
        if (text[index] < '0' || text[index] > '9') {
            return -1;
        }
        value = value * 10 + (text[index] - '0');
        if (value > 1000000) {
            return -1;
        }
    }
    *out = (int)value;
    return 0;
}

ConfigStatus config_parse(const char *text, Config *out) {
    out->width = 80;
    out->height = 24;
    out->verbose = 0;
    const char *cursor = text;
    while (*cursor != '\0') {
        const char *end = strchr(cursor, ';');
        if (end == NULL) {
            end = cursor + strlen(cursor);
        }
        if (end > cursor) {
            const char *equal = memchr(cursor, '=', (size_t)(end - cursor));
            if (equal == NULL || equal == cursor || equal + 1 == end) {
                return CONFIG_INVALID_VALUE;
            }
            const size_t key_length = (size_t)(equal - cursor);
            const size_t value_length = (size_t)(end - equal - 1);
            int value = 0;
            if (key_length == 5 && memcmp(cursor, "width", 5) == 0) {
                if (parse_number(equal + 1, value_length, &value) != 0 || value < 1 || value > 4096) {
                    return CONFIG_INVALID_VALUE;
                }
                out->width = value;
            } else if (key_length == 6 && memcmp(cursor, "height", 6) == 0) {
                if (parse_number(equal + 1, value_length, &value) != 0 || value < 1 || value > 4096) {
                    return CONFIG_INVALID_VALUE;
                }
                out->height = value;
            } else if (key_length == 7 && memcmp(cursor, "verbose", 7) == 0) {
                if (value_length != 1 || (equal[1] != '0' && equal[1] != '1')) {
                    return CONFIG_INVALID_VALUE;
                }
                out->verbose = equal[1] - '0';
            } else {
                return CONFIG_UNKNOWN_KEY;
            }
        }
        if (*end == '\0') {
            break;
        }
        cursor = end + 1;
    }
    return CONFIG_OK;
}
