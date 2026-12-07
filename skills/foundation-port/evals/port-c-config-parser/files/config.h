#ifndef CONFIG_H
#define CONFIG_H

typedef enum {
    CONFIG_OK = 0,
    CONFIG_UNKNOWN_KEY = 1,
    CONFIG_INVALID_VALUE = 2
} ConfigStatus;

typedef struct {
    int width;
    int height;
    int verbose;
} Config;

ConfigStatus config_parse(const char *text, Config *out);

#endif
