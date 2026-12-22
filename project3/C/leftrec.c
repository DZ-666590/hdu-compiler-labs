#include "transform.h"
#include <stdlib.h>
#include <string.h>

static bool starts_with(const Production *p, int lhs, int first)
{
    return p->lhs == lhs && p->len > 0 && p->rhs[0] == first;
}

static Status append_symbol(Grammar *g, int lhs, const int *prefix,
                            int length, int last)
{
    if (length >= MAX_RHS) {
        return LAB_LIMIT;
    }
    int rhs[MAX_RHS];
    memcpy(rhs, prefix, (size_t)length * sizeof rhs[0]);
    rhs[length] = last;
    return production_add(g, lhs, rhs, length + 1);
}

Status eliminate_direct(const Grammar *in, int a, Grammar *out)
{
    Status status = grammar_validate(in);
    if (status != LAB_OK || a < 0 || a >= in->ns || !in->symbols[a].nonterminal) {
        return LAB_INVALID;
    }

    bool has_tail = false;
    bool has_base = false;
    for (int i = 0; i < in->np; ++i) {
        const Production *p = &in->prods[i];
        if (p->lhs == a) {
            if (starts_with(p, a, a)) {
                has_tail = has_tail || p->len > 1;
            } else {
                has_base = true;
            }
        }
    }

    *out = *in;
    out->np = 0;
    if (!has_tail || !has_base) {
        /* Drop A -> A. If there is no base, no A branch can finish. */
        for (int i = 0; i < in->np; ++i) {
            const Production *p = &in->prods[i];
            if (!starts_with(p, a, a)) {
                out->prods[out->np++] = *p;
            }
        }
        return LAB_OK;
    }

    First first;
    status = compute_first(in, &first);
    if (status != LAB_OK) {
        return status;
    }
    for (int i = 0; i < in->np; ++i) {
        const Production *p = &in->prods[i];
        if (starts_with(p, a, a) && p->len > 1) {
            FirstSet tail;
            status = first_sequence(in, &first, p->rhs + 1, p->len - 1, &tail);
            if (status != LAB_OK) {
                return status;
            }
            if (tail.nullable) {
                return LAB_UNSUPPORTED;
            }
        }
    }

    int aux;
    status = add_auxiliary(out, a, &aux);
    if (status != LAB_OK) {
        return status;
    }
    for (int i = 0; i < in->np; ++i) {
        const Production *p = &in->prods[i];
        if (p->lhs != a) {
            out->prods[out->np++] = *p;
        }
    }
    for (int i = 0; i < in->np; ++i) {
        const Production *p = &in->prods[i];
        if (p->lhs != a) {
            continue;
        }
        if (!starts_with(p, a, a)) {
            status = append_symbol(out, a, p->rhs, p->len, aux);
        } else if (p->len > 1) {
            status = append_symbol(out, aux, p->rhs + 1, p->len - 1, aux);
        }
        if (status != LAB_OK) {
            return status;
        }
    }
    return production_add(out, aux, NULL, 0);
}

static bool has_cycle(bool edges[MAX_SYMBOLS][MAX_SYMBOLS], int ns)
{
    for (int k = 0; k < ns; ++k) {
        for (int a = 0; a < ns; ++a) {
            if (edges[a][k]) {
                for (int b = 0; b < ns; ++b) {
                    edges[a][b] = edges[a][b] || edges[k][b];
                }
            }
        }
    }
    for (int a = 0; a < ns; ++a) {
        if (edges[a][a]) {
            return true;
        }
    }
    return false;
}

static Status check_indirect_input(const Grammar *g, FILE *trace)
{
    bool units[MAX_SYMBOLS][MAX_SYMBOLS] = {{false}};
    for (int i = 0; i < g->np; ++i) {
        const Production *p = &g->prods[i];
        if (p->len == 0) {
            if (trace) {
                fputs("scope: epsilon production in leftrec input\n", trace);
            }
            return LAB_UNSUPPORTED;
        }
        if (p->len == 1 && g->symbols[p->rhs[0]].nonterminal) {
            units[p->lhs][p->rhs[0]] = true;
        }
    }
    if (has_cycle(units, g->ns)) {
        if (trace) {
            fputs("scope: unit-production cycle in leftrec input\n", trace);
        }
        return LAB_UNSUPPORTED;
    }
    return LAB_OK;
}

