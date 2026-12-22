#include "transform.h"
#include <stdlib.h>
#include <string.h>

static bool in_group(const Production *p, int lhs, int first)
{
    return p->lhs == lhs && p->len > 0 && p->rhs[0] == first;
}

static int common_prefix(const Grammar *g, int lhs, int *anchor)
{
    for (int i = 0; i < g->np; ++i) {
        const Production *p = &g->prods[i];
        if (p->lhs != lhs || p->len == 0) {
            continue;
        }
        int length = p->len;
        bool group = false;
        for (int j = i + 1; j < g->np; ++j) {
            const Production *q = &g->prods[j];
            if (in_group(q, lhs, p->rhs[0])) {
                group = true;
                int k = 1;
                while (k < length && k < q->len && p->rhs[k] == q->rhs[k]) {
                    ++k;
                }
                length = k;
            }
        }
        if (group) {
            *anchor = i;
            return length;
        }
    }
    return 0;
}

static Status extract_group(Grammar *out, Grammar *snapshot, int anchor,
                            int length, FILE *trace)
{
    if (length >= MAX_RHS) {
        return LAB_LIMIT;
    }
    *snapshot = *out;
    const Production *prefix = &snapshot->prods[anchor];
    int lhs = prefix->lhs;
    int first = prefix->rhs[0];
    int aux;
    Status status = add_auxiliary(out, lhs, &aux);
    if (status != LAB_OK) {
        return status;
    }

    out->np = 0;
    for (int i = 0; i < snapshot->np; ++i) {
        const Production *p = &snapshot->prods[i];
        if (!in_group(p, lhs, first)) {
            out->prods[out->np++] = *p;
        }
    }
    int rhs[MAX_RHS];
    memcpy(rhs, prefix->rhs, (size_t)length * sizeof rhs[0]);
    rhs[length] = aux;
    status = production_add(out, lhs, rhs, length + 1);
    for (int i = 0; i < snapshot->np && status == LAB_OK; ++i) {
        const Production *p = &snapshot->prods[i];
        if (in_group(p, lhs, first)) {
            status = production_add(out, aux, p->rhs + length, p->len - length);
        }
    }
    if (trace && status == LAB_OK) {
        fprintf(trace, "[factor %s, prefix:", out->symbols[lhs].name);
        for (int i = 0; i < length; ++i) {
            fprintf(trace, " %s", out->symbols[rhs[i]].name);
        }
        fprintf(trace, ", auxiliary: %s]\n", out->symbols[aux].name);
        grammar_write(trace, out);
    }
    return status;
}

Status left_factor_trace(const Grammar *in, Grammar *out, FILE *trace)
{
    Status status = grammar_validate(in);
    if (status != LAB_OK) {
        return status;
    }
    Grammar *snapshot = malloc(sizeof *snapshot);
    if (!snapshot) {
        return LAB_LIMIT;
    }
    *out = *in;
    out->np = 0;
    for (int i = 0; i < in->np; ++i) {
        const Production *p = &in->prods[i];
        status = production_add(out, p->lhs, p->rhs, p->len);
        if (status != LAB_OK) {
            break;
        }
    }
    /* out->ns grows as new nonterminals are introduced. */
    for (int a = 0; a < out->ns && status == LAB_OK; ++a) {
        if (!out->symbols[a].nonterminal) {
            continue;
        }
        int anchor;
        int length;
        while (status == LAB_OK && (length = common_prefix(out, a, &anchor)) > 0) {
            status = extract_group(out, snapshot, anchor, length, trace);
        }
    }
    free(snapshot);
    return status;
}

Status left_factor(const Grammar *in, Grammar *out)
{
    return left_factor_trace(in, out, NULL);
}
