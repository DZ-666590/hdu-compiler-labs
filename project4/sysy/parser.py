"""Recursive descent, with a precedence table for Exp and Cond."""

from dataclasses import dataclass, field
from typing import Optional

from .lexer import CompileError, Token


@dataclass
class Expr:
    kind: str
    token: Token
    args: list = field(default_factory=list)


@dataclass
class Init:
    token: Token
    expr: Optional[Expr] = None
    items: list = field(default_factory=list)


@dataclass
class Definition:
    name: Token
    dims: list
    init: Optional[Init] = None


@dataclass
class Decl:
    base: str
    const: bool
    definitions: list


@dataclass
class Param:
    base: str
    definition: Definition


@dataclass
class Stmt:
    kind: str
    token: Token
    items: list = field(default_factory=list)


@dataclass
class Function:
    base: str
    name: Token
    params: list
    body: Stmt


@dataclass
class Program:
    items: list


ARITH = {"+": 5, "-": 5, "*": 6, "/": 6, "%": 6}
CONDITION = {**ARITH, "||": 1, "&&": 2, "==": 3, "!=": 3,
             "<": 4, ">": 4, "<=": 4, ">=": 4}


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.index = 0

    @property
    def current(self):
        return self.tokens[self.index]

    def take(self, *kinds):
        if self.current.kind in kinds:
            token = self.current
            self.index += 1
            return token
        return None

    def expect(self, *kinds):
        token = self.take(*kinds)
        if token is None:
            expected = " or ".join(repr(kind) for kind in kinds)
            self.error(f"expected {expected}, found {self.current.text!r}" if self.current.text
                       else f"expected {expected}, found end of input")
        return token

    def error(self, message, token=None):
        raise CompileError("B", (token or self.current).pos, message)

    def comma_list(self, parse_item):
        items = [parse_item()]
        while self.take(","):
            items.append(parse_item())
        return items

    def program(self):
        items = []
        while self.current.kind != "EOF":
            const = bool(self.take("const"))
            types = ("int", "float") if const else ("int", "float", "void")
            base = self.expect(*types)
            name = self.expect("IDENT")
            if not const and self.take("("):
                params = [] if self.current.kind == ")" else self.comma_list(self.parameter)
                self.expect(")")
                items.append(Function(base.kind, name, params, self.block()))
            else:
                if base.kind == "void":
                    self.error("an object must have type int or float", base)
                items.append(self.declaration(base.kind, const, name))
        if not items:
            self.error("expected a declaration or function definition")
        return Program(items)

    def dimensions(self):
        dims = []
        while self.take("["):
            dims.append(self.expression())
            self.expect("]")
        return dims

    def parameter(self):
        base = self.expect("int", "float").kind
        name = self.expect("IDENT")
        dims = []
        if self.take("["):
            self.expect("]")
            dims = [None, *self.dimensions()]
        return Param(base, Definition(name, dims))

    def declaration(self, base, const, name):
        definitions = []
        while True:
            dims = self.dimensions()
            init = None
            if const:
                self.expect("=")
                init = self.initializer()
            elif self.take("="):
                init = self.initializer()
            definitions.append(Definition(name, dims, init))
            if not self.take(","):
                break
            name = self.expect("IDENT")
        self.expect(";")
        return Decl(base, const, definitions)

    def initializer(self):
        brace = self.take("{")
        if brace:
            items = [] if self.current.kind == "}" else self.comma_list(self.initializer)
            self.expect("}")
            return Init(brace, items=items)
        expr = self.expression()
        return Init(expr.token, expr)

    def block(self):
        brace = self.expect("{")
        items = []
        while self.current.kind not in ("}", "EOF"):
            if self.current.kind in ("const", "int", "float"):
                const = bool(self.take("const"))
                base = self.expect("int", "float").kind
                items.append(self.declaration(base, const, self.expect("IDENT")))
            else:
                items.append(self.statement())
        self.expect("}")
        return Stmt("block", brace, items)

    def statement(self):
        if self.current.kind == "{":
            return self.block()
        if token := self.take("if", "while"):
            self.expect("(")
            cond = self.expression(in_cond=True, operators=CONDITION)
            self.expect(")")
            items = [cond, self.statement()]
            if token.kind == "if" and self.take("else"):
                items.append(self.statement())
            return Stmt(token.kind, token, items)
        if token := self.take("break", "continue", "return"):
            items = []
            if token.kind == "return" and self.current.kind != ";":
                items.append(self.expression())
            self.expect(";")
            return Stmt(token.kind, token, items)
        if token := self.take(";"):
            return Stmt("empty", token)
        expr = self.expression()
        if equals := self.take("="):
            if expr.kind != "lval":
                self.error("assignment requires an unparenthesized lvalue", equals)
            result = Stmt("assign", equals, [expr, self.expression()])
        else:
            result = Stmt("expr", expr.token, [expr])
        self.expect(";")
        return result

    def expression(self, minimum=1, in_cond=False, operators=ARITH):
        left = self.unary(in_cond)
        while (rank := operators.get(self.current.kind, 0)) >= minimum:
            op = self.current
            self.index += 1
            right = self.expression(rank + 1, in_cond, operators)
            left = Expr("binary", op, [left, right])
        return left

    def unary(self, in_cond):
        if op := self.take("+", "-", "!"):
            if op.kind == "!" and not in_cond:
                self.error("'!' is restricted to Cond", op)
            return Expr("unary", op, [self.unary(in_cond)])
        if paren := self.take("("):
            inner = self.expression(in_cond=in_cond)
            self.expect(")")
            return Expr("group", paren, [inner])
        if number := self.take("INTEGER", "FLOAT"):
            return Expr("number", number)
        ident = self.expect("IDENT", "INTEGER", "FLOAT", "(")
        if self.take("("):
            args = []
            if ident.text == "putf" and (fmt := self.take("STRING")):
                args.append(Expr("string", fmt))
                if self.take(","):
                    args.extend(self.comma_list(self.expression))
            elif self.current.kind != ")":
                args = self.comma_list(self.expression)
            self.expect(")")
            return Expr("call", ident, args)
        return Expr("lval", ident, self.dimensions())