static Status check_left_corners(const Grammar *g)
{
    First first;
    Status status = compute_first(g, &first);
    if (status != LAB_OK) {
        return status;
    }
    bool edges[MAX_SYMBOLS][MAX_SYMBOLS] = {{false}};
    for (int i = 0; i < g->np; ++i) {
        const Production *p = &g->prods[i];
        for (int j = 0; j < p->len; ++j) {
            int symbol = p->rhs[j];
            if (!g->symbols[symbol].nonterminal) {
                break;
            }
            edges[p->lhs][symbol] = true;
            if (!first.symbol[symbol].nullable) {
                break;
            }
        }
    }
    return has_cycle(edges, g->ns) ? LAB_UNSUPPORTED : LAB_OK;
}

static Status substitute(Grammar *g, Grammar *snapshot, int a, int b, FILE *trace)
{
    bool needed = false;
    for (int i = 0; i < g->np; ++i) {
        if (starts_with(&g->prods[i], a, b)) {
            needed = true;
            break;
        }
    }
    if (!needed) {
        return LAB_OK;
    }

    *snapshot = *g;
    g->np = 0;
    for (int i = 0; i < snapshot->np; ++i) {
        const Production *p = &snapshot->prods[i];
        if (!starts_with(p, a, b)) {
            g->prods[g->np++] = *p;
        }
    }
    for (int i = 0; i < snapshot->np; ++i) {
        const Production *p = &snapshot->prods[i];
        if (!starts_with(p, a, b)) {
            continue;
        }
        for (int j = 0; j < snapshot->np; ++j) {
            const Production *q = &snapshot->prods[j];
            if (q->lhs != b) {
                continue;
            }
            int length = q->len + p->len - 1;
            if (length > MAX_RHS) {
                return LAB_LIMIT;
            }
            int rhs[MAX_RHS];
            memcpy(rhs, q->rhs, (size_t)q->len * sizeof rhs[0]);
            memcpy(rhs + q->len, p->rhs + 1, (size_t)(p->len - 1) * sizeof rhs[0]);
            Status status = production_add(g, a, rhs, length);
            if (status != LAB_OK) {
                return status;
            }
        }
    }
    if (trace) {
        fprintf(trace, "[substitute %s in %s]\n", g->symbols[b].name, g->symbols[a].name);
        grammar_write(trace, g);
    }
    return LAB_OK;
}

Status eliminate_left_recursion_trace(const Grammar *in, Grammar *out, FILE *trace)
{
    Status status = grammar_validate(in);
    if (status != LAB_OK) {
        return status;
    }
    status = check_indirect_input(in, trace);
    if (status != LAB_OK) {
        return status;
    }

    Grammar *scratch = malloc(sizeof *scratch);
    if (!scratch) {
        return LAB_LIMIT;
    }
    *out = *in;
    for (int a = 0; a < in->ns && status == LAB_OK; ++a) {
        if (!in->symbols[a].nonterminal) {
            continue;
        }
        for (int b = 0; b < a && status == LAB_OK; ++b) {
            if (in->symbols[b].nonterminal) {
                status = substitute(out, scratch, a, b, trace);
            }
        }
        if (status != LAB_OK) {
            break;
        }
        bool direct = false;
        for (int i = 0; i < out->np; ++i) {
            if (starts_with(&out->prods[i], a, a)) {
                direct = true;
                break;
            }
        }
        if (direct) {
            status = eliminate_direct(out, a, scratch);
            if (status == LAB_OK) {
                *out = *scratch;
                if (trace) {
                    fprintf(trace, "[eliminate direct %s]\n", out->symbols[a].name);
                    grammar_write(trace, out);
                }
            } else if (status == LAB_UNSUPPORTED && trace) {
                fprintf(trace, "scope: nullable recursive tail for %s\n", out->symbols[a].name);
            }
        }
    }
    free(scratch);
    if (status != LAB_OK) {
        return status;
    }
    status = check_left_corners(out);
    if (trace && status == LAB_OK) {
        fputs("[left-corner graph is acyclic]\n", trace);
    } else if (trace && status == LAB_UNSUPPORTED) {
        fputs("scope: residual left recursion through left corners\n", trace);
    }
    return status;
}

Status eliminate_left_recursion(const Grammar *in, Grammar *out)
{
    return eliminate_left_recursion_trace(in, out, NULL);
}
