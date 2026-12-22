#!/usr/bin/env python3
"""Check the course fixtures and retain the program's actual outputs."""
import argparse
import os
from pathlib import Path
import re
import shlex
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
GRAMMARS = ROOT / "文法"
MAX_WORD_LENGTH = 5
EPSILON = "ε"


def read_grammar(source):
    nts, tokens, rules, start = [], [], [], None
    for line in source.splitlines():
        words = line.partition("#")[0].split()
        if not words:
            continue
        head, *tail = words
        if head == "%nonterm":
            nts.extend(tail)
        elif head == "%token":
            tokens.extend(tail)
        elif head == "%start":
            start = tail[0]
        else:
            for branch in " ".join(tail[1:]).split("|"):
                rhs = tuple(branch.split())
                rule = (head, () if rhs == (EPSILON,) else rhs)
                if rule not in rules:
                    rules.append(rule)
    return nts, tokens, start, rules


def bounded_language(grammar):
    """All token tuples of length <= k by fixed point over bounded concatenation."""
    nts, tokens, start, rules = grammar
    words = {nt: set() for nt in nts}
    words.update({t: {(t,)} for t in tokens})
    while True:
        changed = False
        for lhs, rhs in rules:
            result = {()}
            for symbol in rhs:
                result = {x + y for x in result for y in words[symbol]
                          if len(x) + len(y) <= MAX_WORD_LENGTH}
                if not result:
                    break
            before = len(words[lhs])
            words[lhs].update(result)
            changed |= before != len(words[lhs])
        if not changed:
            return words[start]


def reference_sets(grammar):
    """A separate, forward suffix scan to cross-check all printed sets."""
    nts, tokens, start, rules = grammar
    first = {symbol: set() for symbol in nts}
    first.update({token: {token} for token in tokens})

    def seq(rhs):
        result = set()
        for symbol in rhs:
            result |= first[symbol] - {EPSILON}
            if EPSILON not in first[symbol]:
                return result
        return result | {EPSILON}

    while True:
        old = {key: value.copy() for key, value in first.items()}
        for lhs, rhs in rules:
            first[lhs] |= seq(rhs)
        if first == old:
            break

    follow = {symbol: set() for symbol in nts}
    follow[start].add("$")
    while True:
        old = {key: value.copy() for key, value in follow.items()}
        for lhs, rhs in rules:
            for i, symbol in enumerate(rhs):
                if symbol in follow:
                    suffix = seq(rhs[i + 1:])
                    follow[symbol] |= suffix - {EPSILON}
                    if EPSILON in suffix:
                        follow[symbol] |= follow[lhs]
        if follow == old:
            break
    select = []
    for lhs, rhs in rules:
        initial = seq(rhs)
        select.append((initial - {EPSILON}) | (follow[lhs] if EPSILON in initial else set()))
    return first, follow, select


def verify_left_corners(grammar):
    nts, _, _, rules = grammar
    first, _, _ = reference_sets(grammar)
    reach = {a: set() for a in nts}
    for lhs, rhs in rules:
        for symbol in rhs:
            if symbol not in reach:
                break
            reach[lhs].add(symbol)
            if EPSILON not in first[symbol]:
                break
    for pivot in nts:
        for lhs in nts:
            if pivot in reach[lhs]:
                reach[lhs] |= reach[pivot]
    assert all(a not in reach[a] for a in nts), reach


def verify_factored(grammar):
    _, _, _, rules = grammar
    heads = [(lhs, rhs[0]) for lhs, rhs in rules if rhs]
    assert len(heads) == len(set(heads)), heads


def members(text):
    return set(text.split(", ")) if text else set()


def verify_printed_sets(output, grammar):
    nts, _, _, _ = grammar
    first, follow, select = reference_sets(grammar)
    actual_first, actual_follow, actual_select = {}, {}, []
    for line in output.splitlines():
        match = re.fullmatch(r"FIRST\((.+)\)=\{(.*)\}( \+ epsilon)? FOLLOW\(\1\)=\{(.*)\}", line)
        if match:
            symbol, initial, nullable, after = match.groups()
            actual_first[symbol] = members(initial) | ({EPSILON} if nullable else set())
            actual_follow[symbol] = members(after)
        else:
            match = re.fullmatch(r"SELECT\[(\d+)\]=\{(.*)\}", line)
            assert match and int(match[1]) == len(actual_select), line
            actual_select.append(members(match[2]))
    assert actual_first == {a: first[a] for a in nts}, (actual_first, first)
    assert actual_follow == follow, (actual_follow, follow)
    assert actual_select == select, (actual_select, select)


