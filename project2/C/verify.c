/* Independent verification: exact product traversal and structural checks.
 * These checks are not used by the conversion algorithms.
 */
#include "verify.h"
#include <stdlib.h>
static int step(const DFA *d,int q,int c) {
    if (q<0 || q==d->count) return d->count;
    for (int a=0;a<d->alpha_count;++a) if (d->alphabet[a]==c)
        return d->next[q][a]<0 ? d->count : d->next[q][a];
    return d->count;
}
static bool accepting(const DFA *d,int q) { return q<d->count && d->final[q]; }
static bool equivalent_from(const DFA *a,int s,const DFA *b,int t) {
    size_t cols=(size_t)b->count+1, total=((size_t)a->count+1)*cols;
    unsigned char *seen=calloc(total,1);
    size_t *queue=malloc(total*sizeof *queue);
    if (!seen || !queue) {free(seen);free(queue);return false;}
    size_t tail=1; queue[0]=(size_t)s*cols+(size_t)t; seen[queue[0]]=1;
    bool alphabet[128]={false};
    for (int c=0;c<a->alpha_count;++c) alphabet[a->alphabet[c]]=true;
    for (int c=0;c<b->alpha_count;++c) alphabet[b->alphabet[c]]=true;
    bool ok=true;
    for (size_t head=0;head<tail && ok;++head) {
        int x=(int)(queue[head]/cols),y=(int)(queue[head]%cols);
        if (accepting(a,x)!=accepting(b,y)) {ok=false;break;}
        for (int c=0;c<128;++c) if (alphabet[c]) {
            size_t pair=(size_t)step(a,x,c)*cols+(size_t)step(b,y,c);
            if (!seen[pair]) {seen[pair]=1;queue[tail++]=pair;}
        }
    }
    free(seen);free(queue);return ok;
}
bool verify_equivalent(const DFA *a,const DFA *b) {
    return dfa_validate(a)==LAB_OK && dfa_validate(b)==LAB_OK && equivalent_from(a,a->start,b,b->start);
}
static bool all_reachable(const DFA *d) {
    bool seen[MAX_DFA]={false}; int queue[MAX_DFA],tail=1; queue[0]=d->start;seen[d->start]=true;
    for (int head=0;head<tail;++head) for (int a=0;a<d->alpha_count;++a) {
        int q=d->next[queue[head]][a];
        if (q>=0 && !seen[q]) {seen[q]=true;queue[tail++]=q;}
    }
    return tail==d->count;
}
bool verify_minimal(const DFA *d) {
    if (dfa_validate(d)!=LAB_OK || !all_reachable(d)) return false;
    bool live[MAX_DFA]={false},changed;
    for (int q=0;q<d->count;++q) live[q]=d->final[q]!=0;
    do {
        changed=false;
        for (int q=0;q<d->count;++q) if (!live[q])
            for (int a=0;a<d->alpha_count;++a) {
                int t=d->next[q][a];
                if (t>=0 && live[t]) {live[q]=true;changed=true;break;}
            }
    } while (changed);
    if (!live[d->start]) return d->count==1 && !d->final[0];
    for (int q=0;q<d->count;++q) if (!live[q]) return false;
    for (int p=0;p<d->count;++p) for (int q=p+1;q<d->count;++q)
        if (equivalent_from(d,p,d,q)) return false;
    return true;
}
bool verify_subsets(const NFA *n,const DFA *d,const Subsets *sets) {
    if (dfa_validate(d)!=LAB_OK || !all_reachable(d)) return false;
    StateSet seed,expected,moved;
    set_clear(&seed);seed.has[n->start]=1;
    if (nfa_closure(n,&seed,&expected)!=LAB_OK || !set_equal(&expected,&sets->sets[d->start])) return false;
    for (int q=0;q<d->count;++q) {
        if (set_empty(&sets->sets[q]) || d->final[q] != sets->sets[q].has[n->accept]) return false;
        for (int p=0;p<q;++p) if (set_equal(&sets->sets[p],&sets->sets[q])) return false;
        for (int a=0;a<d->alpha_count;++a) {
            if (nfa_move(n,&sets->sets[q],d->alphabet[a],&moved)!=LAB_OK ||
                nfa_closure(n,&moved,&expected)!=LAB_OK) return false;
            int dest=d->next[q][a];
            if (set_empty(&expected)) { if (dest!=NO_STATE) return false; }
            else if (dest<0 || !set_equal(&expected,&sets->sets[dest])) return false;
        }
    }
    return true;
}
