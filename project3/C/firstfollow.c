#include "lab.h"
#include <string.h>

static FirstSet sequence_first(const First *f, const int *rhs, int len)
{
    FirstSet result = {.nullable = true};
    for (int i = 0; i < len; ++i) {
        const FirstSet *symbol = &f->symbol[rhs[i]];
        set_union(&result.terminals, &symbol->terminals);
        if (!symbol->nullable) {
            result.nullable = false;
            break;
        }
    }
    return result;
}

Status first_sequence(const Grammar *g, const First *f, const int *rhs,
                      int len, FirstSet *out)
{
    if (len < 0 || (len > 0 && !rhs) || g->ns < 1 || g->ns > MAX_SYMBOLS) {
        return LAB_INVALID;
    }
    for (int i = 0; i < len; ++i) {
        if (rhs[i] < 0 || rhs[i] >= g->ns) {
            return LAB_INVALID;
        }
    }
    *out = sequence_first(f, rhs, len);
    return LAB_OK;
}

Status compute_first_trace(const Grammar *g, First *out, FILE *trace)
{
    Status status = grammar_validate(g);
    if (status != LAB_OK) {
        return status;
    }
    memset(out, 0, sizeof *out);
    for (int s = 0; s < g->ns; ++s) {
        if (!g->symbols[s].nonterminal) {
            set_insert(&out->symbol[s].terminals, s);
        }
    }

    bool changed;
    int rounds = 0;
    do {
        changed = false;
        ++rounds;
        for (int i = 0; i < g->np; ++i) {
            const Production *p = &g->prods[i];
            FirstSet rhs = sequence_first(out, p->rhs, p->len);
            FirstSet *lhs = &out->symbol[p->lhs];
            changed = set_union(&lhs->terminals, &rhs.terminals) || changed;
            if (rhs.nullable && !lhs->nullable) {
                lhs->nullable = true;
                changed = true;
            }
        }
    } while (changed);
    if (trace) {
        fprintf(trace, "FIRST rounds: %d (last round unchanged)\n", rounds);
    }
    return LAB_OK;
}

Status compute_first(const Grammar *g, First *out)
{
    return compute_first_trace(g, out, NULL);
}

Status compute_follow_trace(const Grammar *g, const First *f, Follow *out, FILE *trace)
{
    Status status = grammar_validate(g);
    if (status != LAB_OK) {
        return status;
    }
    memset(out, 0, sizeof *out);
    set_insert(&out->symbol[g->start], END_ID);

    bool changed;
    int rounds = 0;
    do {
        changed = false;
        ++rounds;
        for (int i = 0; i < g->np; ++i) {
            const Production *p = &g->prods[i];
            FirstSet suffix = {.nullable = true};
            for (int j = p->len - 1; j >= 0; --j) {
                int symbol = p->rhs[j];
                if (g->symbols[symbol].nonterminal) {
                    TokenSet *follow = &out->symbol[symbol];
                    changed = set_union(follow, &suffix.terminals) || changed;
                    if (suffix.nullable) {
                        changed = set_union(follow, &out->symbol[p->lhs]) || changed;
                    }
                }
                /* Prepare FIRST(symbol suffix) for the next position. */
                const FirstSet *first = &f->symbol[symbol];
                if (first->nullable) {
                    set_union(&suffix.terminals, &first->terminals);
                } else {
                    suffix = *first;
                }
            }
        }
    } while (changed);
    if (trace) {
        fprintf(trace, "FOLLOW rounds: %d (last round unchanged)\n", rounds);
    }
    return LAB_OK;
}

Status compute_follow(const Grammar *g, const First *f, Follow *out)
{
    return compute_follow_trace(g, f, out, NULL);
}

Status compute_select(const Grammar *g, const First *f, const Follow *fo, Select *out)
{
    Status status = grammar_validate(g);
    if (status != LAB_OK) {
        return status;
    }
    memset(out, 0, sizeof *out);
    for (int i = 0; i < g->np; ++i) {
        const Production *p = &g->prods[i];
        FirstSet rhs = sequence_first(f, p->rhs, p->len);
        out->production[i] = rhs.terminals;
        if (rhs.nullable) {
            set_union(&out->production[i], &fo->symbol[p->lhs]);
        }
    }
    return LAB_OK;
}
