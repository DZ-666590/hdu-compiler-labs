/* Task 2.1: Thompson construction and epsilon-NFA simulation. */
#include "core_internal.h"
typedef struct { int start, accept; } Fragment;
#define TRY(call) do { Status s_=(call); if (s_ != LAB_OK) return s_; } while (0)
Status thompson_build(const Regex *tree, NFA *out) {
    if (!out) return LAB_INVALID;
    TRY(regex_validate_tree(tree));
    nfa_init(out);                         /* Repeated builds discard old data. */
    Fragment f[MAX_AST];
    for (int i=0; i<tree->count; ++i) {     /* AST is stored in postorder. */
        RxNode n=tree->nodes[i];
        int s, t;
        if (n.kind == RX_CHAR || n.kind == RX_EPS) {
            TRY(nfa_new_state(out,&s)); TRY(nfa_new_state(out,&t));
            TRY(nfa_add_edge(out,s,t,n.kind == RX_EPS ? EPSILON : n.ch));
            f[i]=(Fragment){s,t};
        } else if (n.kind == RX_CAT) {
            /* Keep both endpoints; concatenate with exactly one epsilon edge. */
            TRY(nfa_add_edge(out,f[n.left].accept,f[n.right].start,EPSILON));
            f[i]=(Fragment){f[n.left].start,f[n.right].accept};
        } else {
            Fragment a=f[n.left];
            TRY(nfa_new_state(out,&s)); TRY(nfa_new_state(out,&t));
            TRY(nfa_add_edge(out,s,a.start,EPSILON));
            TRY(nfa_add_edge(out,a.accept,t,EPSILON));
            if (n.kind == RX_OR) {
                Fragment b=f[n.right];
                TRY(nfa_add_edge(out,s,b.start,EPSILON));
                TRY(nfa_add_edge(out,b.accept,t,EPSILON));
            } else {                      /* RX_STAR: skip, repeat, or exit. */
                TRY(nfa_add_edge(out,s,t,EPSILON));
                TRY(nfa_add_edge(out,a.accept,a.start,EPSILON));
            }
            f[i]=(Fragment){s,t};
        }
    }
    out->start=f[tree->root].start; out->accept=f[tree->root].accept;
    return LAB_OK;
}
Status nfa_closure(const NFA *nfa, const StateSet *in, StateSet *out) {
    if (!out || in == out) return LAB_INVALID;
    TRY(nfa_validate_core(nfa)); TRY(stateset_validate(in,nfa->count));
    set_clear(out);
    int queue[MAX_NFA], tail=0;
    for (int q=0; q<nfa->count; ++q) if (in->has[q]) {
        out->has[q]=1; queue[tail++]=q;
    }
    for (int head=0; head<tail; ++head) {
        int q=queue[head];
        for (int e=nfa->head[q]; e!=-1; e=nfa->edges[e].next) {
            Edge x=nfa->edges[e];
            if (x.symbol == EPSILON && !out->has[x.to]) {
                out->has[x.to]=1;          /* Mark BEFORE enqueueing: epsilon cycles terminate. */
                queue[tail++]=x.to;
            }
        }
    }
    return LAB_OK;
}
Status nfa_move(const NFA *nfa, const StateSet *in, int ch, StateSet *out) {
    if (!out || in == out || ch<0 || ch>127) return LAB_INVALID;
    TRY(nfa_validate_core(nfa)); TRY(stateset_validate(in,nfa->count));
    set_clear(out);
    for (int q=0; q<nfa->count; ++q) if (in->has[q])
        for (int e=nfa->head[q]; e!=-1; e=nfa->edges[e].next)
            if (nfa->edges[e].symbol == ch) out->has[nfa->edges[e].to]=1;
    return LAB_OK;
}
Status nfa_match(const NFA *nfa, const char *word, bool *accepted) {
    if (!word || !accepted) return LAB_INVALID;
    *accepted=false;
    TRY(nfa_validate_core(nfa));
    StateSet current, moved, seed;
    set_clear(&seed); seed.has[nfa->start]=1;
    TRY(nfa_closure(nfa,&seed,&current));
    for (const unsigned char *p=(const unsigned char *)word; *p; ++p) {
        if (!ascii_letter(*p)) return LAB_OK; /* Outside the alphabet: reject. */
        TRY(nfa_move(nfa,&current,*p,&moved));
        TRY(nfa_closure(nfa,&moved,&current));
        if (set_empty(&current)) return LAB_OK;
    }
    *accepted=current.has[nfa->accept] != 0;
    return LAB_OK;
}