def verify_table(output, grammar):
    _, _, _, rules = grammar
    _, _, select = reference_sets(grammar)
    expected = {(lhs, t, index) for index, (lhs, _) in enumerate(rules)
                for t in select[index]}
    actual = set()
    for line in output.splitlines()[1:]:
        match = re.fullmatch(r"M\[([^,]+),([^]]+)\] = P(\d+): (.+)", line)
        assert match, line
        actual.add((match[1], match[2], int(match[3])))
    assert actual == expected, (actual, expected)


class Lab:
    def __init__(self, binary, output):
        self.binary = Path(binary).resolve()
        self.output = output
        self.records = {}
        self.section = ""
        self.commands = 0

    def run(self, mode, path, *args, code=0):
        path = Path(path).resolve()
        shown = "../文法/" + path.name if path.parent == GRAMMARS else str(path)
        if self.output and path.is_relative_to(self.output):
            shown = os.path.relpath(path, ROOT / "C")
        if path.parent != GRAMMARS and path.parent.name.startswith("grammar-lab-"):
            shown = "<临时目录>/" + path.name
        command = [str(self.binary), mode, str(path), *args]
        result = subprocess.run(command, capture_output=True, encoding="utf-8", timeout=10)
        self.commands += 1
        title = shlex.join(["./lab", mode, shown, *args])
        assert result.returncode == code, (title, code, result.returncode, result.stderr)
        chunks = [f"$ {title}", f"预期状态 {code}，实际状态 {result.returncode}"]
        if result.stdout:
            chunks.append("[stdout]\n" + result.stdout.rstrip())
        if result.stderr:
            chunks.append("[stderr]\n" + result.stderr.rstrip())
        self.records.setdefault(self.section, []).append("\n".join(chunks))
        return result.stdout, result.stderr

    def note(self, message):
        self.records[self.section].append(message)

    def save(self):
        if self.output:
            self.output.mkdir(parents=True, exist_ok=True)
            for filename, records in self.records.items():
                (self.output / filename).write_text("\n\n".join(records) + "\n", encoding="utf-8")


def grammar_file(id_):
    return GRAMMARS / (id_ + ".g")


def write(path, source):
    path.write_text(source, encoding="utf-8")
    return path


def case_parse(lab, file, tokens, expected):
    output, stderr = lab.run("ll1", file, *tokens.split(), code=expected)
    if expected == 0:
        assert output.splitlines()[-2].endswith("stack=[$] input=[$] action=accept")
        assert output.endswith("ACCEPT\n")
    elif expected == 6:
        assert "action=reject (" in output and "top=" in output and "token=" in output
        assert output.endswith("REJECT\n")
    else:
        assert not output and "invalid input" in stderr
    return output


def verify_transform(lab, src, mode, *args, trace=True):
    output, diagnostics = lab.run(mode, src, *args, *(("--trace",) if trace else ()))
    before = read_grammar(src.read_text(encoding="utf-8"))
    after = read_grammar(output)
    assert before[0] == after[0][:len(before[0])]
    assert before[1:3] == after[1:3]
    words = bounded_language(before)
    assert words == bounded_language(after), src
    if mode == "factor":
        verify_factored(after)
    else:
        verify_left_corners(after)
    lab.note(f"核对通过。长度 ≤ {MAX_WORD_LENGTH} 的开始符号语言相同，共 {len(words)} 个串，"
             + ("输出无剩余公共首符号。" if mode == "factor" else "输出左角图无环。"))
    return output, diagnostics, after


