/* Task 2.3: Moore refinement with merge-sorted signatures.
 * Complete internally, retain reachable states, refine, remove the dead class.
 */
#include "lab.h"
#include <stdlib.h>
#include <string.h>
#define INTERNAL_STATES (MAX_DFA+1) /* The temporary sink is NOT an output state. */
typedef struct {
    int next[INTERNAL_STATES][MAX_ALPHA];
    int reachable[INTERNAL_STATES], group[INTERNAL_STATES], next_group[INTERNAL_STATES];
    int order[INTERNAL_STATES], scratch[INTERNAL_STATES], representative[INTERNAL_STATES];
    int mapping[INTERNAL_STATES], queue[INTERNAL_STATES];
    unsigned char seen[INTERNAL_STATES], final[INTERNAL_STATES];
    int alpha_count;
} Workspace;
/* Signature = (old group, groups of successors in alphabet order). */
static int compare(const Workspace *w, int p, int q) {
    if (w->group[p] != w->group[q]) return w->group[p] < w->group[q] ? -1 : 1;
    for (int a=0; a<w->alpha_count; ++a) {
        int x=w->group[w->next[p][a]], y=w->group[w->next[q][a]];
        if (x != y) return x < y ? -1 : 1;
    }
    return 0;
}
static void merge_sort(Workspace *w, int lo, int hi) {
    if (hi-lo<2) return;
    int mid=lo+(hi-lo)/2;
    merge_sort(w,lo,mid); merge_sort(w,mid,hi);
    int i=lo,j=mid,t=lo;
    while (i<mid && j<hi)
        w->scratch[t++]=compare(w,w->order[i],w->order[j])<=0 ? w->order[i++] : w->order[j++];
    while (i<mid) w->scratch[t++]=w->order[i++];
    while (j<hi) w->scratch[t++]=w->order[j++];
    for (i=lo; i<hi; ++i) w->order[i]=w->scratch[i];
}
Status minimize(const DFA *in, DFA *out, Groups *groups) {
    if (!out || !groups || in == out) return LAB_INVALID;
    Status s=dfa_validate(in);
    if (s != LAB_OK) return s;
    Workspace *w=calloc(1,sizeof *w);
    if (!w) return LAB_LIMIT;
    dfa_init(out);
    for (int q=0; q<MAX_DFA; ++q) groups->old_to_new[q]=-1;
    w->alpha_count=in->alpha_count;
    out->alpha_count=in->alpha_count;
    memcpy(out->alphabet,in->alphabet,(size_t)in->alpha_count);
    int sink=in->count;
    for (int q=0; q<=sink; ++q) {
        w->final[q]=q<sink ? in->final[q] : 0;
        for (int a=0; a<in->alpha_count; ++a) {
            int dest=q<sink ? in->next[q][a] : NO_STATE;
            w->next[q][a]=dest == NO_STATE ? sink : dest;
        }
        w->group[q]=-1; w->mapping[q]=-1;
    }
    int rcount=1;
    w->reachable[0]=in->start; w->seen[in->start]=1;
    for (int head=0; head<rcount; ++head) {
        int q=w->reachable[head];
        for (int a=0; a<in->alpha_count; ++a) {
            int dest=w->next[q][a];
            if (!w->seen[dest]) { w->seen[dest]=1; w->reachable[rcount++]=dest; }
        }
    }
    bool has_final=false, has_nonfinal=false;
    for (int i=0; i<rcount; ++i) {
        int q=w->reachable[i];
        if (w->final[q]) has_final=true; else has_nonfinal=true;
    }
    int group_count=has_final && has_nonfinal ? 2 : 1;
    for (int i=0; i<rcount; ++i) {
        int q=w->reachable[i];
        w->group[q]=(has_final && has_nonfinal) ? w->final[q] : 0;
    }
    for (;;) {
        for (int i=0; i<rcount; ++i) w->order[i]=w->reachable[i];
        merge_sort(w,0,rcount);
        int refined=1;
        w->next_group[w->order[0]]=0;
        for (int i=1; i<rcount; ++i) {
            if (compare(w,w->order[i-1],w->order[i]) != 0) ++refined;
            w->next_group[w->order[i]]=refined-1;
        }
        for (int i=0; i<rcount; ++i) {
            int q=w->reachable[i]; w->group[q]=w->next_group[q];
        }
        if (refined == group_count) break; /* Refinement never merges old blocks. */
        group_count=refined;
    }
    for (int i=0; i<rcount; ++i) {
        int q=w->reachable[i]; w->representative[w->group[q]]=q;
    }
    int dead=-1;
    for (int g=0; g<group_count; ++g) {
        int q=w->representative[g];
        bool trap=!w->final[q];
        for (int a=0; a<in->alpha_count; ++a)
            if (w->group[w->next[q][a]] != g) trap=false;
        if (trap) dead=g;
    }
    int start_group=w->group[in->start];
    if (start_group == dead) {             /* Empty language: preserve one initial state. */
        out->count=1; out->start=0;
        for (int q=0; q<in->count; ++q) if (w->seen[q]) groups->old_to_new[q]=0;
    } else {
        int tail=1; w->queue[0]=start_group;
        w->mapping[start_group]=0; out->count=1; out->start=0;
        for (int head=0; head<tail; ++head) {
            int g=w->queue[head], old=w->representative[g], q=w->mapping[g];
            out->final[q]=w->final[old];
            for (int a=0; a<in->alpha_count; ++a) {
                int dest_group=w->group[w->next[old][a]];
                if (dest_group == dead) continue;
                if (w->mapping[dest_group] == -1) {
                    int id;
                    s=dfa_new_state(out,&id);
                    if (s != LAB_OK) { free(w); return s; }
                    w->mapping[dest_group]=id; w->queue[tail++]=dest_group;
                }
                out->next[q][a]=w->mapping[dest_group];
            }
        }
        for (int q=0; q<in->count; ++q)
            if (w->seen[q] && w->group[q] != dead) groups->old_to_new[q]=w->mapping[w->group[q]];
    }
    free(w);
    return dfa_validate(out);
}
