/* DOT and machine-readable tables are exported from the SAME live automata. */
#include "lab.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void dname(FILE *f, int q) { if (q<26) fputc('A'+q,f); else fprintf(f,"D%d",q); }
static FILE *open_output(const char *prefix, const char *suffix) {
    size_t size=strlen(prefix)+strlen(suffix)+1;
    char *path=malloc(size);
    if (!path) return NULL;
    snprintf(path,size,"%s%s",prefix,suffix);
    FILE *f=fopen(path,"w");
    if (!f) perror(path);
    free(path); return f;
}
static void header(FILE *f, const char *title, int start) {
    fprintf(f,"digraph automaton {\n  rankdir=LR;\n  graph [label=\"%s\", labelloc=t, fontsize=20, bgcolor=\"white\", pad=0.25];\n",title);
    fputs("  node [shape=circle, fontname=\"Helvetica\", fontsize=14];\n  edge [fontname=\"Helvetica\", fontsize=13];\n  initial [shape=point, label=\"\"];\n",f);
    fprintf(f,"  initial -> q%d;\n",start);
}
static bool nfa_dot(const char *prefix,const NFA *n) {
    FILE *f=open_output(prefix,"_nfa.dot"); if (!f) return false;
    header(f,"Thompson NFA",n->start);
    for (int q=0;q<n->count;++q)
        fprintf(f,"  q%d [label=\"%d\", shape=%s];\n",q,q,q==n->accept?"doublecircle":"circle");
    for (int q=0;q<n->count;++q) for (int e=n->head[q];e!=-1;e=n->edges[e].next) {
        Edge x=n->edges[e];
        fprintf(f,"  q%d -> q%d [label=\"",q,x.to);
        if (x.symbol==EPSILON) fputs("ε",f); else fputc(x.symbol,f);
        fputs("\"];\n",f);
    }
    fputs("}\n",f); bool ok=!ferror(f); return fclose(f)==0 && ok;
}
static bool dfa_dot(const char *prefix,const char *suffix,const DFA *d,
                    const Subsets *sets,const Groups *groups,int old_count) {
    FILE *f=open_output(prefix,suffix); if (!f) return false;
    header(f,sets?"Subset DFA":"Minimal DFA",d->start);
    for (int q=0;q<d->count;++q) {
        fprintf(f,"  q%d [shape=%s, label=\"",q,d->final[q]?"doublecircle":"circle");
        if (sets) dname(f,q); else fprintf(f,"M%d",q);
        if (sets) fputs("\", tooltip=\"{",f); else fputs("\\n{",f);
        bool first=true;
        for (int i=0;i<(sets?MAX_NFA:old_count);++i) {
            bool member=sets?sets->sets[q].has[i]!=0:groups->old_to_new[i]==q;
            if (!member) continue;
            if (!first) fputc(',',f);
            if (sets) fprintf(f,"%d",i); else dname(f,i);
            first=false;
        }
        fputs("}\"];\n",f);
    }
    for (int q=0;q<d->count;++q) for (int a=0;a<d->alpha_count;++a)
        if (d->next[q][a]!=NO_STATE)
            fprintf(f,"  q%d -> q%d [label=\"%c\"];\n",q,d->next[q][a],d->alphabet[a]);
    fputs("}\n",f); bool ok=!ferror(f); return fclose(f)==0 && ok;
}
static void dfa_json(FILE *f,const DFA *d) {
    fprintf(f,"{\"count\":%d,\"start\":%d,\"alphabet\":[",d->count,d->start);
    for (int a=0;a<d->alpha_count;++a) fprintf(f,"%s\"%c\"",a?",":"",d->alphabet[a]);
    fputs("],\"final\":[",f);
    for (int q=0;q<d->count;++q) fprintf(f,"%s%d",q?",":"",d->final[q]);
    fputs("],\"next\":[",f);
    for (int q=0;q<d->count;++q) {
        fprintf(f,"%s[",q?",":"");
        for (int a=0;a<d->alpha_count;++a) fprintf(f,"%s%d",a?",":"",d->next[q][a]);
        fputc(']',f);
    }
    fputs("]}",f);
}
static bool tables_json(const char *prefix,const char *regex,const NFA *n,
                        const DFA *d,const DFA *m,const Subsets *sets,const Groups *groups) {
    FILE *f=open_output(prefix,"_tables.json"); if (!f) return false;
    fprintf(f,"{\"regex\":\"%s\",\"nfa\":{\"count\":%d,\"start\":%d,\"accept\":%d,\"edges\":[",regex,n->count,n->start,n->accept);
    bool first=true;
    for (int q=0;q<n->count;++q) for (int e=n->head[q];e!=-1;e=n->edges[e].next) {
        fprintf(f,"%s[%d,",first?"":",",q); first=false;
        if (n->edges[e].symbol==EPSILON) fputs("\"ε\"",f); else fprintf(f,"\"%c\"",n->edges[e].symbol);
        fprintf(f,",%d]",n->edges[e].to);
    }
    fputs("]},\"dfa\":",f); dfa_json(f,d);
    fputs(",\"min\":",f); dfa_json(f,m);
    fputs(",\"subsets\":[",f);
    for (int q=0;q<d->count;++q) {
        fprintf(f,"%s[",q?",":""); first=true;
        for (int i=0;i<n->count;++i) if (sets->sets[q].has[i]) {
            fprintf(f,"%s%d",first?"":",",i); first=false;
        }
        fputc(']',f);
    }
    fputs("],\"old_to_new\":[",f);
    for (int q=0;q<d->count;++q) fprintf(f,"%s%d",q?",":"",groups->old_to_new[q]);
    fputs("]}\n",f); bool ok=!ferror(f); return fclose(f)==0 && ok;
}
int main(int argc,char **argv) {
    if (argc!=3) { fprintf(stderr,"usage: ./visualize REGEX OUTPUT_PREFIX\n(parent directory must exist)\n"); return 1; }
    Regex tree; NFA nfa; Groups groups;
    DFA *d=malloc(sizeof *d), *m=malloc(sizeof *m); Subsets *sets=malloc(sizeof *sets);
    if (!d || !m || !sets) { free(d);free(m);free(sets); return 2; }
    Status s=regex_parse(argv[1],&tree);
    if (s==LAB_OK) s=thompson_build(&tree,&nfa);
    if (s==LAB_OK) s=determinize(&nfa,&tree,d,sets);
    if (s==LAB_OK) s=minimize(d,m,&groups);
    int result=0;
    if (s!=LAB_OK) { fprintf(stderr,"%s\n",status_name(s)); result=(int)s; }
    else if (!nfa_dot(argv[2],&nfa) || !dfa_dot(argv[2],"_dfa.dot",d,sets,NULL,0) ||
             !dfa_dot(argv[2],"_min.dot",m,NULL,&groups,d->count) ||
             !tables_json(argv[2],argv[1],&nfa,d,m,sets,&groups)) result=4;
    else printf("exported: %s_{nfa,dfa,min}.dot and %s_tables.json\nNFA=%d edges=%d DFA=%d MIN=%d\n",argv[2],argv[2],nfa.count,nfa.edge_count,d->count,m->count);
    free(d);free(m);free(sets); return result;
}
