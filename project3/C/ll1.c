#include "lab.h"
#include <string.h>

static bool is_terminal(const Grammar *g, int id)
{
    return id >= 0 && id < g->ns && !g->symbols[id].nonterminal;
}

static bool equal_productions(const Production *a, const Production *b)
{
    return a->lhs == b->lhs && a->len == b->len &&
           memcmp(a->rhs, b->rhs, (size_t)a->len * sizeof a->rhs[0]) == 0;
}

Status build_table(const Grammar *g, const Select *s, Table *out, Conflicts *conflicts)
{
    Status status = grammar_validate(g);
    if (status != LAB_OK) {
        return status;
    }
    for (int a = 0; a < MAX_SYMBOLS; ++a) {
        for (int t = 0; t <= END_ID; ++t) {
            out->cell[a][t] = EMPTY_CELL;
        }
    }
    conflicts->count = 0;
    for (int i = 0; i < g->np; ++i) {
        const Production *p = &g->prods[i];
        bool duplicate = false;
        for (int j = 0; j < i; ++j) {
            if (equal_productions(p, &g->prods[j])) {
                duplicate = true;
                break;
            }
        }
        if (duplicate) {
            continue;
        }
        for (int t = 0; t <= END_ID; ++t) {
            if (!s->production[i].has[t]) {
                continue;
            }
            if (t != END_ID && !is_terminal(g, t)) {
                return LAB_INVALID;
            }
            int *cell = &out->cell[p->lhs][t];
            if (*cell == EMPTY_CELL) {
                *cell = i;
            } else {
                if (conflicts->count >= MAX_PRODS) {
                    return LAB_LIMIT;
                }
                Conflict conflict = {p->lhs, t, *cell, i};
                conflicts->items[conflicts->count++] = conflict;
            }
        }
    }
    return conflicts->count == 0 ? LAB_OK : LAB_CONFLICT;
}

static const char *symbol_name(const Grammar *g, int id)
{
    return id == END_ID ? "$" : g->symbols[id].name;
}

static void trace_state(FILE *trace, const Grammar *g, const Tokens *tokens,
                        int pos, const int *stack, int size)
{
    fprintf(trace, "pos=%d stack=[", pos + 1);
    for (int i = 0; i < size; ++i) {
        fprintf(trace, "%s%s", i ? " " : "", symbol_name(g, stack[i]));
    }
    fputs("] input=[", trace);
    for (int i = pos; i < tokens->count; ++i) {
        fprintf(trace, "%s ", symbol_name(g, tokens->ids[i]));
    }
    fputs("$] action=", trace);
}

Status parse_ll1(const Grammar *g, const Table *table, const Tokens *tokens,
                 ParseResult *out, FILE *trace)
{
    Status status = grammar_validate(g);
    if (status != LAB_OK || tokens->count < 0) {
        return LAB_INVALID;
    }
    if (tokens->count > MAX_TOKENS) {
        return LAB_LIMIT;
    }
    for (int i = 0; i < tokens->count; ++i) {
        if (!is_terminal(g, tokens->ids[i])) {
            return LAB_INVALID;
        }
    }

    int stack[MAX_PARSE_STACK] = {END_ID, g->start};
    int size = 2;
    int pos = 0;
    /* Bound pathological expansion, including non-consuming caller tables. */
    for (int step = 0; step < MAX_PARSE_STEPS; ++step) {
        int top = stack[size - 1];
        int lookahead = pos == tokens->count ? END_ID : tokens->ids[pos];
        if (trace) {
            trace_state(trace, g, tokens, pos, stack, size);
        }
        if (top == END_ID && lookahead == END_ID) {
            if (trace) {
                fputs("accept\n", trace);
            }
            *out = (ParseResult){.accepted = true, .position = pos};
            return LAB_OK;
        }

        const char *error;
        if (top == END_ID || is_terminal(g, top)) {
            if (top == lookahead) {
                if (trace) {
                    fprintf(trace, "match %s\n", symbol_name(g, top));
                }
                --size;
                ++pos;
                continue;
            }
            error = "terminal mismatch";
        } else {
            int index = table->cell[top][lookahead];
            if (index == EMPTY_CELL) {
                error = "empty table cell";
            } else {
                if (index < 0 || index >= g->np || g->prods[index].lhs != top) {
                    if (trace) {
                        fputs("invalid table entry\n", trace);
                    }
                    return LAB_INVALID;
                }
                const Production *p = &g->prods[index];
                if (p->len > MAX_PARSE_STACK - (size - 1)) {
                    if (trace) {
                        fputs("stack capacity exceeded\n", trace);
                    }
                    return LAB_LIMIT;
                }
                if (trace) {
                    fprintf(trace, "expand P%d: ", index);
                    print_production(trace, g, index);
                    fputc('\n', trace);
                }
                --size;
                for (int j = p->len - 1; j >= 0; --j) {
                    stack[size++] = p->rhs[j];
                }
                continue;
            }
        }
        if (trace) {
            fprintf(trace, "reject (%s, top=%s, token=%s)\n",
                    error, symbol_name(g, top), symbol_name(g, lookahead));
        }
        *out = (ParseResult){.accepted = false, .position = pos, .errors = 1};
        return LAB_OK;
    }
    if (trace) {
        fputs("step limit exceeded\n", trace);
    }
    return LAB_LIMIT;
}
