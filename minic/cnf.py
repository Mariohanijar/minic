"""Conversão própria da GLC de referência para FNC.

Adaptação conceitual do procedimento de Pollett (2020), sem transcrição de
código. Mantém snapshots auditáveis das transformações (FONTES.md).
"""
from functools import lru_cache
from itertools import product
from .grammar import REFERENCE


def convert(grammar, start='Programa'):
    if 'S0' in grammar or any('S0' in b for bs in grammar.values() for b in bs):
        raise ValueError('S0 deve ser um símbolo novo.')
    g = {a: set(bs) for a, bs in grammar.items()}
    g['S0'] = {(start,)}
    snapshots = []

    def record(stage):
        snapshots.append({'stage': stage, 'grammar': {a: sorted(bs) for a, bs in sorted(g.items())}})

    record('1 novo inicial')
    nullable = set()
    changed = True
    while changed:
        old = set(nullable)
        nullable |= {a for a, bs in g.items() if any(all(s in nullable for s in b) for b in bs)}
        changed = old != nullable
    next_g = {a: set() for a in g}
    for a, bs in g.items():
        for b in bs:
            options = [(s, None) if s in nullable else (s,) for s in b]
            for choice in product(*options):
                body = tuple(s for s in choice if s is not None)
                if body or a == 'S0':
                    next_g[a].add(body)
    g = next_g
    record('2 eliminacao de epsilon exceto S0')
    next_g = {a: set() for a in g}
    for a in g:
        closure, pending = {a}, [a]
        while pending:
            for b in g[pending.pop()]:
                if len(b) == 1 and b[0] in g and b[0] not in closure:
                    closure.add(b[0]); pending.append(b[0])
        for reachable in closure:
            next_g[a].update(b for b in g[reachable] if not (len(b) == 1 and b[0] in g))
    g = next_g
    record('3 eliminacao de unitarias')
    # Remover improdutivos e depois inalcançáveis preserva L(G).
    productive = set()
    while True:
        old = set(productive)
        productive |= {a for a, bs in g.items() if any(all(s not in g or s in productive for s in b) for b in bs)}
        if old == productive:
            break
    g = {a: {b for b in bs if all(s not in g or s in productive for s in b)}
         for a, bs in g.items() if a in productive}
    reachable, pending = {'S0'}, ['S0']
    while pending:
        for body in g.get(pending.pop(), ()):
            for s in body:
                if s in g and s not in reachable:
                    reachable.add(s); pending.append(s)
    g = {a: bs for a, bs in g.items() if a in reachable}
    record('4 eliminacao de simbolos inuteis')
    nonterminals = set(g)
    lifted = {}
    next_g = {a: set() for a in g}
    for a, bs in sorted(g.items()):
        for body in sorted(bs):
            new_body = []
            for s in body:
                if len(body) >= 2 and s not in nonterminals:
                    name = 'TOK_' + s
                    if name in nonterminals:
                        raise ValueError('Colisão de símbolo auxiliar.')
                    lifted[name] = {(s,)}
                    new_body.append(name)
                else:
                    new_body.append(s)
            next_g[a].add(tuple(new_body))
    g = {**next_g, **lifted}
    record('5 isolamento de terminais')
    next_g = {a: set() for a in g}
    counter = 0
    for a, bs in sorted(g.items()):
        for body in sorted(bs):
            head = a
            while len(body) > 2:
                counter += 1
                auxiliary = f'BIN_{counter:03d}'
                if auxiliary in g:
                    raise ValueError('Colisão de símbolo auxiliar.')
                next_g[head].add((body[0], auxiliary))
                next_g[auxiliary] = set()
                head, body = auxiliary, body[1:]
            next_g[head].add(body)
    g = next_g
    record('6 binarizacao')
    validate(g)
    return g, snapshots


def validate(grammar):
    for a, bs in grammar.items():
        for b in bs:
            assert 'S0' not in b, 'Inicial em lado direito.'
            assert ((not b and a == 'S0') or
                    (len(b) == 1 and b[0] not in grammar) or
                    (len(b) == 2 and all(s in grammar for s in b))), (a, b)


@lru_cache(maxsize=1)
def language_cnf():
    return convert(REFERENCE)
