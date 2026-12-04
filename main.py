"""Entrada do terminal. Execute: python main.py --help."""
import argparse
import csv
import json
import shutil
import textwrap
from pathlib import Path
import sys
from minic.service import analyze
from minic.grammar import REFERENCE, BACKTRACKING, PREDICTIVE, ll1_data, render
from minic.cnf import language_cnf
from minic.cyk_display import render_cyk_blocks
from minic.search_tree import render_search_tree

ROOT = Path(__file__).resolve().parent
METHODS = ('preditivo', 'backtracking', 'cyk')
DEFAULT_LL1_CSV = ROOT / 'arquivos' / 'tabela_ll1.csv'


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def print_events(events):
    for event in events:
        details = ' | '.join(f'{key}={value}' for key, value in event.items() if key not in ('step', 'action', 'stack'))
        print(f"{event['step']:04d} {event['action']}: {details}")


def print_cyk(result, cell=None, tokens=None):
    print('\nTABELA CYK - T[i,j] cobre do token i ao j, inclusive (posições iniciam em 1).')
    print(render_cyk_blocks(result, tokens))
    if cell:
        i, j = cell
        chosen = next((c for c in result['table'] if (c['i'], c['j']) == (i, j)), None)
        if chosen is None:
            print('Célula fora do intervalo da entrada.')
            return
        print(f'\nEXPLICAÇÃO DE T[{i},{j}]')
        if not chosen['symbols']:
            print('Nenhuma produção terminal ou combinação em qualquer divisão gerou este trecho.')
        for a, w in chosen['witnesses'].items():
            production = w['production']
            print(f"{a} -> {' '.join(production[1:])}" +
                  (f"; usa T{w['left']} e T{w['right']}; divisão k={w['split']}." if 'split' in w else '; regra terminal.'))


def export_predictive_table(result, output):
    table = ll1_data()[2]
    used = list(dict.fromkeys((e['function'], e['lookahead'])
                             for e in result['events'] if e['action'] == 'chamada'))
    keys = sorted(table)
    names = list(dict.fromkeys(name for name, token in keys))
    columns = list(dict.fromkeys(token for name, token in keys))
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, delimiter=';')
        writer.writerow(['Não terminal'] + columns)
        for name in names:
            row = [name]
            for token in columns:
                body = table.get((name, token))
                value = '-' if body is None else ' '.join(body) or 'eps'
                if (name, token) in used:
                    value = ('ERRO' if body is None else value) + '*'
                row.append(value)
            writer.writerow(row)
    return output.resolve()


def print_predictive_stack(result, tokens):
    print('\nPILHA DE CHAMADAS LL(1) - funções do analisador; base -> topo')
    print('Fluxo completo: chamadas, produções e consumo. Retornar não retrocede tokens.')
    print('Próximo = token ainda não consumido no momento do evento; eps = produção vazia.')
    width = max(40, min(shutil.get_terminal_size().columns, 110) - 2)
    for event in result['events']:
        action = event['action']
        position = event['position']
        next_token = (f"{tokens[position]['type']} {tokens[position]['lexeme']!r}"
                      if position < len(tokens) else 'EOF')
        if action == 'chamada':
            label = f"CHAMADA -> analisar {event['function']}"
        elif action == 'producao':
            body = ' '.join(event['body']) or 'eps'
            label = f"PRODUÇÃO -> {event['nonterminal']} -> {body}"
        elif action == 'consumo':
            label = f"CONSUMO -> {event['token']} {event['lexeme']!r} -> avança para posição {position + 1}"
        elif action == 'rejeicao':
            label = f"REJEICAO -> {event['reason']}"
        else:
            label = action.upper()
        print(f"{event['step']:04d} | próximo: {next_token} | {label}")
        chain = ' -> '.join(event['stack'])
        print(textwrap.fill(chain, width=width, initial_indent='  ',
                            subsequent_indent='    ', break_long_words=False,
                            break_on_hyphens=False))


