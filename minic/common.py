"""Registro de passos e diagnóstico compartilhados, sem lógica de parsing."""
from collections import Counter


class ResourceLimit(RuntimeError):
    pass


class Trace:
    def __init__(self, max_events=12000):
        self.events = []
        self.counts = Counter()
        self.max_events = max_events

    def add(self, action, **details):
        self.counts[action] += 1
        if len(self.events) < self.max_events:
            self.events.append({'step': sum(self.counts.values()), 'action': action, **details})

    def result(self, method, accepted, message, **extra):
        return dict(method=method, status='aceita' if accepted else 'rejeita',
                    accepted=accepted, message=message, events=self.events,
                    event_counts=dict(self.counts),
                    trace_truncated=sum(self.counts.values()) > len(self.events), **extra)


def diagnostic(tokens, pos, expected):
    if pos < len(tokens):
        t = tokens[pos]
        where = f'linha {t.line}, coluna {t.column}: {t.lexeme!r} ({t.type})'
    else:
        where = 'fim da entrada'
    return f'Erro sintático no token {pos + 1}, {where}; esperado: {", ".join(sorted(expected))}.'
