"""Busca recursiva em profundidade com geradores e posição salva.

Um sucesso local é suspenso (yield), não torna a escolha definitiva.
Se a continuação falha, o gerador retoma alternativas no ponto anterior.
Não usa biblioteca sintática. Gramática sem recursão à esquerda.
"""
from .grammar import BACKTRACKING
from .common import Trace, ResourceLimit, diagnostic
from .search_tree import SearchTree
from contextlib import nullcontext


class Backtracking:
    def __init__(self, tokens, grammar=None, start='Programa', max_attempts=100000,
                 capture_tree=False, max_tree_nodes=600):
        self.tokens, self.pos, self.start = tokens, 0, start
        self.grammar = grammar if grammar is not None else BACKTRACKING
        self.trace = Trace()
        self.max_attempts, self.attempts = max_attempts, 0
        self.farthest, self.expected = -1, set()
        self.tree = SearchTree(max_tree_nodes) if capture_tree else None

    def branch(self, label, parent, kind):
        return self.tree.branch(label, parent, kind) if self.tree else nullcontext()

    def tree_data(self):
        return {'search_tree': self.tree.snapshot()} if self.tree else {}

    def fail(self, symbol):
        if self.pos > self.farthest:
            self.farthest, self.expected = self.pos, {symbol}
        elif self.pos == self.farthest:
            self.expected.add(symbol)
        self.trace.add('falha', position=self.pos, expected=symbol)

    def nonterminal(self, name, active=frozenset(), parent=None):
        key = name, self.pos
        if key in active:
            raise ValueError('Ciclo sem consumo ou recursão à esquerda na gramática descendente.')
        active = active | {key}
        saved = self.pos
        with self.branch(f'{name} (posição {saved})', parent, 'nonterminal') as call:
            for body in self.grammar[name]:
                self.attempts += 1
                if self.attempts > self.max_attempts:
                    raise ResourceLimit('Limite de tentativas do backtracking atingido; resultado inconclusivo.')
                self.pos = saved
                self.trace.add('tentativa', nonterminal=name, body=list(body), saved=saved)
                production = f"{name} → {' '.join(body) or 'ε'}"
                with self.branch(production, call, 'producao') as attempt:
                    for _ in self.sequence(body, 0, active, attempt):
                        self.trace.add('sucesso_local', nonterminal=name, start=saved, end=self.pos)
                        yield None
                self.trace.add('restauracao', nonterminal=name, position_before=self.pos, restored=saved)
                self.pos = saved

    def sequence(self, body, index, active, parent=None):
        if index == len(body):
            if not body:
                with self.branch('ε (não consome token)', parent, 'epsilon'):
                    yield None
            else:
                yield None
            return
        symbol = body[index]
        if symbol in self.grammar:
            for _ in self.nonterminal(symbol, active, parent):
                yield from self.sequence(body, index + 1, active, parent)
        elif self.pos < len(self.tokens) and self.tokens[self.pos].type == symbol:
            saved = self.pos
            self.trace.add('consumo', token=symbol, lexeme=self.tokens[self.pos].lexeme, position=self.pos)
            label = f'{symbol} {self.tokens[self.pos].lexeme!r} (token {saved})'
            self.pos += 1
            with self.branch(label, parent, 'token'):
                yield from self.sequence(body, index + 1, active, parent)
            self.trace.add('retorno_token', position_before=self.pos, restored=saved)
            self.pos = saved
        else:
            self.fail(symbol)
            if self.tree:
                found = (f'{self.tokens[self.pos].type} {self.tokens[self.pos].lexeme!r}'
                         if self.pos < len(self.tokens) else 'EOF')
                self.tree.add(f'Esperado {symbol}, encontrado {found}', parent, 'falha', 'falha')

    def run(self):
        paths = self.nonterminal(self.start)
        try:
            for _ in paths:
                if self.pos == len(self.tokens):
                    self.trace.add('aceitacao', position=self.pos)
                    if self.tree:
                        self.tree.finish(True)
                    return self.trace.result('backtracking', True, 'Caminho completo encontrado.',
                                             consumed=self.pos, **self.tree_data())
                self.fail('EOF')
                if self.tree:
                    self.tree.add(f'Esperado EOF: sobraram tokens a partir da posição {self.pos}',
                                  0, 'falha', 'falha')
                self.trace.add('retomar_escolhas', position=self.pos, reason='Sobraram tokens após sucesso local.')
            message = diagnostic(self.tokens, max(0, self.farthest), self.expected)
            self.trace.add('rejeicao', reason=message)
            return self.trace.result('backtracking', False, message,
                                     consumed=max(0, self.farthest), **self.tree_data())
        except ResourceLimit as error:
            if self.tree:
                self.tree.finish(False)
            return dict(method='backtracking', status='limite', accepted=None, message=str(error),
                        events=self.trace.events, event_counts=dict(self.trace.counts),
                        trace_truncated=True, **self.tree_data())
        finally:
            paths.close()
