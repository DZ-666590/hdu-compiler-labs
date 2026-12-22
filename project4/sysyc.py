#!/usr/bin/env python3
"""Compile a SysY2022 translation unit or inspect an intermediate stage."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from sysy.lexer import CompileError, lex
from sysy.llvm import Module
from sysy.parser import Parser
from sysy.semantic import Analysis


def json_text(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def compile_source(source, stage):
    tokens = lex(source)
    if stage == "tokens":
        return json_text([asdict(token) for token in tokens])
    program = Parser(tokens).program()
    if stage == "ast":
        return json_text(asdict(program))
    analysis = Analysis(program)
    if stage == "check":
        symbols = [{"id": var.id, "name": var.name, "type": str(var.type),
                    "const": var.const, "storage": var.storage}
                   for var in analysis.variables]
        signatures = [{"name": sig.name, "result": str(sig.result),
                       "params": [str(param) for param in sig.params]}
                      for sig in analysis.user_functions]
        return json_text({"ok": True, "variables": symbols, "functions": signatures})
    return Module(analysis).render()


def write_output(path, text):
    # Publish only a complete successful result. An existing output survives a failed compilation.
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(text)
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="UTF-8 SysY source file")
    parser.add_argument("--emit", choices=("tokens", "ast", "check", "llvm"), default="llvm")
    parser.add_argument("-o", "--output", type=Path, help="write successful output to this file")
    args = parser.parse_args(argv)
    try:
        if args.output is not None and (args.source.resolve() == args.output.resolve() or
                (args.output.exists() and args.source.exists() and args.source.samefile(args.output))):
            raise OSError("source and output must be different files")
        text = compile_source(args.source.read_text(encoding="utf-8"), args.emit)
        if args.output is None:
            sys.stdout.write(text)
        else:
            write_output(args.output, text)
    except CompileError as exc:
        print(exc, file=sys.stderr)
        return 1
    except (OSError, UnicodeError, RecursionError) as exc:
        print(f"sysyc: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
