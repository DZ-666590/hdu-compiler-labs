/* Internal checks shared by the handwritten NFA algorithms. */
#ifndef CORE_INTERNAL_H
#define CORE_INTERNAL_H
#include "lab.h"
static inline bool ascii_letter(int c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z');
}
static inline Status regex_validate_tree(const Regex *r) {
    if (!r || r->count <= 0 || r->count > MAX_AST || r->root != r->count-1 ||
        r->alpha_count < 0 || r->alpha_count > MAX_ALPHA) return LAB_INVALID;
    int parents[MAX_AST] = {0};
    bool symbols[128] = {false}, listed[128] = {false};
    for (int i=0; i<r->count; ++i) {
        RxNode n=r->nodes[i];
        if (n.kind == RX_EPS || n.kind == RX_CHAR) {
            if (n.left != -1 || n.right != -1) return LAB_INVALID;
            if (n.kind == RX_CHAR) {
                if (!ascii_letter(n.ch)) return LAB_INVALID;
                symbols[n.ch]=true;
            }
        } else if (n.kind == RX_STAR || n.kind == RX_CAT || n.kind == RX_OR) {
            if (n.left < 0 || n.left >= i) return LAB_INVALID;
            ++parents[n.left];
            if (n.kind == RX_STAR) {
                if (n.right != -1) return LAB_INVALID;
            } else {
                if (n.right < 0 || n.right >= i) return LAB_INVALID;
                ++parents[n.right];
            }
        } else return LAB_INVALID;
    }
    for (int i=0; i<r->count; ++i)
        if (parents[i] != (i == r->root ? 0 : 1)) return LAB_INVALID;
    for (int a=0; a<r->alpha_count; ++a) {
        int c=r->alphabet[a];
        if (!ascii_letter(c) || listed[c]) return LAB_INVALID;
        listed[c]=true;
    }
    for (int c=0; c<128; ++c) if (symbols[c] != listed[c]) return LAB_INVALID;
    return LAB_OK;
}
static inline Status nfa_validate_core(const NFA *n) {
    if (!n || n->count <= 0 || n->count > MAX_NFA || n->edge_count < 0 ||
        n->edge_count > MAX_EDGES || n->start < 0 || n->start >= n->count ||
        n->accept < 0 || n->accept >= n->count) return LAB_INVALID;
    bool seen[MAX_EDGES]={false};
    int total=0;
    for (int q=0; q<n->count; ++q) {
        int e=n->head[q];
        while (e != -1) {
            if (e<0 || e>=n->edge_count || seen[e]) return LAB_INVALID;
            seen[e]=true; ++total;
            Edge x=n->edges[e];
            if (x.to<0 || x.to>=n->count ||
                (x.symbol != EPSILON && !ascii_letter(x.symbol))) return LAB_INVALID;
            e=x.next;
        }
    }
    return total == n->edge_count ? LAB_OK : LAB_INVALID;
}
static inline Status stateset_validate(const StateSet *s, int count) {
    if (!s) return LAB_INVALID;
    for (int i=0; i<MAX_NFA; ++i)
        if (s->has[i]>1 || (i>=count && s->has[i])) return LAB_INVALID;
    return LAB_OK;
}
#endif