def print_analysis(data, steps=False, table=False, cell=None, predictive_table=None,
                   stack=False, csv_path=None, tree=False, color=False):
    print('\nENTRADA:', repr(data['source']))
    if data.get('lexical_error'):
        print('ERRO LÉXICO:', data['lexical_error']); return
    print('TOKENS (a mesma cadeia para todos):', ' '.join(data.get('token_types', [])) or 'eps')
    for i, token in enumerate(data['tokens'], 1):
        print(f"  {i:02d} {token['type']:<8} {token['lexeme']!r:<12} linha {token['line']}, coluna {token['column']}")
    if data.get('limit'):
        print(data['limit']); return
    for result in data['results']:
        print(f"\n{result['method'].upper()}: {result['status'].upper()} - {result['message']}")
        if tree and result['method'] == 'backtracking':
            print('\nÁRVORE DE BUSCA DO BACKTRACKING (tentativas reais)')
            print('[OK] caminho aceito; [X CORTADO] alternativa descartada; [VOLTOU] consumo desfeito.')
            print('Os ramos mostram a busca, incluindo falhas; posições de tokens começam em 0.')
            print(render_search_tree(result['search_tree'], color=color))
        if steps and not (stack and result['method'] == 'preditivo'):
            print_events(result['events'])
            if result['trace_truncated']:
                print('Exibição de passos limitada; contagens e decisão usam a execução completa.')
        if result['method'] == 'cyk' and (table or cell):
            print_cyk(result, cell, data['tokens'])
        if result['method'] == 'preditivo':
            if predictive_table:
                path = export_predictive_table(result, csv_path or DEFAULT_LL1_CSV)
                print(f'\nTabela LL(1) completa salva em CSV: {path}')
                print('* = célula consultada; - = erro; eps = produção vazia; EOF = fim da entrada.')
            if stack:
                print_predictive_stack(result, data['tokens'])
            if (predictive_table or stack) and (not steps or stack) and result['trace_truncated']:
                print('Exibição limitada aos eventos registrados; a decisão usa a execução completa.')
    print('\nConcordância:', 'sim' if data['agreement'] is True else 'inconclusiva' if data['agreement'] is None else 'NÃO')


