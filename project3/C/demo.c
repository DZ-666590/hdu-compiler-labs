#include "lab.h"
#include <stdlib.h>
#include <string.h>

static void print_sets(const Grammar *g, const First *first, const Follow *follow,
                       const Select *select)
{
    for (int a = 0; a < g->ns; ++a) {
        if (g->symbols[a].nonterminal) {
            printf("FIRST(%s)=", g->symbols[a].name);
            set_print(stdout, g, &first->symbol[a].terminals);
            if (first->symbol[a].nullable) {
                fputs(" + epsilon", stdout);
            }
            printf(" FOLLOW(%s)=", g->symbols[a].name);
            set_print(stdout, g, &follow->symbol[a]);
            putchar('\n');
        }
    }
    for (int p = 0; p < g->np; ++p) {
        printf("SELECT[%d]=", p);
        set_print(stdout, g, &select->production[p]);
        putchar('\n');
    }
}

static const char *column_name(const Grammar *g, int t)
{
    return t == END_ID ? "$" : g->symbols[t].name;
}

static void print_table(const Grammar *g, const Table *table)
{
    puts("LL(1) table (unlisted cells are empty)");
    for (int a = 0; a < g->ns; ++a) {
        for (int t = 0; t <= END_ID; ++t) {
            int p = table->cell[a][t];
            if (p != EMPTY_CELL) {
                printf("M[%s,%s] = P%d: ", g->symbols[a].name, column_name(g, t), p);
                print_production(stdout, g, p);
                putchar('\n');
            }
        }
    }
}

static void print_conflicts(const Grammar *g, const Conflicts *conflicts)
{
    for (int i = 0; i < conflicts->count; ++i) {
        Conflict x = conflicts->items[i];
        fprintf(stderr, "conflict [%s,%s]: P%d vs P%d\n",
                g->symbols[x.nonterminal].name, column_name(g, x.lookahead),
                x.old_production, x.new_production);
        fputs("  ", stderr);
        print_production(stderr, g, x.old_production);
        fputs("  /  ", stderr);
        print_production(stderr, g, x.new_production);
        fputc('\n', stderr);
    }
}

static Status analyze(const Grammar *g, int argc, char **argv, FILE *trace)
{
    First *first = malloc(sizeof *first);
    Follow *follow = malloc(sizeof *follow);
    Select *select = malloc(sizeof *select);
    Table *table = malloc(sizeof *table);
    Conflicts *conflicts = malloc(sizeof *conflicts);
    Status status = LAB_LIMIT;
    if (!first || !follow || !select || !table || !conflicts) {
        goto done;
    }
    status = compute_first_trace(g, first, trace);
    if (status == LAB_OK) {
        status = compute_follow_trace(g, first, follow, trace);
    }
    if (status == LAB_OK) {
        status = compute_select(g, first, follow, select);
    }
    if (status != LAB_OK) {
        goto done;
    }
    if (strcmp(argv[1], "sets") == 0) {
        print_sets(g, first, follow, select);
        goto done;
    }
    status = build_table(g, select, table, conflicts);
    if (status == LAB_CONFLICT) {
        print_conflicts(g, conflicts);
    }
    if (status != LAB_OK) {
        goto done;
    }
    if (strcmp(argv[1], "table") == 0) {
        print_table(g, table);
        goto done;
    }
    Tokens tokens;
    ParseResult result;
    status = tokens_read(g, argc - 3, argv + 3, &tokens);
    if (status == LAB_OK) {
        status = parse_ll1(g, table, &tokens, &result, stdout);
    }
    if (status == LAB_OK) {
        puts(result.accepted ? "ACCEPT" : "REJECT");
        if (!result.accepted) {
            status = LAB_REJECT;
        }
    }
done:
    free(first);
    free(follow);
    free(select);
    free(table);
    free(conflicts);
    return status;
}

static Status run(const Grammar *g, Grammar *out, int argc, char **argv)
{
    const char *mode = argv[1];
    FILE *trace = argc == 4 && strcmp(argv[3], "--trace") == 0 ? stderr : NULL;
    if (strcmp(mode, "direct") == 0 && argc == 4) {
        return eliminate_direct(g, symbol_find(g, argv[3]), out);
    }
    if (strcmp(mode, "ll1") == 0) {
        return analyze(g, argc, argv, NULL);
    }
    if (argc != 3 && !trace) {
        return LAB_INVALID;
    }
    if (strcmp(mode, "leftrec") == 0) {
        return eliminate_left_recursion_trace(g, out, trace);
    }
    if (strcmp(mode, "factor") == 0) {
        return left_factor_trace(g, out, trace);
    }
    if (strcmp(mode, "sets") == 0 || strcmp(mode, "table") == 0) {
        return analyze(g, argc, argv, trace);
    }
    return strcmp(mode, "check") == 0 ? LAB_OK : LAB_INVALID;
}

int main(int argc, char **argv)
{
    if (argc < 3) {
        fputs("usage: ./lab check|direct|leftrec|factor|sets|table|ll1 FILE [NT|--trace|TOKEN ...]\n",
              stderr);
        return LAB_INVALID;
    }
    Grammar *g = malloc(sizeof *g);
    Grammar *out = malloc(sizeof *out);
    Status status = LAB_LIMIT;
    if (g && out) {
        status = grammar_read(argv[2], g);
        if (status == LAB_OK) {
            status = run(g, out, argc, argv);
        }
        if (status == LAB_OK) {
            const char *mode = argv[1];
            if (strcmp(mode, "check") == 0) {
                grammar_write(stdout, g);
            } else if (strcmp(mode, "direct") == 0 || strcmp(mode, "leftrec") == 0 ||
                       strcmp(mode, "factor") == 0) {
                status = grammar_validate(out);
                if (status == LAB_OK) {
                    grammar_write(stdout, out);
                }
            }
        }
    }
    if (status != LAB_OK) {
        fprintf(stderr, "%s\n", status_name(status));
    }
    free(g);
    free(out);
    return (int)status;
}
