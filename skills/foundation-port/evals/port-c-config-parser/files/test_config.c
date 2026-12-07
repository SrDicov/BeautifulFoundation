#include "config.h"

#include <assert.h>
#include <stdio.h>

static void expect_status(const char *text, ConfigStatus expected) {
    Config config;
    const ConfigStatus status = config_parse(text, &config);
    if (status != expected) {
        fprintf(stderr, "config_parse(%s) = %d, expected %d\n", text, status, expected);
        assert(0);
    }
}

int main(void) {
    Config config;

    assert(config_parse("", &config) == CONFIG_OK);
    assert(config.width == 80 && config.height == 24 && config.verbose == 0);

    assert(config_parse("width=100", &config) == CONFIG_OK);
    assert(config.width == 100 && config.height == 24 && config.verbose == 0);

    assert(config_parse("width=100;height=50;verbose=1", &config) == CONFIG_OK);
    assert(config.width == 100 && config.height == 50 && config.verbose == 1);

    assert(config_parse("width=10;width=20", &config) == CONFIG_OK);
    assert(config.width == 20);

    expect_status("bogus=1", CONFIG_UNKNOWN_KEY);
    expect_status("width=0", CONFIG_INVALID_VALUE);
    expect_status("height=4097", CONFIG_INVALID_VALUE);
    expect_status("width=abc", CONFIG_INVALID_VALUE);
    expect_status("verbose=2", CONFIG_INVALID_VALUE);
    expect_status("width", CONFIG_INVALID_VALUE);
    expect_status("=1", CONFIG_INVALID_VALUE);
    expect_status("width=", CONFIG_INVALID_VALUE);

    printf("all config tests passed\n");
    return 0;
}
