"""Exact comparison of bounded closed expressions in one real quadratic field and exp.

Each expression is a finite sum of c*exp(a). Coefficients and exponents are pairs
of fractions representing elements of Q(sqrt(d)). Distinct algebraic exponents
have exponentials linearly independent over the algebraic numbers. This lets us
compare canonical sums exactly, including arbitrarily small exponential terms.
Unsupported forms are sent to review. No candidate text is executed.
"""

import math
import re
from fractions import Fraction


class Unsupported(ValueError):
    pass


ZERO = (Fraction(0), Fraction(0))
ONE = (Fraction(1), Fraction(0))


def constant(a, b=0):
    coeff = Fraction(a), Fraction(b)
    return {ZERO: coeff} if coeff != ZERO else {}


def pure(value):
    if value.keys() <= {ZERO}:
        return value.get(ZERO, ZERO)
    raise Unsupported('expected an algebraic constant')


def bounded(a, b):
    for value in (a, b):
        if max(value.numerator.bit_length(), value.denominator.bit_length()) > 4096:
            raise Unsupported('coefficient too large')
    return a, b


def add_field(x, y):
    return bounded(x[0] + y[0], x[1] + y[1])


def add(x, y):
    result = dict(x)
    for exponent, coeff in y.items():
        result[exponent] = add_field(result.get(exponent, ZERO), coeff)
        if result[exponent] == ZERO:
            del result[exponent]
    if len(result) > 48:
        raise Unsupported('expression too large')
    return result


class Field:
    def __init__(self):
        self.d = 0

    def multiply_coeff(self, x, y):
        a, b = x
        c, d = y
        return bounded(a * c + self.d * b * d, a * d + b * c)

    def multiply(self, x, y):
        result = {}
        for e, a in x.items():
            for f, b in y.items():
                exponent = add_field(e, f)
                result = add(result, {exponent: self.multiply_coeff(a, b)})
        return result

    def inverse(self, value):
        if len(value) != 1:
            raise Unsupported('division requires a single nonzero exponential term')
        (exponent, (a, b)), = value.items()
        norm = a * a - self.d * b * b
        if not norm:
            raise Unsupported('division by zero')
        return {(-exponent[0], -exponent[1]): bounded(a / norm, -b / norm)}

    def sqrt(self, value):
        a, b = pure(value)
        if b or a < 0:
            raise Unsupported('expected a nonnegative rational radicand')
        for d in (1, self.d):
            if d:
                squared = a / d
                root = Fraction(math.isqrt(squared.numerator), math.isqrt(squared.denominator))
                if root * root == squared:
                    return constant(root) if d == 1 else constant(0, root)
        if self.d:
            raise Unsupported('a second independent radical would be needed')
        n = a.numerator * a.denominator
        if n > 10_000_000:
            raise Unsupported('first radicand is too large')
        factor = 1
        for p in range(2, math.isqrt(n) + 1):
            while n % (p * p) == 0:
                n //= p * p
                factor *= p
        self.d = n
        return constant(0, Fraction(factor, a.denominator))

    def power(self, base, exponent):
        exponent = pure(exponent)
        if base == {ONE: ONE}:          # e raised to an algebraic constant
            return {exponent: ONE}
        n, radical = exponent
        if radical or n.denominator != 1 or abs(n) > 64:
            raise Unsupported('unsupported power')
        if n < 0:
            base = self.inverse(base)
        result = constant(1)
        for _ in range(abs(int(n))):
            result = self.multiply(result, base)
        return result


TOKEN = re.compile(r'\d+(?:\.\d+)?|sqrt|exp|frac|[eE()+*/^\-{}]')


def tokens(text):
    if len(text) > 2048:
        raise Unsupported('answer too long')
    s = text.strip().replace('−', '-').replace('×', '*').replace('·', '*').replace('√', 'sqrt')
    s = s.replace('**', '^')
    for old in (r'\(', r'\)', r'\[', r'\]', '$', r'\left', r'\right', r'\displaystyle',
                r'\textstyle', r'\!', r'\,', r'\;', r'\:', r'\quad', r'\boxed'):
        s = s.replace(old, '')
    for old, new in ((r'\cdot', '*'), (r'\times', '*'), (r'\mathrm{e}', 'e'),
                     (r'\operatorname{exp}', 'exp'), (r'\sqrt', 'sqrt'), (r'\exp', 'exp'),
                     (r'\dfrac', 'frac'), (r'\tfrac', 'frac'), (r'\frac', 'frac')):
        s = s.replace(old, new)
    # In TeX, \frac16 is a fraction with two one-character arguments.
    s = re.sub(r'frac\s*(\d)\s*(\d)(?!\d)', r'frac{\1}{\2}', s)
    s = re.sub(r'\s+', '', s).rstrip('.')
    result = TOKEN.findall(s)
    if not result or len(result) > 200 or ''.join(result) != s:
        raise Unsupported('unsupported notation')
    return result


class Parser:
    def __init__(self, text, field):
        self.t = tokens(text)
        self.i = 0
        self.f = field

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else ''

    def take(self):
        token = self.peek()
        if not token:
            raise Unsupported('incomplete expression')
        self.i += 1
        return token

    def sum(self):
        result = self.product()
        while self.peek() in ('+', '-'):
            op = self.take()
            term = self.product()
            result = add(result, term if op == '+' else self.f.multiply(constant(-1), term))
        return result

    def product(self):
        result = self.unary()
        while self.peek() and self.peek() not in ('+', '-', '}', ')'):
            op = self.take() if self.peek() in ('*','/') else '*'
            term = self.unary()
            result = self.f.multiply(result, self.f.inverse(term) if op == '/' else term)
        return result

    def unary(self):
        if self.peek() in ('+', '-'):
            sign = self.take()
            value = self.unary()
            return self.f.multiply(constant(-1), value) if sign == '-' else value
        value = self.atom()
        if self.peek() == '^':
            self.take()
            value = self.f.power(value, self.unary())
        return value

    def atom(self):
        token = self.take()
        if token in ('(', '{'):
            value = self.sum()
            if self.take() != {'(': ')', '{': '}'}[token]:
                raise Unsupported('unbalanced delimiter')
            return value
        if token in ('e', 'E'):
            return {ONE: ONE}
        if token == 'exp':
            return {pure(self.atom()): ONE}
        if token == 'sqrt':
            return self.f.sqrt(self.atom())
        if token == 'frac':
            numerator = self.atom()
            return self.f.multiply(numerator, self.f.inverse(self.atom()))
        if token[0].isdigit() and len(token) <= 128:
            return constant(Fraction(token))
        raise Unsupported('expected a number or supported function')

    def parse(self):
        result = self.sum()
        if self.peek():
            raise Unsupported('trailing input')
        return result


def equivalent(reference, candidate):
    field = Field()
    expected = Parser(reference, field).parse()
    return expected == Parser(candidate, field).parse()
