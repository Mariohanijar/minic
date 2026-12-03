"""Árvore limitada de tentativas reais; não participa da decisão sintática."""
from contextlib import contextmanager
from .common import ResourceLimit


class SearchTree:
    def __init__(self, max_nodes=600):
        if max_nodes < 1:
            raise ValueError('O limite de nós deve ser positivo.')
        self.nodes = []
        self.active = set()
        self.max_nodes = max_nodes
        self.truncated = False

    def add(self, label, parent, kind, status='explorando'):
        if len(self.nodes) >= self.max_nodes:
            self.truncated = True
            return None
        node_id = len(self.nodes)
        self.nodes.append(dict(id=node_id, parent=parent, label=label,
                               kind=kind, status=status))
        if status == 'explorando':
            self.active.add(node_id)
        return node_id

    @contextmanager
    def branch(self, label, parent, kind):
        node_id = self.add(label, parent, kind)
        try:
            yield node_id
        except ResourceLimit:
            if node_id is not None and self.nodes[node_id]['status'] == 'explorando':
                self.nodes[node_id]['status'] = 'inconclusivo'
            raise
        finally:
            if node_id is not None:
                node = self.nodes[node_id]
                if node['status'] == 'explorando':
                    node['status'] = 'desfeito' if kind == 'token' else 'cortado'
                self.active.discard(node_id)

    def finish(self, accepted):
        # Só os geradores ainda suspensos compõem o caminho completo escolhido.
        for node_id in self.active:
            self.nodes[node_id]['status'] = 'aceito' if accepted else 'inconclusivo'

    def snapshot(self):
        return dict(nodes=self.nodes, truncated=self.truncated, max_nodes=self.max_nodes)


def render_search_tree(tree, color=False):
    """Ramos verticais para caber no terminal; mantém cortes legíveis sem ANSI."""
    nodes = tree['nodes']
    children = {None: []}
    for node in nodes:
        children.setdefault(node['parent'], []).append(node['id'])
    labels = {'aceito': '[OK]', 'cortado': '[X CORTADO]',
              'falha': '[X FALHA]', 'desfeito': '[VOLTOU]',
              'inconclusivo': '[INCONCLUSIVO]', 'explorando': '[EM ABERTO]'}
    pending = [(n, '', i == len(children[None]) - 1, True)
               for i, n in reversed(list(enumerate(children[None])))]
    lines = []
    while pending:
        node_id, prefix, last, root = pending.pop()
        node = nodes[node_id]
        value = node['label'] + ' ' + labels[node['status']]
        if color:
            code = '32' if node['status'] == 'aceito' else (
                '31;9' if node['status'] in ('cortado', 'falha') else '33')
            value = f'\033[{code}m{value}\033[0m'
        lines.append(prefix + ('' if root else '└── ' if last else '├── ') + value)
        next_prefix = prefix + ('' if root else '    ' if last else '│   ')
        siblings = children.get(node_id, [])
        for i in range(len(siblings) - 1, -1, -1):
            pending.append((siblings[i], next_prefix, i == len(siblings) - 1, False))
    if tree['truncated']:
        lines.append(f"[EXIBIÇÃO PARCIAL: limite de {tree['max_nodes']} nós. A análise continuou normalmente.]")
    return '\n'.join(lines)
