"""Fixed-width literals and arithmetic for compile-time SysY expressions."""

import math
import re
import struct
from decimal import Decimal
from fractions import Fraction


I32_MIN = -(1 << 31)
I32_MAX = (1 << 31) - 1


def i32(value):
    return (value - I32_MIN) % (1 << 32) + I32_MIN


def f32(value):
    try:
        return struct.unpack(">f", struct.pack(">f", value))[0]
    except OverflowError:
        return math.copysign(math.inf, value)


def round_binary32(value):
    """Round a nonnegative rational to binary32, ties to even."""
    if not value:
        return 0.0
    numerator, denominator = value.numerator, value.denominator
    exponent = numerator.bit_length() - denominator.bit_length()
    if (Fraction(2) ** exponent) > value:
        exponent -= 1
    if exponent > 127:
        return math.inf
    step = max(-149, exponent - 23)
    significand = round(value / (Fraction(2) ** step))
    return f32(math.ldexp(significand, step))


def integer_magnitude(text):
    if text.lower().startswith("0x"):
        return int(text[2:], 16)
    return int(text, 8 if text.startswith("0") else 10)


def float_literal(text):
    if text.lower().startswith("0x"):
        mantissa, exponent = re.split("[pP]", text[2:])
        whole, _, tail = mantissa.partition(".")
        bits = int(whole + tail, 16)
        if not bits:
            return 0.0
        power = int(exponent) - 4 * len(tail)
        top_bit = bits.bit_length() - 1 + power
        if top_bit > 127:
            return math.inf
        if top_bit < -150:
            return 0.0
        rational = bits * Fraction(2) ** power
    else:
        decimal = Decimal(text)
        if not decimal or decimal.adjusted() < -46:
            return 0.0
        if decimal.adjusted() > 38:
            return math.inf
        rational = Fraction(decimal)
    return round_binary32(rational)


def convert(value, source, target):
    if source == target:
        return value
    if target == "float":
        return f32(value)
    if not math.isfinite(value) or not I32_MIN <= math.trunc(value) <= I32_MAX:
        raise ValueError("constant is outside the int32 conversion range")
    return math.trunc(value)


COMPARISONS = {"<", ">", "<=", ">=", "==", "!="}


def arithmetic(op, left, right, floating):
    if op == "+":
        result = left + right
    elif op == "-":
        result = left - right
    elif op == "*":
        result = left * right
    elif floating:
        if right == 0:
            if left == 0 or math.isnan(left):
                return math.nan
            return math.copysign(math.inf, math.copysign(1, left) * math.copysign(1, right))
        if math.isfinite(left) and math.isfinite(right) and left:
            magnitude = round_binary32(Fraction(abs(left)) / Fraction(abs(right)))
            return math.copysign(magnitude, math.copysign(1, left) * math.copysign(1, right))
        return f32(left / right)
    else:
        if not right or (left == I32_MIN and right == -1):
            raise ValueError("undefined int32 division or remainder in constant expression")
        quotient = abs(left) // abs(right)
        if (left < 0) != (right < 0):
            quotient = -quotient
        result = quotient if op == "/" else left - quotient * right
    return f32(result) if floating else i32(result)