def course_cases(lab, temp):
    lab.section = "01_左递归.txt"
    for i in range(1, 8):
        src = grammar_file(f"31-{i}")
        if i in {1, 2, 5, 7}:
            _, _, after = verify_transform(lab, src, "direct", "E" if i <= 2 else "A", trace=False)
        else:
            _, _, after = verify_transform(lab, src, "leftrec")
        if i == 2:
            assert {rhs for lhs, rhs in after[3] if lhs == "E_r"} == {
                ("+", "T", "E_r"), ("-", "T", "E_r"), ()}
        if i == 7:
            assert after[0] == ["A"] and not after[3]

    lab.section = "02_左公共因子.txt"
    for i in range(1, 8):
        src = grammar_file(f"32-{i}")
        output, trace, after = verify_transform(lab, src, "factor")
        if i in {3, 5}:
            assert trace.count("[factor ") == 2
        if i == 4:
            assert ("S_r", ()) in after[3]
        if i == 7:
            assert after == read_grammar(src.read_text(encoding="utf-8"))
        if i == 1:
            factored = write(temp / "32-1-factored.g", output)
            log, diagnostic = lab.run("table", factored, code=5)
            assert not log and "conflict [S_r,else]" in diagnostic
            assert "S_r -> ε" in diagnostic and "S_r -> else S" in diagnostic

    lab.section = "03_集合.txt"
    for i in range(1, 8):
        src = grammar_file(f"33-{i}")
        output, rounds = lab.run("sets", src, "--trace")
        verify_printed_sets(output, read_grammar(src.read_text(encoding="utf-8")))
        assert re.fullmatch(r"FIRST rounds: [1-9]\d* \(last round unchanged\)\n"
                            r"FOLLOW rounds: [1-9]\d* \(last round unchanged\)\n", rounds)
        lab.note("核对通过。FIRST、FOLLOW 和每条产生式的 SELECT 均与独立计算一致。")

    lab.section = "04_建表与分析.txt"
    accepts = {1: ["id + id * id", "( id )"], 2: ["", "a", "b", "a b"],
               4: ["", "a"], 5: ["a a b b", "", "a b a b"], 7: ["id - id + id"]}
    rejects = {1: ["id id"], 2: ["a a"], 4: ["a a"], 5: ["a b b", "a a b"], 7: ["id +"]}
    for i in range(1, 8):
        src = grammar_file(f"34-{i}")
        if i in {3, 6}:
            cell = "[S,a]" if i == 3 else "[X,else]"
            table, build_error = lab.run("table", src, code=5)
            result, parse_error = lab.run("ll1", src, code=5)
            assert not table and not result and build_error == parse_error and cell in build_error
            if i == 3:
                assert build_error.count("conflict [S,a]") == 2
                assert all(rule in build_error for rule in ("S -> a S", "S -> S a", "S -> ε"))
            else:
                assert "X -> else S" in build_error and "X -> ε" in build_error
            continue
        table, _ = lab.run("table", src)
        verify_table(table, read_grammar(src.read_text(encoding="utf-8")))
        for tokens in accepts[i]:
            case_parse(lab, src, tokens, 0)
        for tokens in rejects[i]:
            case_parse(lab, src, tokens, 6)


