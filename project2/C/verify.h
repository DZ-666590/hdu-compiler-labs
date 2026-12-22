#ifndef VERIFY_H
#define VERIFY_H
#include "lab.h"
bool verify_equivalent(const DFA *a,const DFA *b);
bool verify_minimal(const DFA *d);
bool verify_subsets(const NFA *n,const DFA *d,const Subsets *sets);
#endif