def run_cases(output):
    cases = json.loads((ROOT / 'testes/casos.json').read_text(encoding='utf-8'))
    records, rows, failures = [], [], 0
    for case in cases:
        data = analyze(case['source'])
        ok = bool(data.get('lexical_error')) if case.get('expected_lexical') else (
            len(data['results']) == 3 and all(r['accepted'] == case['expected'] for r in data['results']))
        failures += not ok
        records.append({'case': case, 'passed': ok, 'execution': data})
        results = {r['method']: r['status'] for r in data['results']}
        rows.append({'id': case['id'], 'entrada': case['source'],
                     'tokens': ' '.join(data.get('token_types', [])),
                     'esperado': 'erro léxico' if case.get('expected_lexical') else 'aceita' if case['expected'] else 'rejeita',
                     **{m: results.get(m, 'não executado') for m in METHODS}, 'passou': ok})
        print(f"{'OK' if ok else 'FALHOU':6} {case['id']}: {case['description']}")
    output = Path(output)
    save_json(output / 'resultados.json', records)
    with (output / 'resultados.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    print(f'\n{len(cases) - failures}/{len(cases)} casos passaram. Evidências: {output.resolve()}')
    return int(failures > 0)


def export_grammars(output):
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    cnf, snapshots = language_cnf()
    for name, grammar in [('referencia', REFERENCE), ('backtracking', BACKTRACKING), ('preditivo', PREDICTIVE), ('fnc', cnf)]:
        (output / f'{name}.txt').write_text(render(grammar) + '\n', encoding='utf-8')
    save_json(output / 'conversao_fnc.json', snapshots)
    first, follow, table = ll1_data()
    save_json(output / 'll1.json', {'first': {a: sorted(s) for a, s in first.items()},
                                  'follow': {a: sorted(s) for a, s in follow.items()},
                                  'table': [{'nonterminal': a, 'lookahead': t, 'body': b} for (a,t), b in sorted(table.items())]})
    print(f'Gramáticas, FIRST/FOLLOW, tabela LL(1) e seis etapas da FNC em {output.resolve()}')


def main(argv=None):
    parser = argparse.ArgumentParser(description='MiniC AV2 - três reconhecedores sintáticos autorais no terminal.')
    sub = parser.add_subparsers(dest='command', required=True)
    a = sub.add_parser('analisar', help='Analisar código ou tipos de tokens.')
    source = a.add_mutually_exclusive_group(required=True)
    source.add_argument('--codigo', help='Código entre aspas.')
    source.add_argument('--arquivo', type=Path, help='Arquivo UTF-8 com código.')
    source.add_argument('--tokens', help='Tipos de token separados por espaços; use "" para cadeia vazia.')
    a.add_argument('--metodo', choices=(*METHODS, 'todos'), default=None)
    a.add_argument('--passos', action='store_true', help='Mostrar chamadas, escolhas, consumo e retornos.')
    a.add_argument('--tabela', action='store_true', help='Mostrar todas as células CYK em blocos triangulares.')
    a.add_argument('--tabela-preditiva', nargs='?', const='completa', choices=('completa',),
                   help='Salvar sempre a tabela LL(1) completa em arquivos/tabela_ll1.csv. Seleciona o preditivo por padrão.')
    a.add_argument('--csv', type=Path, help='Escolher outro caminho para o CSV da tabela LL(1) completa. Seleciona o preditivo por padrão.')
    a.add_argument('--pilha', action='store_true', help='Mostrar chamadas, produções e consumos junto à pilha real do preditivo (base -> topo), sem duplicar --passos. Seleciona o preditivo por padrão.')
    a.add_argument('--arvore', action='store_true', help='Mostrar nós, expansões e caminhos cortados do backtracking. Seleciona backtracking por padrão.')
    a.add_argument('--limite-nos', type=int, default=600, help='Limitar apenas a exibição da árvore (padrão: 600 nós).')
    a.add_argument('--sem-cor', action='store_true', help='Mostrar a árvore sem cores nem efeito riscado.')
    a.add_argument('--celula', help='Explicar uma célula CYK, por exemplo 1:4.')
    a.add_argument('--json', type=Path, help='Salvar evidência completa em JSON.')
    t = sub.add_parser('testar', help='Executar os 24 casos e exportar CSV/JSON.')
    t.add_argument('--saida', type=Path, default=ROOT / 'evidencias')
    g = sub.add_parser('gramaticas', help='Exportar as gramáticas e estruturas auxiliares.')
    g.add_argument('--saida', type=Path, default=ROOT / 'gramaticas')
    d = sub.add_parser('demo', help='Demonstrar uma entrada válida com retorno e uma inválida.')
    d.add_argument('--saida', type=Path, default=ROOT / 'evidencias/demo')
    args = parser.parse_args(argv)
    if args.command == 'testar':
        return run_cases(args.saida)
    if args.command == 'gramaticas':
        export_grammars(args.saida); return 0
    if args.command == 'demo':
        for name, code in [('valida', 'x = 1;'), ('invalida', 'x = 1; )')]:
            data = analyze(code)
            print_analysis(data, steps=True, table=True, cell=(1, 4))
            save_json(args.saida / f'{name}.json', data)
        return 0
    args.tabela_preditiva = args.tabela_preditiva or ('completa' if args.csv else None)
    if args.limite_nos < 1:
        parser.error('--limite-nos deve ser positivo.')
    if args.arvore and (args.tabela_preditiva or args.pilha) and args.metodo != 'todos':
        parser.error('Para combinar a árvore do backtracking e a pilha/tabela preditiva, use --metodo todos.')
    args.metodo = args.metodo or ('backtracking' if args.arvore else
                                 'preditivo' if args.tabela_preditiva or args.pilha else 'todos')
    if args.arvore and args.metodo not in ('todos', 'backtracking'):
        parser.error('--arvore exige --metodo backtracking ou todos.')
    if (args.tabela_preditiva or args.pilha) and args.metodo not in ('todos', 'preditivo'):
        parser.error('--tabela-preditiva, --csv e --pilha exigem --metodo preditivo ou todos.')
    if args.celula and args.metodo not in ('todos', 'cyk'):
        parser.error('--celula exige --metodo cyk ou todos.')
    try:
        cell = tuple(map(int, args.celula.split(':'))) if args.celula else None
        if cell is not None and (len(cell) != 2 or cell[0] < 1 or cell[1] < cell[0]):
            raise ValueError('Use --celula i:j com 1 <= i <= j.')
        code = args.arquivo.read_text(encoding='utf-8-sig') if args.arquivo else args.codigo or ''
        methods = METHODS if args.metodo == 'todos' else (args.metodo,)
        data = analyze(code, methods, args.tokens.split() if args.tokens is not None else None,
                       capture_stack=args.pilha, capture_tree=args.arvore,
                       max_tree_nodes=args.limite_nos)
    except (OSError, UnicodeError, ValueError) as error:
        parser.error(str(error))
    try:
        print_analysis(data, args.passos, args.tabela, cell, args.tabela_preditiva,
                       args.pilha, args.csv, args.arvore,
                       color=sys.stdout.isatty() and not args.sem_cor)
    except OSError as error:
        parser.error(f'Não foi possível salvar o CSV LL(1): {error}')
    if args.json:
        save_json(args.json, data)
    if data.get('lexical_error') or data.get('limit') or any(r['accepted'] is None for r in data['results']):
        return 2
    return 0 if all(r['accepted'] for r in data['results']) else 1


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