def boundary_cases(lab, temp):
    lab.section = "05_边界.txt"
    src = write(temp / "direct-empty-language.g", "%nonterm A\n%token a\n%start A\nA -> A a\n")
    _, _, after = verify_transform(lab, src, "direct", "A", trace=False)
    assert not after[3]
    src = write(temp / "self-loop-base.g", "%nonterm A\n%token b\n%start A\nA -> A | b\n")
    _, _, after = verify_transform(lab, src, "direct", "A", trace=False)
    assert after[3] == [("A", ("b",))]

    src = grammar_file("31-5")
    _, log = lab.run("leftrec", src, "--trace", code=4)
    assert "epsilon production" in log
    src = write(temp / "unit-cycle.g", "%nonterm A B\n%token b\n%start A\nA -> B\nB -> A | b\n")
    _, log = lab.run("leftrec", src, "--trace", code=4)
    assert "unit-production cycle" in log
    src = write(temp / "nullable-tail.g", "%nonterm A B C\n%token b\n%start A\n"
                "A -> A B C | b\nB -> ε\nC -> ε\n")
    lab.run("direct", src, "A", code=4)
    src = write(temp / "missing-base-in-substitution.g",
                "%nonterm A B\n%token b\n%start B\nA -> A b\nB -> A b | b\n")
    _, _, after = verify_transform(lab, src, "leftrec")
    assert after[3] == [("B", ("b",))]

    src = write(temp / "fresh-name-and-tokens.g",
                "%nonterm S S_r S_r1\n%token id int a b\n%start S\n"
                "S -> id a | id b | int | id a\n")
    output, _, after = verify_transform(lab, src, "factor")
    assert after[0][-1] == "S_r2" and ("S", ("int",)) in after[3]
    rewritten = write(temp / "fresh-rewritten.g", output)
    loaded, _ = lab.run("check", rewritten)
    assert read_grammar(loaded) == after
    long_name = "长" * 10 + "A"
    src = write(temp / "utf8-aux.g", f"%nonterm {long_name}\n%token x a b\n"
                f"%start {long_name}\n{long_name} -> x a | x b\n")
    _, _, after = verify_transform(lab, src, "factor")
    assert after[0][-1] == "Aux_r0"

    src = write(temp / "repeated-follow.g", "%nonterm S A\n%token a b\n%start S\n"
                "S -> A a A b A\nA -> ε\n")
    output, _ = lab.run("sets", src, "--trace")
    verify_printed_sets(output, read_grammar(src.read_text(encoding="utf-8")))
    assert "FOLLOW(A)={a, b, $}" in output

    src = write(temp / "two-nullable.g", "%nonterm S A B\n%token\n%start S\n"
                "S -> A | B\nA -> ε\nB -> ε\n")
    _, error = lab.run("table", src, code=5)
    assert "conflict [S,$]" in error
    src = write(temp / "no-literal-prefix.g", "%nonterm S A\n%token a b\n%start S\n"
                "S -> A a | a b\nA -> ε\n")
    _, error = lab.run("table", src, code=5)
    assert "conflict [S,a]" in error

    out = case_parse(lab, grammar_file("34-4"), "a a", 6)
    assert "pos=2 stack=[$]" in out and "top=$, token=a" in out
    out = case_parse(lab, grammar_file("34-7"), "id +", 6)
    assert "pos=3 " in out and "token=$" in out
    case_parse(lab, grammar_file("34-2"), "", 0)
    case_parse(lab, grammar_file("34-1"), "", 6)
    case_parse(lab, grammar_file("34-1"), "id unknown", 1)
    case_parse(lab, grammar_file("34-1"), "$", 1)
    case_parse(lab, grammar_file("34-1"), "id+id", 1)
    src = write(temp / "unknown-grammar-symbol.g", "%nonterm S\n%token a\n%start S\nS -> bad\n")
    lab.run("check", src, code=1)

    base = " ".join(["a"] * 32)
    src = write(temp / "rhs-limit.g", f"%nonterm A\n%token a\n%start A\nA -> A a | {base}\n")
    lab.run("direct", src, "A", code=2)
    src = write(temp / "substitution-limit.g", f"%nonterm A B\n%token a\n%start B\n"
                f"A -> {base}\nB -> A a\n")
    lab.run("leftrec", src, code=2)

    extra = " ".join(f"N{i:02d}" + "x" * 28 for i in range(92))
    src = write(temp / "symbol-limit.g", f"%nonterm S {extra}\n%token a b c\n%start S\n"
                "S -> a b | a c\n")
    normalized, _ = lab.run("check", src)
    copy = write(temp / "long-declaration-roundtrip.g", normalized)
    assert lab.run("check", copy)[0] == normalized
    lab.run("factor", src, code=2)

    rules = ["P -> " + " ".join("y" if bit == "1" else "x" for bit in f"{i:08b}")
             for i in range(254)]
    src = write(temp / "production-limit.g", "%nonterm S P\n%token a b c x y\n%start S\n"
                "S -> a b | a c\n" + "\n".join(rules) + "\n")
    lab.run("factor", src, code=2)

    names = [f"t{i}" for i in range(17)]
    branches = " | ".join("A" + " a" * i for i in range(17))
    src = write(temp / "conflict-limit.g", "%nonterm S A\n%token a " + " ".join(names)
                + "\n%start S\nS -> " + branches + "\nA -> " + " | ".join(names) + "\n")
    _, log = lab.run("table", src, code=2)
    assert "capacity exceeded" in log
    lab.run("ll1", grammar_file("34-4"), *(["a"] * 257), code=2)
    many_b = " b" * 30
    src = write(temp / "stack-limit.g", f"%nonterm S\n%token a b\n%start S\nS -> a S{many_b} | ε\n")
    out, err = lab.run("ll1", src, *(["a"] * 40), code=2)
    assert out.endswith("stack capacity exceeded\n") and "capacity exceeded" in err


def main_example(lab, target):
    lab.section = "06_贯穿主例.txt"
    raw = grammar_file("31-6")
    target.mkdir(parents=True, exist_ok=True)
    write(target / "01_原始文法.g", raw.read_text(encoding="utf-8"))
    out, _, _ = verify_transform(lab, raw, "leftrec")
    left = write(target / "02_消左递归.g", out)
    out, _, _ = verify_transform(lab, left, "factor")
    factored = write(target / "03_提因子检查后.g", out)
    grammar = read_grammar(out)
    output, _ = lab.run("sets", factored, "--trace")
    verify_printed_sets(output, grammar)
    table, _ = lab.run("table", factored)
    verify_table(table, grammar)
    case_parse(lab, factored, "id - id * ( id + id ) / id", 0)
    case_parse(lab, factored, "id / )", 6)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lab", default=ROOT / "C" / "lab")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve() if args.output else None
    lab = Lab(args.lab, output)
    with TemporaryDirectory(prefix="grammar-lab-") as folder:
        temp = Path(folder).resolve()
        course_cases(lab, temp)
        boundary_cases(lab, temp)
        main_example(lab, output / "贯穿主例" if output else temp)
        lab.save()
    print(f"PASS: 28 组配套文法，{lab.commands} 次 CLI 检查（含边界与主例）")


if __name__ == "__main__":
    main()
