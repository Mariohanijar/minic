"""Tabela triangular em blocos de texto, sem alterar o reconhecimento CYK."""
import shutil
import textwrap


def render_cyk_blocks(result, tokens=None, width=None):
    cells = result['table']
    if not cells:
        return 'Entrada vazia: sem tabela; consultar S0 -> eps.'
    tokens = tokens or []
    n = max(c['j'] for c in cells)
    lookup = {(c['i'], c['j']): c for c in cells}
    labels = [s for c in cells for s in c['symbols']]
    labels += [t['type'] for t in tokens]
    inner = max(12, min(22, max(map(len, labels), default=0) + 2))
    available = width if width is not None else shutil.get_terminal_size((120, 24)).columns
    columns = max(1, (max(available, inner + 2) - 1) // (inner + 1))
    output = ['Topo: trecho completo. Base: tokens individuais. ∅ = conjunto vazio.']

    def wrap(value):
        return textwrap.wrap(value, inner - 2, break_long_words=True, break_on_hyphens=False) or ['']

    for start in range(1, n + 1, columns):
        stop = min(n + 1, start + columns)
        if n > columns:
            output.extend(['', f'Colunas de início {start} a {stop - 1} (continuação horizontal)'])
        for length in range(n, 0, -1):
            row = []
            for i in range(start, stop):
                j = i + length - 1
                if j > n:
                    break
                cell = lookup[i, j]
                lines = [f'T[{i},{j}]']
                for symbol in cell['symbols'] or ['∅']:
                    lines.extend(wrap(symbol))
                row.append(lines)
            if not row:
                continue
            border = '+' + '+'.join('-' * inner for _ in row) + '+'
            output.append(border)
            for line_index in range(max(map(len, row))):
                output.append('|' + '|'.join((lines[line_index] if line_index < len(lines) else '').center(inner)
                                             for lines in row) + '|')
            output.append(border)
        # Mesmas larguras e posições dos blocos da base, inclusive em tabelas largas.
        for label in ('type', 'lexeme'):
            row = [wrap(tokens[i - 1][label]) if i <= len(tokens)
                   else [str(i) if label == 'type' else ''] for i in range(start, stop)]
            for line_index in range(max(map(len, row))):
                output.append(' ' + ' '.join((lines[line_index] if line_index < len(lines) else '').center(inner)
                                             for lines in row))
        output.append('')
    return '\n'.join(output)
