"""CYK próprio: índices de regras terminais/binárias, tabela e testemunhas.

Recorrência teórica: OpenDSA (2026); implementação escrita neste projeto.
As células usam posições inclusivas 1..n nas saídas e [i,j) internamente.
"""
from collections import defaultdict
from .cnf import language_cnf, validate
from .common import Trace


def recognize(tokens, grammar=None, start='S0'):
    grammar = language_cnf()[0] if grammar is None else grammar
    validate(grammar)
    trace = Trace()
    n = len(tokens)
    if not n:
        accepted = () in grammar[start]
        trace.add('vazia', production=f'{start} -> eps', accepted=accepted)
        return trace.result('cyk', accepted, 'Entrada vazia tratada separadamente.', table=[], splits=0)
    terminal, binary = defaultdict(set), defaultdict(set)
    for a, bs in grammar.items():
        for body in bs:
            if len(body) == 1:
                terminal[body[0]].add(a)
            elif len(body) == 2:
                binary[body].add(a)
    table = {}
    witnesses = {}
    for i, token in enumerate(tokens):
        cell = table[i, i + 1] = set(terminal[token.type])
        witnesses[i, i + 1] = {a: {'production': [a, token.type]} for a in sorted(cell)}
        trace.add('base', i=i + 1, j=i + 1, token=token.type, symbols=sorted(cell))
    splits = 0
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length
            cell, evidence = set(), {}
            for k in range(i + 1, j):
                splits += 1
                added = set()
                for b in sorted(table[i, k]):
                    for c in sorted(table[k, j]):
                        for a in sorted(binary.get((b, c), ())):
                            if a not in cell:
                                evidence[a] = {'production': [a, b, c], 'split': k,
                                               'left': [i + 1, k], 'right': [k + 1, j]}
                                added.add(a)
                                cell.add(a)
                trace.add('combinacao', i=i + 1, j=j, split=k,
                          left=sorted(table[i, k]), right=sorted(table[k, j]), added=sorted(added))
            table[i, j], witnesses[i, j] = cell, evidence
    accepted = start in table[0, n]
    trace.add('aceitacao' if accepted else 'rejeicao', i=1, j=n, start=start)
    cells = [{'i': i + 1, 'j': j, 'length': j - i, 'symbols': sorted(table[i, j]),
              'witnesses': witnesses[i, j]} for i, j in sorted(table, key=lambda p: (p[1] - p[0], p[0]))]
    return trace.result('cyk', accepted, f'{start} ' + ('presente' if accepted else 'ausente') +
                        f' em T[1,{n}].', table=cells, splits=splits)
