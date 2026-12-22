/* Task 2.2: BFS subset construction; omit the empty successor. */
#include "core_internal.h"
#include <string.h>
#define TRY(call) do { Status s_=(call); if (s_ != LAB_OK) return s_; } while (0)
Status determinize(const NFA *nfa, const Regex *tree, DFA *out, Subsets *subsets) {
    if (!out || !subsets) return LAB_INVALID;
    TRY(nfa_validate_core(nfa)); TRY(regex_validate_tree(tree));
    /* The supplied alphabet must cover every consuming NFA edge. */
    for (int e=0; e<nfa->edge_count; ++e) if (nfa->edges[e].symbol != EPSILON) {
        bool found=false;
        for (int a=0; a<tree->alpha_count; ++a)
            if (tree->alphabet[a] == nfa->edges[e].symbol) found=true;
        if (!found) return LAB_INVALID;
    }
    dfa_init(out); memset(subsets,0,sizeof *subsets);
    out->alpha_count=tree->alpha_count;
    memcpy(out->alphabet,tree->alphabet,(size_t)tree->alpha_count);
    StateSet seed, moved, target;
    set_clear(&seed); seed.has[nfa->start]=1;
    TRY(nfa_closure(nfa,&seed,&subsets->sets[0]));
    int start; TRY(dfa_new_state(out,&start)); out->start=start;
    out->final[start]=subsets->sets[start].has[nfa->accept];
    /* New IDs append to the queue. The count may grow during this loop. */
    for (int q=0; q<out->count; ++q) {
        for (int a=0; a<out->alpha_count; ++a) {
            TRY(nfa_move(nfa,&subsets->sets[q],out->alphabet[a],&moved));
            TRY(nfa_closure(nfa,&moved,&target));
            if (set_empty(&target)) continue; /* NO_STATE remains -1. */
            int dest=0;
            while (dest<out->count && !set_equal(&subsets->sets[dest],&target)) ++dest;
            if (dest == out->count) {
                TRY(dfa_new_state(out,&dest));
                subsets->sets[dest]=target;
                out->final[dest]=target.has[nfa->accept];
            }
            out->next[q][a]=dest;
        }
    }
    return dfa_validate(out);
}
