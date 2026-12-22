#ifndef GRAMMAR_TRANSFORM_H
#define GRAMMAR_TRANSFORM_H

#include "lab.h"

static inline Status add_auxiliary(Grammar *g, int lhs, int *id)
{
    char name[MAX_NAME];
    for (int suffix = 0; suffix <= MAX_SYMBOLS; ++suffix) {
        int length;
        if (suffix == 0) {
            length = snprintf(name, sizeof name, "%s_r", g->symbols[lhs].name);
        } else {
            length = snprintf(name, sizeof name, "%s_r%d", g->symbols[lhs].name, suffix);
        }
        if (length < 0 || length >= MAX_NAME) {
            /* Use a short ASCII name without truncating a UTF-8 symbol. */
            snprintf(name, sizeof name, "Aux_r%d", suffix);
        }
        if (symbol_find(g, name) < 0) {
            return symbol_add(g, name, true, id);
        }
    }
    return LAB_LIMIT;
}

#endif
