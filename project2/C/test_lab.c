/* Reproducible required cases, boundary tests, and exact structural verification. */
#include "lab.h"
#include "verify.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int checks=0, failures=0, samples=0, bounded=0;
#define CHECK(expr) do { ++checks; if (!(expr)) { ++failures; fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#expr); } } while (0)
typedef struct {
    const char *regex; int nfa,dfa,min;
    const char *yes[10],*no[10];
} Case;
static const Case cases[]={
    {"a",2,2,2,{"a",NULL},{"","b","aa",NULL}},
    {"a|b",6,3,2,{"a","b",NULL},{"","ab","c",NULL}},
    {"ab",4,3,3,{"ab",NULL},{"","a","b","ba","aba",NULL}},
    {"a*",4,2,1,{"","a","aa","aaaa",NULL},{"b","ab","aaab",NULL}},
    {"(a|b)*",8,3,1,{"","a","b","ab","ba","aabb",NULL},{"c","1ab","a1b",NULL}},
    {"(a|b)*abb",14,5,4,{"abb","aabb","bababb","ababb",NULL},{"ab","abba","aab","abbb",NULL}},
    {"(ab|c)*",10,4,2,{"","ab","c","abc","ababc",NULL},{"a","d","ac","abb",NULL}},
    {"(a|b)c",8,4,3,{"ac","bc",NULL},{"","a","b","c","abc",NULL}}
};
static void match3(const NFA *n,const DFA *d,const DFA *m,const char *word,int expected,bool log,const char *regex) {
    bool a=false,b=false,c=false;
    CHECK(nfa_match(n,word,&a)==LAB_OK);
    CHECK(dfa_match(d,word,&b)==LAB_OK);
    CHECK(dfa_match(m,word,&c)==LAB_OK);
    CHECK(a==b && b==c);
    if (expected>=0) CHECK(a==(expected!=0));
    if (log) { ++samples; printf("MATCH regex=%s word=\"%s\" expected=%d actual=%d,%d,%d %s\n",regex,word,expected,a,b,c,a==(expected!=0)&&a==b&&b==c?"PASS":"FAIL"); }
    else ++bounded;
}
static void enumerate(const NFA *n,const DFA *d,const DFA *m,char *word,int depth) {
    word[depth]='\0'; match3(n,d,m,word,-1,false,"");
    if (depth==6) return;
    for (int a=0;a<d->alpha_count;++a) {word[depth]=(char)d->alphabet[a];enumerate(n,d,m,word,depth+1);}
}
static bool build(const char *r,Regex *tree,NFA *n,DFA *d,DFA *m,Subsets *sets,Groups *groups) {
    Status s=regex_parse(r,tree);
    if (s==LAB_OK) s=thompson_build(tree,n);
    if (s==LAB_OK) s=determinize(n,tree,d,sets);
    if (s==LAB_OK) s=minimize(d,m,groups);
    CHECK(s==LAB_OK);return s==LAB_OK;
}
static void artificial(const char *name,DFA *d,DFA *m,Groups *g,int expected) {
    int before=failures;
    CHECK(minimize(d,m,g)==LAB_OK);CHECK(m->count==expected);
    CHECK(verify_equivalent(d,m));CHECK(verify_minimal(m));
    printf("BOUNDARY %s input=%d min=%d %s\n",name,d->count,m->count,before==failures?"PASS":"FAIL");
}
int main(void) {
    Regex tree;NFA n;Groups groups;
    DFA *d=malloc(sizeof *d),*m=malloc(sizeof *m);Subsets *sets=malloc(sizeof *sets);
    if (!d||!m||!sets) {free(d);free(m);free(sets);return 2;}
    for (size_t i=0;i<sizeof cases/sizeof cases[0];++i) {
        const Case *t=&cases[i];int before=failures,oldbounded=bounded;
        if (!build(t->regex,&tree,&n,d,m,sets,&groups)) continue;
        CHECK(n.count==t->nfa);CHECK(d->count==t->dfa);CHECK(m->count==t->min);
        CHECK(verify_subsets(&n,d,sets));CHECK(verify_equivalent(d,m));CHECK(verify_minimal(m));
        for (int j=0;t->yes[j];++j) match3(&n,d,m,t->yes[j],1,true,t->regex);
        for (int j=0;t->no[j];++j) match3(&n,d,m,t->no[j],0,true,t->regex);
        char word[7];enumerate(&n,d,m,word,0);
        printf("CASE %s NFA=%d EDGES=%d DFA=%d MIN=%d BOUNDED=%d EXACT=PASS MINIMAL=PASS %s\n",t->regex,n.count,n.edge_count,d->count,m->count,bounded-oldbounded,before==failures?"PASS":"FAIL");
        printf("GROUPS %s",t->regex);
        for (int q=0;q<d->count;++q) printf(" %d->%d",q,groups.old_to_new[q]);
        putchar('\n');
    }
    const char *epsilon_cases[]={"ε","ε*","(a*)*","(ε|a)*","a**","A(a|ε)"};
    for (size_t i=0;i<sizeof epsilon_cases/sizeof epsilon_cases[0];++i) {
        int before=failures;
        if (build(epsilon_cases[i],&tree,&n,d,m,sets,&groups)) {
            CHECK(verify_subsets(&n,d,sets));CHECK(verify_equivalent(d,m));CHECK(verify_minimal(m));
            char word[7];enumerate(&n,d,m,word,0);
            bool empty=false;CHECK(nfa_match(&n,"",&empty)==LAB_OK);
            CHECK(empty==(i<5));
        }
        printf("BOUNDARY regex=%s epsilon-cycle/empty/rebuild %s\n",epsilon_cases[i],before==failures?"PASS":"FAIL");
    }
    const char *bad[]={"","()","a|","|a","(a","a)","a+b","a?","[ab]","a b","a.b","1","\\a","*a","a||b","εx)"};
    for (size_t i=0;i<sizeof bad/sizeof bad[0];++i) {
        Status s=regex_parse(bad[i],&tree);CHECK(s==LAB_INVALID);
        printf("INVALID regex=\"%s\" status=%s %s\n",bad[i],status_name(s),s==LAB_INVALID?"PASS":"FAIL");
    }
    CHECK(regex_parse("a",&tree)==LAB_OK);CHECK(thompson_build(&tree,&n)==LAB_OK);
    CHECK(regex_parse("ab",&tree)==LAB_OK);CHECK(thompson_build(&tree,&n)==LAB_OK);CHECK(n.count==4 && n.edge_count==3);
    StateSet seed,out;set_clear(&seed);seed.has[n.count]=1;
    CHECK(nfa_closure(&n,&seed,&out)==LAB_INVALID);set_clear(&seed);
    CHECK(nfa_closure(&n,&seed,&seed)==LAB_INVALID);
    n.head[0]=n.edge_count;CHECK(nfa_closure(&n,&seed,&out)==LAB_INVALID);
    CHECK(regex_parse("a",&tree)==LAB_OK);tree.nodes[0].kind=RX_STAR;tree.nodes[0].left=0;
    CHECK(thompson_build(&tree,&n)==LAB_INVALID);
    char deep[130];deep[0]='a';memset(deep+1,'*',127);deep[128]='\0';
    CHECK(regex_parse(deep,&tree)==LAB_OK);CHECK(thompson_build(&tree,&n)==LAB_OK);CHECK(n.count==MAX_NFA);
    deep[128]='*';deep[129]='\0';CHECK(regex_parse(deep,&tree)==LAB_OK);CHECK(thompson_build(&tree,&n)==LAB_LIMIT);
    memset(deep,'a',129);deep[129]='\0';CHECK(regex_parse(deep,&tree)==LAB_LIMIT);
    puts("BOUNDARY repeated-build/malformed-AST/NFA/set/AST-limit/NFA-limit checked");
    /* Empty alphabet and one-state languages. */
    dfa_init(d);d->count=1;d->start=0;artificial("empty-language-empty-alphabet",d,m,&groups,1);
    d->final[0]=1;artificial("epsilon-language-empty-alphabet",d,m,&groups,1);
    d->alpha_count=1;d->alphabet[0]='a';d->next[0][0]=0;
    artificial("one-state-all-accepting",d,m,&groups,1);
    /* All accepting, but different missing transitions must distinguish states. */
    dfa_init(d);d->count=2;d->start=0;d->alpha_count=1;d->alphabet[0]='a';
    d->final[0]=d->final[1]=1;d->next[0][0]=1;
    artificial("all-final-partial-distinct",d,m,&groups,2);
    /* State 3 unreachable; states 2 and 4 are equivalent rejecting states. */
    dfa_init(d);d->count=5;d->start=0;d->alpha_count=2;d->alphabet[0]='a';d->alphabet[1]='b';
    d->next[0][0]=1;d->next[0][1]=2;d->final[1]=1;
    d->next[2][0]=4;d->next[2][1]=2;d->next[4][0]=4;d->next[4][1]=2;d->final[3]=1;
    artificial("unreachable-and-multiple-dead-states",d,m,&groups,2);
    CHECK(groups.old_to_new[3]==-1 && groups.old_to_new[2]==-1 && groups.old_to_new[4]==-1);
    d->final[1]=0;d->final[3]=1;
    artificial("empty-language-with-unreachable-final",d,m,&groups,1);
    CHECK(groups.old_to_new[0]==0 && groups.old_to_new[1]==0 && groups.old_to_new[3]==-1);
    d->next[0][0]=5;CHECK(minimize(d,m,&groups)==LAB_INVALID);d->next[0][0]=1;
    d->alphabet[1]='a';CHECK(minimize(d,m,&groups)==LAB_INVALID);d->alphabet[1]='b';
    d->final[0]=2;CHECK(minimize(d,m,&groups)==LAB_INVALID);d->final[0]=0;
    CHECK(minimize(d,d,&groups)==LAB_INVALID);
    /* Full external capacity plus an INTERNAL extra sink (1025 states). */
    dfa_init(d);d->count=MAX_DFA;d->start=0;d->alpha_count=1;d->alphabet[0]='a';
    for (int q=0;q<MAX_DFA-1;++q) d->next[q][0]=q+1;
    d->final[MAX_DFA-1]=1;
    CHECK(minimize(d,m,&groups)==LAB_OK);CHECK(m->count==MAX_DFA);CHECK(verify_equivalent(d,m));
    printf("BOUNDARY full-DFA-capacity-plus-internal-sink input=%d min=%d checked\n",d->count,m->count);
    unsigned int random_state=20261117u;
    for (int trial=0;trial<100;++trial) {
        dfa_init(d);d->count=1+trial%8;d->start=trial%d->count;
        d->alpha_count=2;d->alphabet[0]='a';d->alphabet[1]='b';
        for (int q=0;q<d->count;++q) {
            random_state=random_state*1664525u+1013904223u;d->final[q]=(unsigned char)(random_state>>31);
            for (int a=0;a<2;++a) {
                random_state=random_state*1664525u+1013904223u;
                d->next[q][a]=(int)((random_state>>8)%(unsigned int)(d->count+1))-1;
            }
        }
        CHECK(minimize(d,m,&groups)==LAB_OK);CHECK(verify_equivalent(d,m));CHECK(verify_minimal(m));
    }
    puts("RANDOM_DFA seed=20261117 trials=100 equivalence/minimality checked");
    printf("SUMMARY checks=%d samples=%d bounded=%d failures=%d\n",checks,samples,bounded,failures);
    free(d);free(m);free(sets);return failures?1:0;
}
