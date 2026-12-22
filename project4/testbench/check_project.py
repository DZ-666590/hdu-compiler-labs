#!/usr/bin/env python3
"""Reproduce each stage, compile generated LLVM IR, and compare observed results."""

import argparse
import csv
import json
import os
import platform
import re
import shlex
import subprocess
import sys
from pathlib import Path

from static_cases import INVALID, IR_ONLY, LEXICAL, SYNTAX


ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "course"
TESTS = ROOT / "testbench" / "testcases"
BUILD = ROOT / "build" / "verify"
SYSC = [sys.executable, "-B", str(ROOT / "sysyc.py")]
ENV = {**os.environ, "LC_ALL": "C"}


def run(args, *, data="", must_pass=False):
    result = subprocess.run(args, input=data, text=True, capture_output=True, cwd=ROOT, env=ENV, timeout=30)
    if must_pass and result.returncode:
        raise AssertionError(shlex.join([str(arg) for arg in args]) + "\n" + result.stderr)
    return result


def expect(condition, context, actual):
    if not condition:
        raise AssertionError(f"{context}: {actual}")


def objects(tree):
    if isinstance(tree, dict):
        yield tree
        for value in tree.values():
            yield from objects(value)
    elif isinstance(tree, list):
        for item in tree:
            yield from objects(item)


