"""Lower checked SysY syntax to LLVM IR with opaque pointers."""

import math
import struct

from .numbers import COMPARISONS
from .parser import Decl, Function
from .semantic import FLOAT, INT, VOID, Type


BASE = {"int": "i32", "float": "float", "void": "void"}
INTEGER_OPS = {"+": "add", "-": "sub", "*": "mul", "/": "sdiv", "%": "srem"}
FLOAT_OPS = {"+": "fadd", "-": "fsub", "*": "fmul", "/": "fdiv"}
INTEGER_PRED = {"==": "eq", "!=": "ne", "<": "slt", ">": "sgt", "<=": "sle", ">=": "sge"}
FLOAT_PRED = {"==": "oeq", "!=": "une", "<": "olt", ">": "ogt", "<=": "ole", ">=": "oge"}
TIMERS = {"starttime": "_sysy_starttime", "stoptime": "_sysy_stoptime"}


def llvm_type(type_):
    return "ptr" if type_.dims else BASE[type_.base]


def literal(value, base):
    if base == "float":
        # LLVM hex syntax for float uses the exact binary64 encoding of a binary32 value.
        return "0x" + struct.pack(">d", value).hex().upper()
    return str(value)


def zero_bits(value):
    return value == 0 and math.copysign(1, value) > 0


def symbol(variable):
    return f"@g.{variable.name}" if variable.storage == "global" else f"%v{variable.id}"


def function_name(sig):
    if sig.builtin:
        return TIMERS.get(sig.name, sig.name)
    return "main" if sig.name == "main" else f"sysy.{sig.name}"


def llvm_global(var):
    base = BASE[var.type.base]
    prefix = f"{symbol(var)} = internal {'constant' if var.const else 'global'}"
    if not var.type.dims:
        init = literal(var.constants.get(0, 0), var.type.base)
        return f"{prefix} {base} {init}, align 4"

    size = math.prod(var.type.dims)
    nonzero = {index: value for index, value in var.constants.items() if not zero_bits(value)}
    if not nonzero:
        return f"{prefix} [{size} x {base}] zeroinitializer, align 4"

    # Emit consecutive explicit scalars as one array field and large holes as zero fields.
    # Every field has alignment 4 and size a multiple of 4, so the layout is contiguous.
    runs = []
    cursor = 0
    chunk = []
    for index, value in sorted(nonzero.items()):
        if index != cursor:
            if chunk:
                runs.append((len(chunk), chunk))
                chunk = []
            runs.append((index - cursor, []))
        chunk.append(value)
        cursor = index + 1
    if chunk:
        runs.append((len(chunk), chunk))
    if cursor < size:
        runs.append((size - cursor, []))

    types, values = [], []
    for length, chunk in runs:
        type_ = f"[{length} x {base}]"
        content = ("[" + ", ".join(f"{base} {literal(value, var.type.base)}" for value in chunk) + "]"
                   if chunk else "zeroinitializer")
        types.append(type_)
        values.append(f"{type_} {content}")
    if len(runs) == 1:
        return f"{prefix} {values[0]}, align 4"
    return f"{prefix} {{ {', '.join(types)} }} {{ {', '.join(values)} }}, align 4"


class Module:
    def __init__(self, analysis):
        self.analysis = analysis
        self.strings = {}
        self.intrinsics = set()
        self.runtime = {}

    def string(self, data):
        if data not in self.strings:
            self.strings[data] = f"@.str.{len(self.strings)}"
        return self.strings[data]

    def runtime_declaration(self, sig):
        name = sig.name
        if name == "putf":
            params = "ptr, ..."
        elif name in TIMERS:
            params = "i32"
        else:
            params = ", ".join(map(llvm_type, sig.params))
        self.runtime[name] = f"declare {llvm_type(sig.result)} @{function_name(sig)}({params})"

    def render(self):
        functions = [Emitter(self, node).render() for node in self.analysis.program.items
                     if isinstance(node, Function)]
        data = [llvm_global(var) for var in self.analysis.variables if var.storage == "global"]
        for value, name in self.strings.items():
            encoded = "".join("\\" + f"{byte:02X}" for byte in value + b"\0")
            data.append(f'{name} = private unnamed_addr constant [{len(value) + 1} x i8] c"{encoded}", align 1')
        declarations = list(self.runtime.values())
        if "memset" in self.intrinsics:
            declarations.append("declare void @llvm.memset.p0.i64(ptr, i8, i64, i1)")
        sections = ["; SysY2022 LLVM IR", "\n".join(data), "\n".join(declarations), *functions]
        return "\n\n".join(section for section in sections if section) + "\n"


