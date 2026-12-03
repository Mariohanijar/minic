"""Gramáticas próprias do recorte. Teoria: Cornell e Pollett (ver FONTES.md).

Tupla vazia representa epsilon; terminais são os tipos de token do lexer.
"""
from functools import lru_cache


def rules(text):
    return {line.split(' -> ')[0]: [tuple(p.split()) if p != 'eps' else ()
            for p in line.split(' -> ')[1].split(' | ')]
            for line in text.strip().splitlines()}


REFERENCE = rules('''
Programa -> Lista
Lista -> Comando Lista | eps
Comando -> ID LP Args RP SEMI | ID ASSIGN Expr SEMI | IF LP Cond RP Bloco ELSE Bloco | IF LP Cond RP Bloco | WHILE LP Cond RP Bloco | Bloco
Bloco -> LB Lista RB
Cond -> Expr Rel Expr
Rel -> LT | LE | GT | GE | EQ | NE
Expr -> Expr PLUS Termo | Expr MINUS Termo | Termo
Termo -> Termo STAR Fator | Termo SLASH Fator | Fator
Fator -> ID | NUM | LP Expr RP
Args -> Expr MaisArgs | eps
MaisArgs -> COMMA Expr MaisArgs | eps
''')

BACKTRACKING = {a: list(b) for a, b in REFERENCE.items()}
BACKTRACKING.update(rules('''
Expr -> Termo MaisExpr
MaisExpr -> PLUS Termo MaisExpr | MINUS Termo MaisExpr | eps
Termo -> Fator MaisTermo
MaisTermo -> STAR Fator MaisTermo | SLASH Fator MaisTermo | eps
'''))
# Esta ordem faz a primeira alternativa reconhecer um if sem else localmente.
# Se a continuação falhar no ELSE, o gerador precisa retomar a escolha do Comando.
BACKTRACKING['Comando'][2:4] = list(reversed(BACKTRACKING['Comando'][2:4]))

PREDICTIVE = {a: list(b) for a, b in BACKTRACKING.items()}
PREDICTIVE.update(rules('''
Comando -> ID DepoisID | IF LP Cond RP Bloco Senao | WHILE LP Cond RP Bloco | Bloco
DepoisID -> LP Args RP SEMI | ASSIGN Expr SEMI
Senao -> ELSE Bloco | eps
'''))


def render(grammar):
    return '\n'.join(f"{a} -> " + ' | '.join(' '.join(b) or 'eps' for b in bs)
                     for a, bs in grammar.items())


def first_sequence(seq, first):
    result = set()
    for symbol in seq:
        values = first[symbol] if symbol in first else {symbol}
        result.update(values - {'eps'})
        if 'eps' not in values:
            return result
    result.add('eps')
    return result


@lru_cache(maxsize=1)
def ll1_data():
    """Ponto fixo de FIRST/FOLLOW e tabela LL(1), sem gerador externo."""
    g = PREDICTIVE
    first = {a: set() for a in g}
    changed = True
    while changed:
        changed = False
        for a, bodies in g.items():
            for body in bodies:
                old = len(first[a])
                first[a].update(first_sequence(body, first))
                changed |= old != len(first[a])
    follow = {a: set() for a in g}
    follow['Programa'].add('EOF')
    changed = True
    while changed:
        changed = False
        for a, bodies in g.items():
            for body in bodies:
                for i, symbol in enumerate(body):
                    if symbol not in g:
                        continue
                    values = first_sequence(body[i + 1:], first)
                    old = len(follow[symbol])
                    follow[symbol].update(values - {'eps'})
                    if 'eps' in values:
                        follow[symbol].update(follow[a])
                    changed |= old != len(follow[symbol])
    table = {}
    for a, bodies in g.items():
        for body in bodies:
            values = first_sequence(body, first)
            lookaheads = values - {'eps'}
            if 'eps' in values:
                lookaheads |= follow[a]
            for token in sorted(lookaheads):
                key = a, token
                if key in table and table[key] != body:
                    raise ValueError(f'Conflito LL(1): {key}')
                table[key] = body
    return first, follow, table
