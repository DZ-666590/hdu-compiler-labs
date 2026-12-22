"""SysY2022 lexical rules and source locations."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Position:
    line: int
    column: int


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    pos: Position


class CompileError(Exception):
    def __init__(self, code, pos, message):
        super().__init__(f"Error type {code} at Line {pos.line}: {message} (column {pos.column})")
        self.code = str(code)
        self.pos = pos


KEYWORDS = set("const int float void if else while break continue return".split())
IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
SPACE = re.compile(r"[ \t\r\n\v\f]+")
# A C-style preprocessing number groups malformed spellings such as 08 and 1e+.
NUMERIC_WORD = re.compile(r"(?:[0-9]|\.[0-9])(?:[eEpP][+-]|[A-Za-z_0-9.])*")
HEX_FLOAT = r"0[xX](?:[0-9a-fA-F]+(?:\.[0-9a-fA-F]*)?|\.[0-9a-fA-F]+)[pP][+-]?[0-9]+"
DEC_FLOAT = r"(?:(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|[0-9]+[eE][+-]?[0-9]+)"
FLOAT = re.compile(f"(?:{HEX_FLOAT}|{DEC_FLOAT})")
INTEGER = re.compile(r"0[xX][0-9a-fA-F]+|0[0-7]*|[1-9][0-9]*")
HEX_INTEGER = re.compile(r"0[xX][0-9a-fA-F]+")
OPERATOR = re.compile(r"<=|>=|==|!=|&&|\|\||[-+*/%<>=!;,(){}\[\]]")
STRING = re.compile(r'"(?:[^"\\\n]|\\[^\n])*"')


def lex(source):
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    tokens = []
    line, column, offset = 1, 1, 0

    def advance(end):
        nonlocal line, column, offset
        piece = source[offset:end]
        newlines = piece.count("\n")
        if newlines:
            line += newlines
            column = len(piece) - piece.rfind("\n")
        else:
            column += len(piece)
        offset = end

    while offset < len(source):
        pos = Position(line, column)
        if match := SPACE.match(source, offset):
            advance(match.end())
            continue
        if source.startswith("//", offset):
            end = source.find("\n", offset)
            advance(len(source) if end == -1 else end)
            continue
        if source.startswith("/*", offset):
            end = source.find("*/", offset + 2)
            if end == -1:
                raise CompileError("A", pos, "unterminated block comment")
            advance(end + 2)
            continue
        if match := IDENT.match(source, offset):
            word = match[0]
            kind = word if word in KEYWORDS else "IDENT"
        elif match := NUMERIC_WORD.match(source, offset):
            word = match[0]
            if FLOAT.fullmatch(word):
                kind = "FLOAT"
            elif INTEGER.fullmatch(word):
                kind = "INTEGER"
            elif hex_int := HEX_INTEGER.match(source, offset):
                # In 0x1e+2 the e is a hex digit and + is an operator.
                if len(hex_int[0]) >= len(word) or word[len(hex_int[0])] not in "+-":
                    raise CompileError("A", pos, f"invalid numeric literal {word!r}")
                match, word, kind = hex_int, hex_int[0], "INTEGER"
            else:
                raise CompileError("A", pos, f"invalid numeric literal {word!r}")
        elif match := OPERATOR.match(source, offset):
            word = kind = match[0]
        elif match := STRING.match(source, offset):
            word, kind = match[0], "STRING"
        else:
            message = "unterminated format string" if source[offset] == '"' else f"invalid character {source[offset]!r}"
            raise CompileError("A", pos, message)
        tokens.append(Token(kind, word, pos))
        advance(match.end())
    tokens.append(Token("EOF", "", Position(line, column)))
    return tokens