class Emitter:
    def __init__(self, module, node):
        self.module = module
        self.analysis = module.analysis
        self.node = node
        self.signature = self.analysis.functions[node.name.text]
        self.slots = []
        self.blocks = []
        self.temp_id = 0
        self.label_id = 0
        self.loops = []
        self.begin("entry")

    def label(self, prefix):
        self.label_id += 1
        return f"{prefix}.{self.label_id}"

    def begin(self, label):
        self.blocks.append((label, []))
        self.open = True

    def emit(self, text):
        self.blocks[-1][1].append("  " + text)

    def end(self, text):
        self.emit(text)
        self.open = False

    def jump(self, label):
        self.end(f"br label %{label}")

    def temp(self, instruction):
        self.temp_id += 1
        name = f"%t{self.temp_id}"
        self.emit(f"{name} = {instruction}")
        return name

    def allocate(self, var):
        base = BASE[var.type.base]
        pointee = f"[{math.prod(var.type.dims)} x {base}]" if var.type.dims else base
        self.slots.append(f"  {symbol(var)} = alloca {pointee}, align 4")

    def render(self):
        params = []
        for i, param in enumerate(self.node.params):
            var = self.analysis.bindings[id(param.definition)]
            type_ = llvm_type(var.type)
            if var.type.dims:
                params.append(f"{type_} {symbol(var)}")
            else:
                params.append(f"{type_} %arg{i}")
                self.allocate(var)
                self.emit(f"store {type_} %arg{i}, ptr {symbol(var)}, align 4")
        self.statement(self.node.body)
        if self.open:
            self.end("ret void" if self.signature.result == VOID else "unreachable")
        self.blocks[0][1][:0] = self.slots
        signature = f"define {llvm_type(self.signature.result)} @{function_name(self.signature)}({', '.join(params)}) {{"
        body = "\n".join("\n".join([name + ":", *code]) for name, code in self.blocks)
        return f"{signature}\n{body}\n}}"

    def gep(self, ptr, base, offset):
        return self.temp(f"getelementptr {BASE[base]}, ptr {ptr}, i64 {offset}")

    def address(self, expr):
        var = self.analysis.exprs[id(expr)].variable
        ptr = symbol(var)
        for index, arg in enumerate(expr.args):
            value = self.expression(arg)
            step = math.prod(var.type.dims[index + 1:])
            offset = self.temp(f"sext i32 {value} to i64")
            if step != 1:
                offset = self.temp(f"mul i64 {offset}, {step}")
            ptr = self.gep(ptr, var.type.base, offset)
        return ptr

    def cast(self, value, source, target):
        if source == target:
            return value
        if target == FLOAT:
            return self.temp(f"sitofp i32 {value} to float")
        return self.temp(f"fptosi float {value} to i32")

    def numeric_truth(self, value, type_):
        if type_ == FLOAT:
            return self.temp(f"fcmp une float {value}, 0x0000000000000000")
        return self.temp(f"icmp ne i32 {value}, 0")

    def expression(self, expr):
        info = self.analysis.exprs[id(expr)]
        args, kind, op = expr.args, expr.kind, expr.token.text
        if info.number is not None:
            return literal(info.number, info.type.base)
        if kind == "group":
            return self.expression(args[0])
        if kind == "lval":
            ptr = self.address(expr)
            if info.type.dims:
                return ptr
            return self.temp(f"load {llvm_type(info.type)}, ptr {ptr}, align 4")
        if kind == "call":
            return self.call(expr, info)
        if kind == "unary":
            value = self.expression(args[0])
            if op == "+":
                return value
            if op == "!":
                arg_type = self.analysis.exprs[id(args[0])].type
                test = self.numeric_truth(value, arg_type)
                inverted = self.temp(f"xor i1 {test}, true")
                return self.temp(f"zext i1 {inverted} to i32")
            return self.temp(f"fneg float {value}" if info.type == FLOAT else f"sub i32 0, {value}")

        left_type, right_type = (self.analysis.exprs[id(arg)].type for arg in args)
        base = FLOAT if FLOAT in (left_type, right_type) else INT
        lhs = self.cast(self.expression(args[0]), left_type, base)
        rhs = self.cast(self.expression(args[1]), right_type, base)
        type_ = llvm_type(base)
        if op in COMPARISONS:
            instruction = "fcmp " + FLOAT_PRED[op] if base == FLOAT else "icmp " + INTEGER_PRED[op]
            comparison = self.temp(f"{instruction} {type_} {lhs}, {rhs}")
            return self.temp(f"zext i1 {comparison} to i32")
        instruction = (FLOAT_OPS if base == FLOAT else INTEGER_OPS)[op]
        return self.temp(f"{instruction} {type_} {lhs}, {rhs}")

    def call(self, expr, info):
        sig = info.callee
        if sig.builtin:
            self.module.runtime_declaration(sig)
        args = []
        variadic = sig.builtin and sig.name == "putf"
        if variadic:
            string = self.analysis.exprs[id(expr.args[0])].string
            args.append(f"ptr {self.module.string(string)}")
        for wanted, arg in zip(info.argument_types, expr.args[1:] if variadic else expr.args):
            value = self.expression(arg)
            type_ = llvm_type(wanted)
            if variadic and wanted == FLOAT:
                value = self.temp(f"fpext float {value} to double")
                type_ = "double"
            args.append(f"{type_} {value}")
        if sig.builtin and sig.name in TIMERS:
            args.append(f"i32 {expr.token.pos.line}")
        prototype = " (ptr, ...)" if variadic else ""
        instruction = f"call {llvm_type(info.type)}{prototype} @{function_name(sig)}({', '.join(args)})"
        if info.type == VOID:
            self.emit(instruction)
            return None
        return self.temp(instruction)

    def condition(self, expr, yes, no):
        op = expr.token.text
        if expr.kind == "binary" and op in ("&&", "||"):
            rhs = self.label("and.rhs" if op == "&&" else "or.rhs")
            lhs_yes, lhs_no = (rhs, no) if op == "&&" else (yes, rhs)
            self.condition(expr.args[0], lhs_yes, lhs_no)
            self.begin(rhs)
            self.condition(expr.args[1], yes, no)
        elif expr.kind == "unary" and op == "!":
            self.condition(expr.args[0], no, yes)
        else:
            test = self.numeric_truth(self.expression(expr), self.analysis.exprs[id(expr)].type)
            self.end(f"br i1 {test}, label %{yes}, label %{no}")

    def declaration(self, decl):
        for definition in decl.definitions:
            var = self.analysis.bindings[id(definition)]
            self.allocate(var)
            if definition.init is None:
                continue
            size = math.prod(var.type.dims)
            ptr = symbol(var)
            if var.type.dims and len(var.explicit) != size:
                self.module.intrinsics.add("memset")
                self.emit(f"call void @llvm.memset.p0.i64(ptr align 4 {ptr}, i8 0, i64 {size * 4}, i1 false)")
            target = Type(var.type.base)
            for index, expr in var.explicit.items():
                if var.const:
                    value = literal(var.constants[index], var.type.base)
                else:
                    value = self.cast(self.expression(expr), self.analysis.exprs[id(expr)].type, target)
                dest = self.gep(ptr, var.type.base, index) if var.type.dims else ptr
                self.emit(f"store {llvm_type(target)} {value}, ptr {dest}, align 4")

    def statement(self, stmt):
        kind, items = stmt.kind, stmt.items
        if kind == "block":
            for item in items:
                if not self.open:
                    break
                if isinstance(item, Decl):
                    self.declaration(item)
                else:
                    self.statement(item)
        elif kind == "expr":
            self.expression(items[0])
        elif kind == "assign":
            lhs, rhs = items
            ptr = self.address(lhs)
            target, source = (self.analysis.exprs[id(expr)].type for expr in (lhs, rhs))
            value = self.cast(self.expression(rhs), source, target)
            self.emit(f"store {llvm_type(target)} {value}, ptr {ptr}, align 4")
        elif kind == "return":
            if items:
                expr = items[0]
                target = self.signature.result
                value = self.cast(self.expression(expr), self.analysis.exprs[id(expr)].type, target)
                self.end(f"ret {llvm_type(target)} {value}")
            else:
                self.end("ret void")
        elif kind == "if":
            self.if_statement(items)
        elif kind == "while":
            check, body, end = (self.label(name) for name in ("while.cond", "while.body", "while.end"))
            self.jump(check)
            self.begin(check)
            self.condition(items[0], body, end)
            self.begin(body)
            self.loops.append((check, end))
            self.statement(items[1])
            self.loops.pop()
            if self.open:
                self.jump(check)
            self.begin(end)
        elif kind in ("break", "continue"):
            check, end = self.loops[-1]
            self.jump(end if kind == "break" else check)

    def if_statement(self, items):
        yes = self.label("if.then")
        end = self.label("if.end")
        no = self.label("if.else") if len(items) == 3 else end
        self.condition(items[0], yes, no)
        self.begin(yes)
        self.statement(items[1])
        needs_end = self.open or no == end
        if self.open:
            self.jump(end)
        if no != end:
            self.begin(no)
            self.statement(items[2])
            if self.open:
                needs_end = True
                self.jump(end)
        if needs_end:
            self.begin(end)
