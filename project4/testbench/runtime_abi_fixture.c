/* Test double for this project's native ABI checks. This is not libsysy.a. */
#include <stdarg.h>
#include <stdio.h>

void putf(const char *format, ...) {
    va_list args;
    va_start(args, format);
    vprintf(format, args);
    va_end(args);
}

void _sysy_starttime(int line) { printf("start=%d\n", line); }
void _sysy_stoptime(int line) { printf("stop=%d\n", line); }