def write_report(records, clang, cc):
    report = {
        "environment": platform.platform(),
        "python": sys.version.split()[0],
        "clang": run(clang + ["--version"], must_pass=True).stdout.splitlines()[0],
        "cc": run(cc + ["--version"], must_pass=True).stdout.splitlines()[0],
        "cases": records,
    }
    (BUILD / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    with (BUILD / "results.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(["用例", "分组", "方法", "IR", "stdin", "预期结果", "观察结果", "状态"])
        for row in records:
            writer.writerow([row["case"], row["group"], row["method"], row.get("ir", ""),
                             repr(row.get("input", "")), repr(row["expected"]),
                             repr(row["actual"]), "PASS"])
    print(f"PASS {len(records)} records; results: {BUILD.relative_to(ROOT)}/results.json")


def stage(source_file, mode):
    return run(SYSC + [str(source_file), "--emit", mode], must_pass=True).stdout


def verify_stages(records):
    for name, source, expected in LEXICAL:
        path = BUILD / f"{name}.sy"
        path.write_text(source)
        out = stage(path, "tokens")
        tokens = json.loads(out)
        actual = " ".join(token["kind"] for token in tokens[:-1])
        expect(actual == expected and tokens[-1]["kind"] == "EOF", name, actual)
        if name == "L08":
            expect(tokens[0] == {"kind": "INTEGER", "text": "0x1e", "pos": {"line": 3, "column": 5}},
                   name, tokens[0])
        (BUILD / f"{name}.tokens.json").write_text(out)
        records.append(dict(case=name, group="lexer", method="token assertions", expected=expected, actual=actual))

    for name, source, kind in SYNTAX:
        path = BUILD / f"{name}.sy"
        path.write_text(source)
        out = stage(path, "ast")
        tree = json.loads(out)
        kinds = [node["kind"] for node in objects(tree) if "kind" in node and ("args" in node or "items" in node)]
        expect(kind in kinds, name, kinds)
        (BUILD / f"{name}.ast.json").write_text(out)
        records.append(dict(case=name, group="parser", method="AST assertions", expected=kind, actual=kind))

    src = ("int main(){int x=1+2*3-4; if(x)if(x<8)return 1;else return 2;return x;}")
    path = BUILD / "S15_binding.sy"
    path.write_text(src)
    out = stage(path, "ast")
    ast = json.loads(out)["items"][0]["body"]["items"]
    root = ast[0]["definitions"][0]["init"]["expr"]
    expect(root["token"]["kind"] == "-" and root["args"][0]["token"]["kind"] == "+"
           and root["args"][0]["args"][1]["token"]["kind"] == "*", "S15 precedence and association", root)
    expect(len(ast[1]["items"]) == 2 and len(ast[1]["items"][1]["items"]) == 3, "S15 dangling else", ast[1])
    (BUILD / "S15_binding.ast.json").write_text(out)
    records.append(dict(case="S15_binding", group="parser", method="AST assertions",
                        expected="left association, multiplication first, nearest else",
                        actual="left association, multiplication first, nearest else"))

    for name, mode, code, line, column, source in INVALID:
        path = BUILD / f"{name}.sy"
        path.write_text(source)
        result = run(SYSC + [str(path), "--emit", mode])
        expected = f"Error type {code} at Line {line}: … (column {column})"
        (BUILD / f"{name}.stderr.txt").write_text(result.stderr)
        expect(result.returncode == 1 and not result.stdout and result.stderr.startswith(f"Error type {code} at Line {line}:")
               and result.stderr.rstrip().endswith(f"(column {column})"), name, result.stderr)
        records.append(dict(case=name, group="negative", method=f"{mode} failure; stderr and status 1",
                            expected=expected, actual=result.stderr.rstrip()))

    rejected = BUILD / "E01.sy"
    unpublished = BUILD / "invalid-output.ll"
    unpublished.unlink(missing_ok=True)
    result = run(SYSC + [str(rejected), "-o", str(unpublished)])
    expect(result.returncode == 1 and not unpublished.exists(), "invalid output", result)
    unpublished.write_text("previous successful output")
    result = run(SYSC + [str(rejected), "-o", str(unpublished)])
    expect(result.returncode == 1 and unpublished.read_text() == "previous successful output", "atomic output", result)
    unpublished.unlink()
    records.append(dict(case="E01_output", group="negative", method="file output and recompile",
                        expected="no new IR, preserve previous output", actual="no new IR, preserve previous output"))


def verify_program(records, name, group, source, data, expected, clang, cc, runtime_object, extra_objects=()):
    target = BUILD / group / name
    target.mkdir(parents=True, exist_ok=True)
    llvm_path = target / "module.ll"
    obj = target / "module.o"
    exe = target / "program"
    for mode in ("tokens", "ast", "check"):
        (target / f"{mode}.json").write_text(stage(source, mode))
    run(SYSC + [str(source), "-o", str(llvm_path)], must_pass=True)
    run(clang + ["-Wno-override-module", "-x", "ir", "-O0", "-c", str(llvm_path), "-o", str(obj)], must_pass=True)
    run(clang + [str(obj), str(runtime_object), *map(str, extra_objects), "-o", str(exe)], must_pass=True)
    result = run([str(exe)], data=data)
    actual = (result.stdout, result.returncode)
    expect(actual == expected and not result.stderr, name, (actual, expected, result.stderr))
    (target / "stdout.txt").write_text(result.stdout)
    records.append(dict(case=name, group=group, method="Clang IR parse/codegen + native run",
                        input=data, ir=str(llvm_path.relative_to(ROOT)), expected=expected, actual=actual))

    if cc:
        ref = target / "reference"
        run(cc + ["-std=c11", "-O0", "-include", str(COURSE / "sylib.h"), "-x", "c",
                  str(source), str(COURSE / "sylib-mini.c"), "-o", str(ref)], must_pass=True)
        c_result = run([str(ref)], data=data)
        actual_c = (c_result.stdout, c_result.returncode)
        expect(actual_c == expected and not c_result.stderr, f"{name} C reference", (actual_c, expected, c_result.stderr))
        records.append(dict(case=name, group=group, method="independent C reference",
                            input=data, expected=expected, actual=actual_c))


def verify_ir(records):
    checks = [
        ("public", "factorial", (r"define i32 @sysy.fact\(i32 ", r"call i32 @sysy.fact\(i32 ", r"ret i32")),
        ("public", "float_array", (r"define float @sysy.sum\(ptr ", r"mul i64 %t\d+, 3", r"getelementptr float",
                                   r"call void @llvm.memset.p0.i64\(ptr align 4 %v\d+, i8 0, i64 24")),
        ("public", "conversion", (r"sitofp i32", r"fptosi float", r"fadd float")),
        ("self", "lazy_condition", (r"br i1 %t\d+, label %and.rhs.\d+, label %or.rhs.\d+",
                                    r"and.rhs.\d+:\n\s+%t\d+ = call i32 @sysy.mark\(i32 2,",
                                    r"or.rhs.\d+:\n\s+%t\d+ = call i32 @sysy.mark\(i32 3,")),
        ("ir-only", "official_abi_fixture", (r"fpext float .+ to double", r"call void \(ptr, \.\.\.\) @putf",
                                           r"call void @_sysy_starttime\(i32 2\)",
                                           r"call void @_sysy_stoptime\(i32 4\)")),
    ]
    for group, name, patterns in checks:
        path = BUILD / group / name / "module.ll"
        text = path.read_text()
        for pattern in patterns:
            expect(re.search(pattern, text) is not None, f"{name} structure", pattern)
        records.append(dict(case=name, group=group, method="IR structure assertions",
                            ir=str(path.relative_to(ROOT)), expected=len(patterns), actual=len(patterns)))


def main():
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("--clang", default="clang")
    command.add_argument("--cc", default="cc")
    args = command.parse_args()
    clang, cc = shlex.split(args.clang), shlex.split(args.cc)
    BUILD.mkdir(parents=True, exist_ok=True)
    records = []
    verify_stages(records)
    runtime = BUILD / "sylib-mini.o"
    fixture = BUILD / "runtime-abi-fixture.o"
    run(clang + ["-std=c11", "-c", str(COURSE / "sylib-mini.c"), "-o", str(runtime)], must_pass=True)
    run(clang + ["-std=c11", "-c", str(ROOT / "testbench/runtime_abi_fixture.c"), "-o", str(fixture)], must_pass=True)

    sample = COURSE / "testbench/testcases/student"
    for group, casefile, directory in (
        ("public", COURSE / "cases.json", sample),
        ("self", TESTS / "self/cases.json", TESTS / "self"),
        ("appendix", TESTS / "appendix/cases.json", TESTS / "appendix"),
    ):
        for case in json.loads(casefile.read_text()):
            name = case["name"]
            source = directory / f"{name}.sy"
            data = case["input"] if "input" in case else source.with_suffix(".in").read_text()
            stdout = case["stdout"] if "stdout" in case else source.with_suffix(".out").read_text()
            verify_program(records, name, group, source, data, (stdout, case["exit"]), clang, cc, runtime)

    for name, data, stdout, code, source in IR_ONLY:
        path = BUILD / f"{name}.sy"
        path.write_text(source)
        extra = [fixture] if name == "official_abi_fixture" else []
        verify_program(records, name, "ir-only", path, data, (stdout, code), clang, None, runtime, extra)

    verify_ir(records)
    write_report(records, clang, cc)


if __name__ == "__main__":
    main()
