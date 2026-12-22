"""Bind names, validate types, and evaluate required constant expressions."""

import math
import re
from dataclasses import dataclass, field

from .lexer import CompileError
from .numbers import COMPARISONS, I32_MAX, I32_MIN, arithmetic, convert, float_literal, i32, integer_magnitude
from .parser import Decl, Function


@dataclass(frozen=True)
class Type:
    base: str
    dims: tuple = ()

    @property
    def numeric(self):
        return not self.dims and self.base in ("int", "float")

    def __str__(self):
        return self.base + "".join("[]" if n is None else f"[{n}]" for n in self.dims)


INT, FLOAT, VOID = Type("int"), Type("float"), Type("void")
INT_ARRAY, FLOAT_ARRAY = Type("int", (None,)), Type("float", (None,))

# Source signatures of the official interfaces. Timing calls gain a line number in IR.
BUILTINS = {
    "getint": (INT, ()), "getch": (INT, ()), "getfloat": (FLOAT, ()),
    "getarray": (INT, (INT_ARRAY,)), "getfarray": (INT, (FLOAT_ARRAY,)),
    "putint": (VOID, (INT,)), "putch": (VOID, (INT,)), "putfloat": (VOID, (FLOAT,)),
    "putarray": (VOID, (INT, INT_ARRAY)), "putfarray": (VOID, (INT, FLOAT_ARRAY)),
    "putf": (VOID, ()), "starttime": (VOID, ()), "stoptime": (VOID, ()),
}
VARARG_TYPE = {"d": INT, "c": INT, "f": FLOAT}
ESCAPES = {"a": 7, "b": 8, "f": 12, "n": 10, "r": 13, "t": 9, "v": 11,
           "\\": 92, '"': 34, "'": 39, "?": 63}


@dataclass
class Variable:
    name: str
    id: int
    type: Type
    const: bool
    storage: str
    constants: dict = field(default_factory=dict)
    explicit: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Signature:
    name: str
    result: Type
    params: tuple
    builtin: bool = False


@dataclass
class ExprInfo:
    type: Type
    variable: Variable = None
    callee: Signature = None
    number: object = None
    string: bytes = b""
    argument_types: tuple = ()


def require(test, code, token, message):
    if not test:
        raise CompileError(code, token.pos, message)


def decode_format(token):
    parts = re.findall(r"\\(?:x[0-9a-fA-F]+|[0-7]{1,3}|.)|[^\\]+", token.text[1:-1])
    value = bytearray()
    for part in parts:
        if not part.startswith("\\"):
            value.extend(part.encode("utf-8"))
            continue
        escape = part[1:]
        if escape in ESCAPES:
            byte = ESCAPES[escape]
        elif re.fullmatch(r"[0-7]{1,3}", escape):
            byte = int(escape, 8)
        elif re.fullmatch(r"x[0-9a-fA-F]+", escape):
            byte = int(escape[1:], 16)
        else:
            raise CompileError(9, token.pos, f"unsupported format-string escape {part!r}")
        require(0 < byte <= 255, 9, token, "format string escape must encode a nonzero byte")
        value.append(byte)
    require(0 not in value, 9, token, "format string cannot contain a null byte")
    raw = bytes(value)
    types = []
    cursor = 0
    while (cursor := raw.find(b"%", cursor)) != -1:
        specifier = raw[cursor + 1:cursor + 2]
        require(specifier in (b"%", b"d", b"c", b"f"), 9, token, "putf supports %d, %c, %f and %%")
        if specifier != b"%":
            types.append(VARARG_TYPE[specifier.decode("ascii")])
        cursor += 2
    return raw, tuple(types)


def flatten_initializer(init, dims):
    """Map explicitly initialized scalars to linear element indices."""
    if not dims:
        require(init.expr is not None, 12, init.token, "a scalar initializer requires one expression")
        return {0: init.expr}
    explicit = {}

    def visit(group, shape, base):
        require(group.expr is None, 12, group.token, "an array initializer requires braces")
        size = math.prod(shape)
        if not size:
            require(len(group.items) <= shape[0], 12, group.token, "too many array initializers")
            for item in group.items:
                require(len(shape) > 1, 12, item.token, "too many array initializers")
                visit(item, shape[1:], base)
            return
        cursor = 0
        for item in group.items:
            require(cursor < size, 12, item.token, "too many array initializers")
            if item.expr is not None:
                explicit[base + cursor] = item.expr
                cursor += 1
                continue
            for depth in range(1, len(shape)):
                stride = math.prod(shape[depth:])
                if cursor % stride == 0:
                    visit(item, shape[depth:], base + cursor)
                    cursor += stride
                    break
            else:
                raise CompileError(12, item.token.pos, "braces must initialize an aligned subarray")

    visit(init, dims, 0)
    return explicit


