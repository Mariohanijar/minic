"""Scanner próprio: maior operador primeiro, palavras reservadas após ID."""
from dataclasses import asdict, dataclass
import re

KEYWORDS = {'if': 'IF', 'else': 'ELSE', 'while': 'WHILE', 'for': 'FOR',
            'int': 'INT', 'float': 'FLOAT'}
OPERATORS = {'<=': 'LE', '>=': 'GE', '==': 'EQ', '!=': 'NE', '=': 'ASSIGN',
             '<': 'LT', '>': 'GT', '+': 'PLUS', '-': 'MINUS', '*': 'STAR',
             '/': 'SLASH', '(': 'LP', ')': 'RP', '{': 'LB', '}': 'RB',
             ',': 'COMMA', ';': 'SEMI', '++': 'INC', '--': 'DEC'}
PATTERN = re.compile(r'(?P<SPACE>\s+)|(?P<COMMENT>//[^\n]*)|'
                     r'(?P<NUM>(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)|'
                     r'(?P<ID>[A-Za-z_][A-Za-z_0-9]*)|'
                     r'(?P<OP>\+\+|--|<=|>=|==|!=|[=<>+*/(){},;\-])')


@dataclass(frozen=True)
class Token:
    type: str
    lexeme: str
    line: int
    column: int

    def to_dict(self):
        return asdict(self)


class LexicalError(ValueError):
    pass


def tokenize(source):
    tokens, pos, line, column = [], 0, 1, 1
    while pos < len(source):
        match = PATTERN.match(source, pos)
        if not match:
            raise LexicalError(f'Caractere inválido {source[pos]!r} na linha {line}, coluna {column}.')
        word, kind = match.group(), match.lastgroup
        if kind not in ('SPACE', 'COMMENT'):
            token_type = (KEYWORDS.get(word, 'ID') if kind == 'ID'
                          else OPERATORS[word] if kind == 'OP' else 'NUM')
            tokens.append(Token(token_type, word, line, column))
        if '\n' in word:
            line += word.count('\n')
            column = len(word.rsplit('\n', 1)[1]) + 1
        else:
            column += len(word)
        pos = match.end()
    # EOF é apenas sentinela dos descendentes: não é token da cadeia do CYK.
    return tokens
