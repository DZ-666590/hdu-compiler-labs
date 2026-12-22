#include "lab.h"
#include <assert.h>

static void check_first_and_parse(void)
{
    Grammar grammar;
    grammar_init(&grammar);
    int start, a, other;
    assert(symbol_add(&grammar, "S", true, &start) == LAB_OK);
    assert(symbol_add(&grammar, "a", false, &a) == LAB_OK);
    assert(symbol_add(&grammar, "Other", true, &other) == LAB_OK);
    grammar.start = start;
    assert(production_add(&grammar, start, &a, 1) == LAB_OK);
    assert(production_add(&grammar, other, NULL, 0) == LAB_OK);

    First first;
    FirstSet sequence;
    assert(compute_first(&grammar, &first) == LAB_OK);
    assert(first_sequence(&grammar, &first, NULL, 0, &sequence) == LAB_OK);
    assert(sequence.nullable && !sequence.terminals.has[END_ID]);
    const int bad_suffix[] = {a, END_ID};
    assert(first_sequence(&grammar, &first, bad_suffix, 2, &sequence) == LAB_INVALID);

    Follow follow;
    Select select;
    Table table;
    Conflicts conflicts;
    assert(compute_follow(&grammar, &first, &follow) == LAB_OK);
    assert(compute_select(&grammar, &first, &follow, &select) == LAB_OK);
    assert(build_table(&grammar, &select, &table, &conflicts) == LAB_OK);
    assert(table.cell[start][a] == 0 && table.cell[start][END_ID] == EMPTY_CELL);
    Tokens input = {.count = 1, .ids = {a}};
    ParseResult result;
    assert(parse_ll1(&grammar, &table, &input, &result, NULL) == LAB_OK);
    assert(result.accepted && result.position == 1 && result.errors == 0);
    input.count = 0;
    assert(parse_ll1(&grammar, &table, &input, &result, NULL) == LAB_OK);
    assert(!result.accepted && result.position == 0 && result.errors == 1);
    table.cell[start][END_ID] = 1; /* Deliberately point into another row. */
    assert(parse_ll1(&grammar, &table, &input, &result, NULL) == LAB_INVALID);

    assert(production_add(&grammar, start, &start, 1) == LAB_OK);
    table.cell[start][END_ID] = 2; /* Deliberately introduce a non-consuming loop. */
    assert(parse_ll1(&grammar, &table, &input, &result, NULL) == LAB_LIMIT);
    input.count = 1;
    input.ids[0] = END_ID;
    assert(parse_ll1(&grammar, &table, &input, &result, NULL) == LAB_INVALID);
}

static void check_table_conflicts(void)
{
    Grammar grammar;
    grammar_init(&grammar);
    int start, a, b;
    assert(symbol_add(&grammar, "S", true, &start) == LAB_OK);
    assert(symbol_add(&grammar, "a", false, &a) == LAB_OK);
    assert(symbol_add(&grammar, "b", false, &b) == LAB_OK);
    grammar.start = start;

    const int aa[] = {a, a};
    const int ab[] = {a, b};
    assert(production_add(&grammar, start, &a, 1) == LAB_OK);
    assert(production_add(&grammar, start, aa, 2) == LAB_OK);
    assert(production_add(&grammar, start, ab, 2) == LAB_OK);
    /* A direct caller may supply a repeated equivalent production. */
    grammar.prods[3] = grammar.prods[1];
    grammar.np = 4;
    First first;
    Follow follow;
    Select select;
    Table table;
    Conflicts conflicts;
    assert(compute_first(&grammar, &first) == LAB_OK);
    assert(compute_follow(&grammar, &first, &follow) == LAB_OK);
    assert(compute_select(&grammar, &first, &follow, &select) == LAB_OK);
    assert(build_table(&grammar, &select, &table, &conflicts) == LAB_CONFLICT);
    assert(conflicts.count == 2);
    for (int i = 0; i < conflicts.count; ++i) {
        const Conflict *c = &conflicts.items[i];
        assert(c->nonterminal == start && c->lookahead == a);
        assert(c->old_production == 0 && c->new_production == i + 1);
    }
}

int main(void)
{
    check_first_and_parse();
    check_table_conflicts();
    puts("PASS: C 接口边界检查");
    return 0;
}
