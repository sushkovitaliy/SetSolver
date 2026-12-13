import re
from dataclasses import dataclass
from typing import List, Union


@dataclass(frozen=True)
class SetVar:
    name: str


@dataclass(frozen=True)
class ConstSet:
    kind: str  # 'EMPTY' или 'UNIVERSE'


@dataclass(frozen=True)
class BinOp:
    op: str  # 'INTERSECT', 'UNION', 'DIFF'
    left: 'ExprNode'
    right: 'ExprNode'


ExprNode = Union[SetVar, ConstSet, BinOp]


class ParserError(Exception):
    pass


class SetExpressionParser:
    TOKEN_SPEC = [
        ('SKIP',      r'[ \t\r\n]+'),
        ('LPAREN',    r'\('),
        ('RPAREN',    r'\)'),
        ('INTERSECT', r'∩|&'),
        ('UNION',     r'∪|\|'),
        ('DIFF',      r'\\|-'),
        ('EMPTY',     r'∅|EMPTY'),
        ('UNIVERSE',  r'Ω|UNIVERSE'),
        ('IDENT',     r'[A-Za-zА-Яа-яЁё_][A-Za-zА-Яа-яЁё0-9_]*'),
        ('MISMATCH',  r'.'),
    ]

    def __init__(self):
        self._regex = re.compile(
            '|'.join(f'(?P<{name}>{pattern})' for name, pattern in self.TOKEN_SPEC)
        )

    def tokenize(self, text: str) -> List[tuple]:
        tokens = []
        for match in self._regex.finditer(text):
            kind = match.lastgroup
            value = match.group()
            if kind == 'SKIP':
                continue
            if kind == 'MISMATCH':
                raise ParserError(f"Недопустимый символ в выражении: '{value}'")
            tokens.append((kind, value))
        return tokens

    def parse(self, text: str) -> ExprNode:
        tokens = self.tokenize(text)
        if not tokens:
            raise ParserError("Выражение не может быть пустым.")
        self._tokens = tokens
        self._pos = 0
        node = self._parse_union()
        if self._pos < len(self._tokens):
            raise ParserError(f"Неожиданный токен: '{self._tokens[self._pos][1]}'")
        return node

    def _peek(self):
        return self._tokens[self._pos] if self._pos < len(self._tokens) else None

    def _consume(self):
        tok = self._tokens[self._pos]
        self._pos += 1
        return tok

    # Низший приоритет: объединение (∪)
    def _parse_union(self) -> ExprNode:
        node = self._parse_intersect()
        while self._peek() and self._peek()[0] == 'UNION':
            self._consume()
            right = self._parse_intersect()
            node = BinOp('UNION', node, right)
        return node

    # Средний приоритет: пересечение (∩)
    def _parse_intersect(self) -> ExprNode:
        node = self._parse_diff()
        while self._peek() and self._peek()[0] == 'INTERSECT':
            self._consume()
            right = self._parse_diff()
            node = BinOp('INTERSECT', node, right)
        return node

    # Высокий приоритет: разность (\)
    def _parse_diff(self) -> ExprNode:
        node = self._parse_atom()
        while self._peek() and self._peek()[0] == 'DIFF':
            self._consume()
            right = self._parse_atom()
            node = BinOp('DIFF', node, right)
        return node

    def _parse_atom(self) -> ExprNode:
        tok = self._peek()
        if not tok:
            raise ParserError("Неожиданный конец выражения.")
        kind, value = tok
        if kind == 'LPAREN':
            self._consume()
            node = self._parse_union()
            if not self._peek() or self._peek()[0] != 'RPAREN':
                raise ParserError("Ожидалась закрывающая скобка ')'.")
            self._consume()
            return node
        if kind == 'EMPTY':
            self._consume()
            return ConstSet('EMPTY')
        if kind == 'UNIVERSE':
            self._consume()
            return ConstSet('UNIVERSE')
        if kind == 'IDENT':
            self._consume()
            return SetVar(value)
        raise ParserError(f"Неожиданный токен '{value}' на позиции {self._pos}")
