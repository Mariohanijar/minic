"""Mesmo fluxo imutável de tokens entregue aos três reconhecedores."""
from .lexer import Token, LexicalError, tokenize
from .predictive import Predictive
from .backtracking import Backtracking
from .cyk import recognize
from .grammar import PREDICTIVE

MAX_TOKENS = 96
TOKEN_TYPES = {s for bs in PREDICTIVE.values() for b in bs for s in b if s not in PREDICTIVE}


def analyze(source='', methods=('preditivo', 'backtracking', 'cyk'), token_types=None,
            capture_stack=False, capture_tree=False, max_tree_nodes=600):
    try:
        if token_types is None:
            tokens = tuple(tokenize(source))
        else:
            invalid = set(token_types) - TOKEN_TYPES
            if invalid:
                raise LexicalError('Tipos de token desconhecidos: ' + ', '.join(sorted(invalid)))
            tokens = tuple(Token(t, t, 1, i + 1) for i, t in enumerate(token_types))
    except LexicalError as error:
        return dict(source=source, tokens=[], lexical_error=str(error), results=[], agreement=None)
    if len(tokens) > MAX_TOKENS:
        return dict(source=source, tokens=[t.to_dict() for t in tokens], results=[], agreement=None,
                    limit=f'Limite didático de {MAX_TOKENS} tokens excedido; análise não executada.')
    functions = {'preditivo': lambda: Predictive(tokens, capture_stack=capture_stack).run(),
                 'backtracking': lambda: Backtracking(tokens, capture_tree=capture_tree,
                                                       max_tree_nodes=max_tree_nodes).run(),
                 'cyk': lambda: recognize(tokens)}
    results = []
    for method in methods:
        result = functions[method]()
        # Contabiliza limites operacionais sem classificá-los como rejeição gramatical.
        results.append(result)
    outcomes = [r['accepted'] for r in results]
    agreement = len(set(outcomes)) == 1 if None not in outcomes else None
    return dict(source=source, tokens=[t.to_dict() for t in tokens],
                token_types=[t.type for t in tokens], results=results, agreement=agreement)