class Analysis:
    def __init__(self, program):
        self.program = program
        self.scopes = [{}]
        self.functions = {name: Signature(name, result, params, True)
                          for name, (result, params) in BUILTINS.items()}
        self.variables = []
        self.bindings = {}
        self.exprs = {}
        self.user_functions = []
        self.loop_depth = 0
        self.current_function = None
        for item in program.items:
            if isinstance(item, Function):
                self.function(item)
            else:
                self.declaration(item, "global")
        main = next((fn for fn in self.user_functions if fn.name == "main"), None)
        first = program.items[0]
        token = first.name if isinstance(first, Function) else first.definitions[0].name
        require(main is not None, 13, token, "expected an int main() definition")

    def find(self, name):
        return next((scope[name] for scope in reversed(self.scopes) if name in scope), None)

    def declare(self, definition, type_, const, storage):
        var = Variable(definition.name.text, len(self.variables), type_, const, storage)
        self.variables.append(var)
        self.bindings[id(definition)] = var
        self.scopes[-1][var.name] = var
        return var

    def check_name(self, token, function=False):
        name = token.text
        global_scope = len(self.scopes) == 1
        is_function = name in self.functions
        # Reserve the runtime names at file scope. Local identifiers may reuse them.
        require(name not in self.scopes[-1] and not (global_scope and is_function),
                4 if function else 2, token, f"redefined {'function' if function else 'variable'} {name!r}")

    def shape(self, definition):
        dims = []
        for expr in definition.dims:
            if expr is None:
                dims.append(None)
                continue
            type_ = self.expression(expr).type
            require(type_ == INT, 13, expr.token, "array dimension must have type int")
            value = self.constant(expr)
            require(value >= 0, 13, expr.token, "array dimension must be nonnegative")
            dims.append(value)
        # LLVM and the address calculation use byte offsets representable by signed i64.
        size = 1
        for n in reversed(dims):
            size *= n if n is not None else 1
            require(size <= (1 << 61) - 1, 13, definition.name, "array size exceeds target address range")
        return tuple(dims)

    def declaration(self, decl, storage):
        for definition in decl.definitions:
            self.check_name(definition.name)
            dims = self.shape(definition)
            target = Type(decl.base)
            explicit = flatten_initializer(definition.init, dims) if definition.init else {}
            constants = {}
            for index, expr in explicit.items():
                actual = self.expression(expr).type
                require(actual.numeric, 12, expr.token, "initializer requires a scalar numeric expression")
                require(not (dims and target == INT and actual == FLOAT), 12, expr.token,
                        "an int array initializer cannot use float elements")
                if decl.const or storage == "global":
                    try:
                        constants[index] = convert(self.constant(expr), actual.base, target.base)
                    except ValueError as exc:
                        raise CompileError(13, expr.token.pos, str(exc)) from exc
            var = self.declare(definition, Type(target.base, dims), decl.const, storage)
            var.explicit, var.constants = explicit, constants

    def function(self, node):
        name = node.name.text
        self.check_name(node.name, function=True)
        self.scopes.append({})
        params = []
        for param in node.params:
            definition = param.definition
            self.check_name(definition.name)
            type_ = Type(param.base, self.shape(definition))
            self.declare(definition, type_, False, "parameter")
            params.append(type_)
        result = Type(node.base)
        require(name != "main" or (result == INT and not params), 13, node.name, "entry point must be int main()")
        sig = Signature(name, result, tuple(params))
        self.functions[name] = sig
        self.user_functions.append(sig)
        self.current_function = sig
        # Function parameters and the outermost function body share one scope.
        self.block(node.body, nested=False)
        self.scopes.pop()

    def block(self, stmt, nested=True):
        if nested:
            self.scopes.append({})
        for item in stmt.items:
            if isinstance(item, Decl):
                self.declaration(item, "local")
            else:
                self.statement(item)
        if nested:
            self.scopes.pop()

    def statement(self, stmt):
        items = stmt.items
        kind = stmt.kind
        if kind == "block":
            self.block(stmt)
        elif kind == "assign":
            lhs, rhs = items
            target, value = self.expression(lhs), self.expression(rhs)
            require(target.type.numeric and value.type.numeric, 12, stmt.token, "assignment requires scalar values")
            require(not target.variable.const, 13, lhs.token, f"cannot modify const {lhs.token.text!r}")
        elif kind == "expr":
            info = self.expression(items[0])
            require(not info.type.dims, 12, stmt.token, "array address is only valid as an array argument")
        elif kind in ("if", "while"):
            cond = self.expression(items[0])
            require(cond.type.numeric, 11, items[0].token, "condition requires a scalar numeric expression")
            self.loop_depth += kind == "while"
            for branch in items[1:]:
                self.statement(branch)
            self.loop_depth -= kind == "while"
        elif kind in ("break", "continue"):
            require(self.loop_depth > 0, 13, stmt.token, f"{kind} used outside a loop")
        elif kind == "return":
            result = self.current_function.result
            if result == VOID:
                require(not items, 10, stmt.token, "void function cannot return a value")
            else:
                require(bool(items), 10, stmt.token, "non-void function must return a value")
                actual = self.expression(items[0]).type
                require(actual.numeric, 10, items[0].token, "return value must be a scalar number")

    def expression(self, expr):
        token, args = expr.token, expr.args
        if expr.kind == "group":
            info = self.expression(args[0])
        elif expr.kind == "number":
            info = self.number(expr)
        elif expr.kind == "lval":
            var = self.find(token.text)
            if var is None:
                if token.text in self.functions:
                    raise CompileError(6, token.pos, f"function {token.text!r} used as a variable")
                raise CompileError(1, token.pos, f"undefined variable {token.text!r}")
            require(len(args) <= len(var.type.dims), 8, token, f"too many indices for {var.name!r}")
            for index in args:
                require(self.expression(index).type == INT, 7, index.token, "array index must have type int")
            info = ExprInfo(Type(var.type.base, var.type.dims[len(args):]), variable=var)
        elif expr.kind == "call":
            info = self.call(expr)
        else:
            # -2147483648 is representable even though its positive decimal magnitude is not.
            if expr.kind == "unary" and token.text == "-" and self.int_min_magnitude(args[0]):
                self.exprs[id(args[0])] = ExprInfo(INT, number=I32_MIN)
                info = ExprInfo(INT, number=I32_MIN)
            else:
                types = [self.expression(arg).type for arg in args]
                require(all(type_.numeric for type_ in types), 11, token, "operator requires scalar numeric operands")
                op = token.text
                require(op != "%" or all(type_ == INT for type_ in types), 11, token, "'%' requires int operands")
                force_int = op in COMPARISONS or op in ("!", "&&", "||")
                info = ExprInfo(INT if force_int or FLOAT not in types else FLOAT)
        self.exprs[id(expr)] = info
        return info

    @staticmethod
    def int_min_magnitude(expr):
        return expr.kind == "number" and expr.token.kind == "INTEGER" and expr.token.text == "2147483648"

    @staticmethod
    def number(expr):
        token = expr.token
        if token.kind == "INTEGER":
            try:
                value = integer_magnitude(token.text)
            except ValueError as exc:
                raise CompileError(13, token.pos, "integer literal outside int32 range") from exc
            bound = (1 << 32) - 1 if token.text.startswith("0") else I32_MAX
            require(value <= bound, 13, token, "integer literal outside int32 range")
            return ExprInfo(INT, number=i32(value))
        try:
            value = float_literal(token.text)
        except (ArithmeticError, ValueError) as exc:
            raise CompileError(13, token.pos, "floating literal outside binary32 range") from exc
        require(math.isfinite(value), 13, token, "floating literal outside binary32 range")
        return ExprInfo(FLOAT, number=value)

    def call(self, expr):
        token, args = expr.token, expr.args
        name = token.text
        sig = self.functions.get(name)
        if sig is None:
            require(self.find(name) is None, 5, token, f"variable {name!r} is not callable")
            raise CompileError(3, token.pos, f"undefined function {name!r}")
        formal = sig.params
        if sig.builtin and name == "putf":
            require(bool(args) and args[0].kind == "string", 9, token, "putf requires a literal format string")
            raw, formal = decode_format(args[0].token)
            self.exprs[id(args[0])] = ExprInfo(Type("string"), string=raw)
            args = args[1:]
        require(len(formal) == len(args), 9, token, f"{name!r} expects {len(formal)} value argument(s), got {len(args)}")
        for index, (wanted, arg) in enumerate(zip(formal, args), 1):
            actual = self.expression(arg)
            if wanted.dims and actual.type.dims:
                expected_type = Type(actual.type.base, (None, *actual.type.dims[1:]))
            else:
                expected_type = actual.type
            require(expected_type == wanted, 9, arg.token,
                    f"{name!r} argument {index}: expected {wanted}, got {actual.type}")
            if sig.builtin and name in ("getarray", "getfarray"):
                require(not actual.variable.const, 13, arg.token, "input cannot write to a const array")
        return ExprInfo(sig.result, callee=sig, argument_types=formal)

    def constant(self, expr):
        info = self.exprs[id(expr)]
        token, args = expr.token, expr.args
        if info.number is not None:
            return info.number
        if expr.kind == "group":
            return self.constant(args[0])
        if expr.kind == "lval" and info.variable.const and info.type.numeric:
            offset = 0
            for arg, width in zip(args, info.variable.type.dims):
                index = self.constant(arg)
                require(0 <= index < width, 13, arg.token, "constant array index out of bounds")
                offset = offset * width + index
            return info.variable.constants.get(offset, 0.0 if info.type == FLOAT else 0)
        if expr.kind == "unary":
            value = self.constant(args[0])
            if token.text == "+":
                return value
            return -value if info.type == FLOAT else i32(-value)
        if expr.kind == "binary":
            left, right = (convert(self.constant(arg), self.exprs[id(arg)].type.base, info.type.base)
                           for arg in args)
            try:
                return arithmetic(token.text, left, right, info.type == FLOAT)
            except ValueError as exc:
                raise CompileError(13, token.pos, str(exc)) from exc
        raise CompileError(13, token.pos, "expected a compile-time constant expression")
